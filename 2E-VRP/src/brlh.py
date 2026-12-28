"""LH / BRLH (Martins, Hirsch & Juan, 2021) in Python + Numba.

LH    deterministic savings heuristic (Pseudocode 1) + precedence-aware 2-opt
BRLH  the same heuristic with geometric biased randomisation (Pseudocode 2), run many
      times in parallel with different seeds; a hash map shares the best sequence known
      for every set of nodes.

brlh.jl is a line-by-line twin. Both use the same random generator (splitmix64) and the
same floating-point operations, so for a given seed they build the SAME solutions.
"""
import time
import numpy as np
from numba import njit, prange, set_num_threads

U = np.uint64
BETA_LO, BETA_HI = 0.45, 0.75                      # range used in the paper
BATCH = 64                                         # runs per batch in time-limited mode


# ---------------------------------------------------------------- random numbers
@njit(cache=True, inline="always")
def mix64(z):
    z = (z ^ (z >> U(30))) * U(0xBF58476D1CE4E5B9)
    z = (z ^ (z >> U(27))) * U(0x94D049BB133111EB)
    return z ^ (z >> U(31))


@njit(cache=True, inline="always")
def rand01(st):
    st[0] = st[0] + U(0x9E3779B97F4A7C15)
    return np.float64(mix64(st[0]) >> U(11)) * 1.1102230246251565e-16


@njit(cache=True, inline="always")
def geometric(st, beta):
    """0-based position: P(X = x) = beta (1-beta)^x. beta >= 1 means greedy."""
    if beta >= 1.0:
        return 0
    u, q, x = rand01(st), 1.0 - beta, 0
    t = q
    while u < t:
        t *= q
        x += 1
    return x


# ---------------------------------------------------------------- preprocessing
@njit(cache=True)
def preprocess(x, y, R, C):
    """Distance matrix and the two savings lists, sorted by decreasing saving.
    Lines 2-3 of Pseudocode 1. List F holds edges (i, customer) and is used in stage 2;
    list G holds edges (i, store) and is used in stage 3: a customer that already has a
    supplier can never be the first node of a route again, so no other edge is useful."""
    n = 1 + R + C
    d = np.empty((n, n))
    for i in range(n):
        for j in range(n):
            d[i, j] = np.sqrt((x[i] - x[j]) ** 2 + (y[i] - y[j]) ** 2)

    def build(lo, hi):
        m = (n - 1) * (hi - lo) - (hi - lo)
        key, a, b = np.empty(m), np.empty(m, np.int32), np.empty(m, np.int32)
        k = 0
        for i in range(1, n):
            for j in range(lo, hi):
                if i != j:
                    key[k] = 0.0 - (d[0, i] + d[0, j] - d[i, j])
                    a[k], b[k] = i, j
                    k += 1
        o = np.argsort(key, kind="mergesort")
        return a[o], b[o]

    fi, fj = build(R + 1, n)
    gi, gj = build(1, R + 1)
    return d, fi, fj, gi, gj


# ---------------------------------------------------------------- one run
@njit(cache=True)
def construct(d, fi, fj, gi, gj, R, C, Q, L, serv, dem, prod, inv0, beta, st,
              seq, sup, rlen, rcost):
    """One LH (beta >= 1) or BRLH run. Writes the routes one after another in `seq`,
    their lengths and costs, and the supplier of each customer. Returns the number of
    routes, or 0 if some customer could not be served."""
    n = 1 + R + C
    nxt = np.zeros(n, np.int32)                    # successor in the route (0 = depot)
    route = np.zeros(n, np.int32)                  # route of the node (0 = none yet)
    tail = np.zeros(R + 1, np.int32)
    dur, load = np.zeros(R + 1), np.zeros(R + 1)
    alive = np.zeros(R + 1, np.bool_)
    inv = inv0.copy()
    sup[:] = 0
    # Stage 1: dummy routes. Route r starts as depot - store r - depot.
    for r in range(1, R + 1):
        route[r] = r; tail[r] = r; alive[r] = True
        dur[r] = d[0, r] + d[r, 0] + serv
        load[r] = dem[r]

    # Stage 2: give every customer a supplier.
    m = len(fi)
    ln = np.empty(m, np.int32)                     # linked list over the sorted edges
    for e in range(m):
        ln[e] = e + 1
    head = 0
    pending = C
    while pending > 0:
        x = geometric(st, beta)
        while True:                                # find the x-th eligible edge
            prev, e, cnt = -1, head, 0
            while e < m:
                i, j = fi[e], fj[e]
                ri = route[i]
                if route[j] != 0 or (ri != 0 and (tail[ri] != i or inv[ri - 1, prod[j]] < 1)):
                    if prev < 0:                   # can never be used again: drop it
                        head = ln[e]
                    else:
                        ln[prev] = ln[e]
                    e = ln[e]
                    continue
                if ri != 0:                        # eligible
                    if cnt == x:
                        break
                    cnt += 1
                prev = e
                e = ln[e]
            if e < m or cnt == 0:
                break
            x = x % cnt                            # fell beyond the list: wrap around
        if e >= m:
            break
        if prev < 0:
            head = ln[e]
        else:
            ln[prev] = ln[e]
        new = dur[ri] - d[i, 0] + d[i, j] + d[j, 0] + serv
        if new <= L:
            nxt[i] = j; tail[ri] = j; route[j] = ri; dur[ri] = new
            sup[j] = ri; inv[ri - 1, prod[j]] -= 1
            pending -= 1
    # Repair (not in the paper): cheapest feasible insertion of customers left over.
    if pending > 0:
        for j in range(R + 1, n):
            if route[j] != 0:
                continue
            best, bi = np.inf, 0
            for r in range(1, R + 1):
                if inv[r - 1, prod[j]] < 1:
                    continue
                i = r
                while i != 0:
                    k = nxt[i]
                    delta = d[i, j] + d[j, k] - d[i, k]
                    if delta < best and dur[r] + delta + serv <= L:
                        best, bi = delta, i
                    i = k
            if bi == 0:
                return 0
            r = route[bi]
            nxt[j] = nxt[bi]; nxt[bi] = j
            if tail[r] == bi:
                tail[r] = j
            route[j] = r; sup[j] = r; dur[r] += best + serv
            inv[r - 1, prod[j]] -= 1

    # Stage 3: merge whole routes.
    m = len(gi)
    ln = np.empty(m, np.int32)
    for e in range(m):
        ln[e] = e + 1
    head = 0
    while True:
        x = geometric(st, beta)
        while True:
            prev, e, cnt = -1, head, 0
            while e < m:
                i, j = gi[e], gj[e]
                ri, rj = route[i], route[j]
                if tail[ri] != i or not alive[j] or ri == rj:
                    if prev < 0:
                        head = ln[e]
                    else:
                        ln[prev] = ln[e]
                    e = ln[e]
                    continue
                if cnt == x:
                    break
                cnt += 1
                prev = e
                e = ln[e]
            if e < m or cnt == 0:
                break
            x = x % cnt
        if e >= m:
            break
        if prev < 0:
            head = ln[e]
        else:
            ln[prev] = ln[e]
        new = dur[ri] - d[i, 0] + d[i, j] + dur[rj] - d[0, j]
        if new <= L and load[ri] + load[rj] <= Q:
            nxt[i] = j; tail[ri] = tail[rj]; alive[rj] = False
            dur[ri] = new; load[ri] += load[rj]
            k = j
            while k != 0:
                route[k] = ri
                k = nxt[k]

    # Stage 4: 2-opt inside each route, never placing a customer before its supplier.
    pos = np.zeros(n, np.int32)
    s = np.zeros(n + 1, np.int32)
    nr, off = 0, 0
    for r in range(1, R + 1):
        if not alive[r]:
            continue
        ln_r, k = 0, r
        while k != 0:
            ln_r += 1
            s[ln_r] = k; pos[k] = ln_r
            k = nxt[k]
        s[ln_r + 1] = 0
        two_opt(d, s, pos, sup, ln_r)
        c = d[0, s[1]]
        for k in range(1, ln_r + 1):
            c += d[s[k], s[k + 1]]
            seq[off + k - 1] = s[k]
        rlen[nr] = ln_r; rcost[nr] = c
        nr += 1; off += ln_r
    return nr


@njit(cache=True)
def two_opt(d, s, pos, sup, m):
    improved = True
    while improved:
        improved = False
        for a in range(1, m):
            for b in range(a + 1, m + 1):
                # reversing s[a..b] is invalid if it contains a customer and its supplier
                v = sup[s[b]]
                if v != 0 and pos[v] >= a:
                    break
                if (d[s[a - 1], s[b]] + d[s[a], s[b + 1]]
                        - d[s[a - 1], s[a]] - d[s[b], s[b + 1]]) < -1e-9:
                    i, j = a, b
                    while i < j:
                        s[i], s[j] = s[j], s[i]
                        i += 1; j -= 1
                    for k in range(a, b + 1):
                        pos[s[k]] = k
                    improved = True
                    break


# ---------------------------------------------------------------- parallel layer
@njit(cache=True, parallel=True)
def run_batch(d, fi, fj, gi, gj, R, C, Q, L, serv, dem, prod, inv, det, seed, first,
              nruns, nthreads, seqs, sups, rlens, rcosts, nrs):
    """Independent runs first..first+nruns-1. Each has its own seed, so the outcome does
    not depend on the number of threads."""
    for t in prange(nthreads):
        st = np.zeros(1, np.uint64)
        for k in range(t, nruns, nthreads):
            st[0] = mix64(U(seed) * U(0x9E3779B97F4A7C15) + U(first + k))
            beta = 1.0 if det else BETA_LO + (BETA_HI - BETA_LO) * rand01(st)
            nrs[k] = construct(d, fi, fj, gi, gj, R, C, Q, L, serv, dem, prod, inv, beta, st,
                               seqs[k], sups[k], rlens[k], rcosts[k])


@njit(cache=True)
def share_routes(nruns, nrs, seqs, sups, rlens, rcosts, keys, tcost, toff, pool, psup, used,
                 best_seq, best_sup, best_len, best):
    """Hash map {set of nodes -> best sequence}. It is filled once all the runs of the
    batch are finished (a barrier), hence deterministic and free of data races. Every
    solution is then re-priced with the best known sequence of each of its routes.
    `best` = [cost, number of routes] is updated in place."""
    mask = len(keys) - 1
    slots = np.zeros(rlens.shape, np.int64)
    for k in range(nruns):
        off = 0
        for r in range(nrs[k]):
            m = rlens[k, r]
            h = U(0)
            for q in range(off, off + m):
                h ^= mix64(U(seqs[k, q]) * U(0x9E3779B97F4A7C15))
            if h == U(0):
                h = U(1)
            p = np.int64(h & U(mask))
            while keys[p] != U(0) and keys[p] != h:
                p = (p + 1) & mask
            if keys[p] == h:
                new = rcosts[k, r] < tcost[p]
            else:
                new = True
                keys[p] = h; toff[p] = used[1]
                used[0] += 1; used[1] += m
            if new:
                tcost[p] = rcosts[k, r]
                for q in range(m):
                    pool[toff[p] + q] = seqs[k, off + q]
                    psup[toff[p] + q] = sups[k, seqs[k, off + q]]
            slots[k, r] = p
            off += m
    kb = -1
    for k in range(nruns):
        if nrs[k] == 0:
            continue
        c = 0.0
        for r in range(nrs[k]):
            c += tcost[slots[k, r]]
        if c < best[0]:
            best[0] = c; kb = k
    if kb >= 0:
        best[1] = nrs[kb]
        off = 0
        for r in range(nrs[kb]):
            m, p = rlens[kb, r], slots[kb, r]
            best_len[r] = m
            for q in range(m):
                v = pool[toff[p] + q]
                best_seq[off + q] = v
                best_sup[v] = psup[toff[p] + q]
            off += m


@njit(cache=True)
def grow(keys, tcost, toff, pool, psup, used):
    """Copy the hash map into one of twice the size."""
    size = 2 * len(keys)
    k2, c2, o2 = np.zeros(size, np.uint64), np.empty(size), np.empty(size, np.int64)
    for q in range(len(keys)):
        if keys[q] != U(0):
            p = np.int64(keys[q] & U(size - 1))
            while k2[p] != U(0):
                p = (p + 1) & (size - 1)
            k2[p] = keys[q]; c2[p] = tcost[q]; o2[p] = toff[q]
    pool2, psup2 = np.empty(2 * len(pool), np.int32), np.empty(2 * len(pool), np.int32)
    pool2[:used[1]] = pool[:used[1]]; psup2[:used[1]] = psup[:used[1]]
    return k2, c2, o2, pool2, psup2, used


class Solver:
    """Buffers and hash map for one instance."""

    def __init__(self, ins, nruns, nthreads):
        self.ins, self.nruns, self.nthreads = ins, nruns, nthreads
        n = 1 + ins.R + ins.C
        self.pre = preprocess(ins.x, ins.y, ins.R, ins.C)
        self.buf = (np.zeros((nruns, n - 1), np.int32), np.zeros((nruns, n), np.int32),
                    np.zeros((nruns, ins.R), np.int32), np.zeros((nruns, ins.R)),
                    np.zeros(nruns, np.int32))
        size = 1 << int(np.ceil(np.log2(2 * nruns * ins.R + 2)))      # room for one batch
        pool = nruns * (n - 1)
        self.table = (np.zeros(size, np.uint64), np.empty(size), np.empty(size, np.int64),
                      np.empty(pool, np.int32), np.empty(pool, np.int32), np.zeros(2, np.int64))
        self.best = np.array([np.inf, 0.0])
        self.best_seq = np.zeros(n - 1, np.int32)
        self.best_sup = np.zeros(n, np.int32)
        self.best_len = np.zeros(ins.R, np.int32)

    def batch(self, seed, first, det=False):
        ins, (seqs, sups, rlens, rcosts, nrs) = self.ins, self.buf
        run_batch(*self.pre, ins.R, ins.C, ins.Q, ins.L, ins.serv, ins.dem, ins.prod, ins.inv,
                  det, seed, first, self.nruns, self.nthreads, seqs, sups, rlens, rcosts, nrs)
        while (self.table[5][0] + self.nruns * ins.R > len(self.table[0]) // 2
               or self.table[5][1] + self.nruns * (ins.R + ins.C) > len(self.table[3])):
            self.table = grow(*self.table)
        share_routes(self.nruns, nrs, seqs, sups, rlens, rcosts, *self.table,
                     self.best_seq, self.best_sup, self.best_len, self.best)

    def solution(self):
        routes, off = [], 0
        for r in range(int(self.best[1])):
            m = self.best_len[r]
            routes.append([int(v) for v in self.best_seq[off:off + m]])
            off += m
        return float(self.best[0]), routes, self.best_sup.copy()


def solve(ins, nruns=64, seed=1, nthreads=1, det=False):
    """BRLH with a fixed number of runs; det=True gives LH. Returns (cost, routes, suppliers)."""
    set_num_threads(nthreads)
    s = Solver(ins, 1 if det else nruns, nthreads)
    s.batch(seed, 0, det)
    return s.solution()


def solve_time(ins, budget, seed=1, nthreads=1):
    """BRLH*: batches of 64 runs until `budget` seconds (preprocessing included).
    Returns (cost, routes, suppliers, runs)."""
    t0 = time.perf_counter()
    set_num_threads(nthreads)
    s = Solver(ins, BATCH, nthreads)
    k = 0
    while True:
        s.batch(seed, k)
        k += BATCH
        if time.perf_counter() - t0 >= budget:
            return (*s.solution(), k)


# ---------------------------------------------------------------- independent checker
def check(ins, cost, routes, sup, tol=1e-6):
    """Verifies every constraint of Section 3 from scratch (plain Python)."""
    d = lambda a, b: float(np.hypot(ins.x[a] - ins.x[b], ins.y[a] - ins.y[b]))
    assert sorted(v for r in routes for v in r) == list(range(1, 1 + ins.R + ins.C)), "visits"
    stock, total = ins.inv.copy(), 0.0
    for r in routes:
        p = [0] + r + [0]
        c = sum(d(a, b) for a, b in zip(p, p[1:]))
        total += c
        assert c + ins.serv * len(r) <= ins.L + tol, "tour length"
        assert sum(ins.dem[v] for v in r) <= ins.Q + tol, "capacity"
        for k, v in enumerate(r):
            if v > ins.R:
                assert sup[v] in r[:k], "supplier must come first in the same route"
                stock[sup[v] - 1, ins.prod[v]] -= 1
    assert (stock >= 0).all(), "inventory"
    assert abs(total - cost) < tol, "cost"
    return True
