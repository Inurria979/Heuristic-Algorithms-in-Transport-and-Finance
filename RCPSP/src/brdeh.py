"""BR-DEH: adaptive biased-randomised discrete-event heuristic for the RCPSP
(Martin, Herrero, Juan & Panadero, Mathematics 2024, 12, 1873) in Python + Numba.

One iteration (Algorithm 1): choose beta and a sorting policy -> build a schedule with the
discrete-event heuristic -> improve it with a forward-backward pass (FBI). At the end, path
relinking between the elite solutions. The options of `Config` switch off or replace one
component at a time, for the ablation study.
"""
from collections import namedtuple
import time
import numpy as np
from numba import njit

U = np.uint64
POLICIES = ["SAD", "MIS", "MTS", "HRPW", "HRPW*", "EFT", "EFTD", "LST", "LFT", "STFS", "STFD",
            "HRD", "HWRU"]
OMEGA = 0.7                       # weight of HWRU; the paper does not give its value

# beta_rule   0 learned mode of a Triangular(0,1) [paper]   1 Triangular(0,1,0.5), no learning
#             2 fixed value `beta`                          3 our proposal: narrowing interval
# policy_rule 0 learned from records [paper]                1 always random    2 fixed `policy`
# p_best      probability of reusing the best policy when policy_rule = 0
# fbi         0 none       1 best backward pass, then forward passes [our reading of the paper]
#             2 forward passes from every backward pass      3 standard: one backward, one forward
#             4 like 1, repeated until it does not improve
# units       which free resource units a task takes: 0 the last ones to become free, 1 the first
Config = namedtuple("Config", "beta_rule beta policy_rule policy p_best fbi units",
                    defaults=(0, 0.5, 0, 0, 0.8, 1, 0))


# ---------------------------------------------------------------- random numbers
@njit(cache=True, inline="always")
def rand01(st):
    st[0] = st[0] + U(0x9E3779B97F4A7C15)
    z = st[0]
    z = (z ^ (z >> U(30))) * U(0xBF58476D1CE4E5B9)
    z = (z ^ (z >> U(27))) * U(0x94D049BB133111EB)
    return np.float64((z ^ (z >> U(31))) >> U(11)) * 1.1102230246251565e-16


@njit(cache=True)
def triangular(st, lo, hi, mode):
    u, c = rand01(st), (mode - lo) / (hi - lo)
    if u < c:
        return lo + np.sqrt(u * (hi - lo) * (mode - lo))
    return hi - np.sqrt((1 - u) * (hi - lo) * (hi - mode))


@njit(cache=True)
def geometric(st, beta, n):
    """0-based position with P(X = x) proportional to beta (1-beta)^x, x < n."""
    if n == 1 or beta >= 1.0:
        return 0
    q = 1.0 - beta
    if q >= 1.0 - 1e-12:
        return int(rand01(st) * n)
    total = 1.0 - q ** n
    return min(n - 1, int(np.log(1.0 - rand01(st) * total) / np.log(q)))


# ---------------------------------------------------------------- sorting policies (Table 1)
@njit(cache=True)
def priorities(N, K, dur, req, cap, pp, pr, sp, su):
    """key[policy, task], smaller = first. The two dynamic policies are finished in `deh`."""
    est = np.zeros(N); lst = np.zeros(N)
    for j in range(N):
        for e in range(pp[j], pp[j + 1]):
            est[j] = max(est[j], est[pr[e]] + dur[pr[e]])
    T = est[N - 1]
    trans = np.zeros((N, N), np.bool_)                    # transitive successors
    for j in range(N - 1, -1, -1):
        lst[j] = T - dur[j]
        for e in range(sp[j], sp[j + 1]):
            s = su[e]
            lst[j] = min(lst[j], lst[s] - dur[j])
            trans[j, s] = True
            for v in range(N):
                trans[j, v] |= trans[s, v]
    key = np.zeros((13, N))
    for j in range(N):
        nsuc = sp[j + 1] - sp[j]
        rpw = float(dur[j]); rpw_all = float(dur[j])
        for e in range(sp[j], sp[j + 1]):
            rpw += dur[su[e]]
        for v in range(N):
            if trans[j, v]:
                rpw_all += dur[v]
        use = 0.0; rel = 0.0
        for k in range(K):
            use += req[j, k]
            if cap[k] > 0:
                rel += req[j, k] / cap[k]
        key[0, j] = dur[j]
        key[1, j] = -nsuc
        key[2, j] = -trans[j].sum()
        key[3, j] = -rpw
        key[4, j] = -rpw_all
        key[5, j] = est[j] + dur[j]
        key[6, j] = dur[j]                                # EFTD = dynamic EST + dur
        key[7, j] = lst[j]
        key[8, j] = lst[j] + dur[j]
        key[9, j] = lst[j] - est[j]
        key[10, j] = lst[j]                               # STFD = LST - dynamic EST
        key[11, j] = -dur[j] * use
        key[12, j] = -(OMEGA * nsuc + (1 - OMEGA) * rel)
    return key


# ---------------------------------------------------------------- discrete-event heuristic
@njit(cache=True)
def deh(N, K, dur, req, cap, pp, pr, sp, su, key, pol, beta, units, st, start):
    """Event-driven construction. avail[k] holds, sorted, the time at which every unit of
    resource k becomes free. Candidates (tasks whose predecessors are scheduled) are sorted by
    their earliest possible start, ties by the policy; the next one is drawn with a geometric
    distribution. Returns the makespan."""
    cmax = cap.max()
    avail = np.zeros((K, cmax), np.int32)
    left = np.empty(N, np.int32)
    ready = np.zeros(N, np.int32)                         # latest finish of its predecessors
    cand = np.empty(N, np.int32); cs = np.empty(N, np.int32); ck = np.empty(N)
    for j in range(N):
        left[j] = pp[j + 1] - pp[j]
    nc = 1; cand[0] = 0
    while nc > 0:
        for c in range(nc):                               # update start times, insertion sort
            j = cand[c]
            s = ready[j]
            for k in range(K):
                if req[j, k] > 0:
                    s = max(s, avail[k, req[j, k] - 1])
            v = key[pol, j]
            if pol == 6:
                v += ready[j]
            elif pol == 10:
                v -= ready[j]
            i = c - 1
            while i >= 0 and (cs[i] > s or (cs[i] == s and ck[i] > v)):
                cand[i + 1] = cand[i]; cs[i + 1] = cs[i]; ck[i + 1] = ck[i]
                i -= 1
            cand[i + 1] = j; cs[i + 1] = s; ck[i + 1] = v
        c = geometric(st, beta, nc)
        j, s = cand[c], cs[c]
        nc -= 1
        for i in range(c, nc):
            cand[i] = cand[i + 1]
        start[j] = s
        f = s + dur[j]
        for k in range(K):                                # use the units freed last before s,
            r = req[j, k]                                 # so earlier ones stay free for others
            if r > 0 and dur[j] > 0:
                a = avail[k]
                hi = cap[k]
                if units == 1:
                    hi = r
                while a[hi - 1] > s:
                    hi -= 1
                m = hi - r
                while hi < cap[k] and a[hi] < f:
                    a[m] = a[hi]; m += 1; hi += 1
                for i in range(m, m + r):
                    a[i] = f
        for e in range(sp[j], sp[j + 1]):
            v = su[e]
            ready[v] = max(ready[v], f)
            left[v] -= 1
            if left[v] == 0:
                cand[nc] = v; nc += 1
    return start[N - 1]


# ---------------------------------------------------------------- serial schedule generation
@njit(cache=True)
def sgs(N, K, dur, req, cap, pp, pr, order, start, use):
    """Every task, in the given order, at its earliest feasible time. `use` is the resource
    profile. Called with the successors instead of the predecessors it schedules the project
    backwards in time. Returns the makespan."""
    use[:] = 0
    ms = 0
    for q in range(N):
        j = order[q]
        t = 0
        for e in range(pp[j], pp[j + 1]):
            t = max(t, start[pr[e]] + dur[pr[e]])
        if dur[j] > 0:
            free = False
            while not free:
                free = True
                for u in range(t + dur[j] - 1, t - 1, -1):
                    for k in range(K):
                        if use[u, k] + req[j, k] > cap[k]:
                            free = False
                            break
                    if not free:
                        t = u + 1
                        break
            for u in range(t, t + dur[j]):
                for k in range(K):
                    use[u, k] += req[j, k]
        start[j] = t
        ms = max(ms, t + dur[j])
    return ms


@njit(cache=True)
def order_by(N, value, topo, order):
    """Sort by value; ties (dummies with no duration) by topological number."""
    for c in range(N):
        j = topo[c]
        i = c - 1
        while i >= 0 and value[order[i]] > value[j]:
            order[i + 1] = order[i]
            i -= 1
        order[i + 1] = j


@njit(cache=True)
def to_front(N, order, j, first, out):
    """`order` with task j right after the dummy `first`."""
    out[0] = first; out[1] = j
    q = 2
    for i in range(N):
        if order[i] != j and order[i] != first:
            out[q] = order[i]; q += 1


@njit(cache=True)
def fbi(N, K, dur, req, cap, pp, pr, sp, su, start, ms, use, up, down, mode):
    """Extended forward-backward improvement, one iteration. Backward: one S-SGS per final task,
    which goes first in the (reversed) list; the best is kept. Forward: the same with every
    initial task. `start` is updated if the result is not worse. Returns (makespan, schedules).
    See `Config.fbi` for the other modes."""
    order = np.empty(N, np.int32); lst = np.empty(N, np.int32); order2 = np.empty(N, np.int32)
    s1 = np.empty(N, np.int32); back = np.empty(N, np.int32); val = np.empty(N, np.int32)
    cnt = 0
    # time runs backwards: tasks by decreasing finish time
    for j in range(N):
        val[j] = ms - start[j] - dur[j]
    order_by(N, val, down, order)
    best = 1 << 30
    last = pp[N] - 1
    for e in range(pp[N - 1], pp[N]):
        if mode == 3:
            lst[:] = order; e = last
        else:
            to_front(N, order, pr[e], N - 1, lst)
        m = sgs(N, K, dur, req, cap, sp, su, lst, s1, use)
        cnt += 1
        if m < best or mode == 2:
            best = m; back[:] = s1
        if mode != 2 and e < last:
            continue
        # forward: tasks by increasing start time of the backward schedule
        for j in range(N):
            val[j] = best - back[j] - dur[j]
        order_by(N, val, up, order2)
        for g in range(sp[0], sp[1]):
            if mode == 3:
                lst[:] = order2
            else:
                to_front(N, order2, su[g], 0, lst)
            m = sgs(N, K, dur, req, cap, pp, pr, lst, s1, use)
            cnt += 1
            if m <= ms:
                ms = m; start[:] = s1
            if mode == 3:
                break
        if mode == 3:
            break
    return ms, cnt


# ---------------------------------------------------------------- path relinking
@njit(cache=True)
def path_relinking(N, K, dur, req, cap, pp, pr, elite, ems, ne, best, use, up):
    """Walks from every elite solution towards every better one: task by task, puts in position i
    the task that the guiding solution has there, repairs precedences by swaps and evaluates."""
    a = np.empty(N, np.int32); g = np.empty(N, np.int32); s = np.empty(N, np.int32)
    out = np.empty(N, np.int32); pos = np.empty(N, np.int32)
    found = False; cnt = 0
    for x in range(ne):
        for y in range(x + 1, ne):                        # elites are stored from worst to best
            order_by(N, elite[x], up, a); order_by(N, elite[y], up, g)
            for i in range(N):
                pos[a[i]] = i
            for i in range(N):
                if a[i] == g[i]:
                    continue
                p = pos[g[i]]
                a[p] = a[i]; pos[a[p]] = p
                a[i] = g[i]; pos[a[i]] = i
                for q in range(i + 1, N):
                    ok = False
                    while not ok:
                        ok = True
                        for e in range(pp[a[q]], pp[a[q] + 1]):
                            w = pos[pr[e]]
                            if w > q:
                                v = a[q]; a[q] = a[w]; a[w] = v
                                pos[a[q]] = q; pos[a[w]] = w
                                ok = False
                                break
                m = sgs(N, K, dur, req, cap, pp, pr, a, s, use)
                cnt += 1
                if m < best:
                    best = m; out[:] = s; found = True
    return best, out, found, cnt


# ---------------------------------------------------------------- Algorithm 1
@njit(cache=True, nogil=True)
def advance(N, K, dur, req, cap, pp, pr, sp, su, key, it0, it1, target, st, fs, ns, best_start,
            elite, ems, hist, beta_rule, beta0, policy_rule, policy0, p_best, fbi_mode, units):
    """Iterations it0..it1-1 of the multi-start loop. State carried between calls:
    fs = [mode of beta, half-width]; ns = [best makespan, best policy, elites, schedules,
    updates, iteration of the best]. hist[u] = iteration, makespan, beta, policy of update u.
    It stops as soon as the makespan equals `target` (the critical path: it cannot improve)."""
    start = np.empty(N, np.int32)
    use = np.empty((2 * dur.sum() + 2, K), np.int32)
    up = np.arange(N).astype(np.int32); down = up[::-1].copy()
    for it in range(it0, it1):
        if ns[0] <= target:
            return
        # choice of beta and policy
        if beta_rule == 2:
            beta = beta0
        elif it == 0:
            beta = 0.5
        elif beta_rule == 3:
            beta = triangular(st, max(0.0, fs[0] - fs[1]), min(1.0, fs[0] + fs[1]), fs[0])
        else:
            beta = triangular(st, 0.0, 1.0, fs[0])
        if policy_rule == 2:
            pol = policy0
        elif policy_rule == 0 and it > 0 and rand01(st) < p_best:
            pol = ns[1]
        else:
            pol = int(rand01(st) * 13)
        ms = deh(N, K, dur, req, cap, pp, pr, sp, su, key, pol, beta, units, st, start)
        ns[3] += 1
        again = fbi_mode > 0
        while again:
            old = ms
            ms, c = fbi(N, K, dur, req, cap, pp, pr, sp, su, start, ms, use, up, down, fbi_mode)
            ns[3] += c
            again = fbi_mode == 4 and ms < old
        if beta_rule == 3 and it > 0 and ms <= ns[0]:     # ties also teach
            fs[0] += 0.2 * (beta - fs[0])
            fs[1] = max(0.1, 0.95 * fs[1])
        if ms < ns[0]:
            u = ns[4]
            ns[0] = ms; ns[5] = it
            best_start[:] = start
            if beta_rule == 0:
                fs[0] = beta
            ns[1] = pol
            if u < len(ems):
                elite[u] = start; ems[u] = ms
                hist[u, 0] = it; hist[u, 1] = ms; hist[u, 2] = beta; hist[u, 3] = pol
                ns[4] += 1


def prepare(ins):
    a = (ins.N, ins.K, ins.dur, ins.req, ins.cap, ins.pred_ptr, ins.pred, ins.succ_ptr, ins.succ)
    return a, priorities(*a)


def run(ins, iters=(1000,), seed=1, cfg=Config(), target=None, prep=None):
    """One execution, evaluated at every number of iterations in `iters`.
    Returns a list with a dict per value: makespan with path relinking (`ms`) and without it
    (`ms_nopr`), schedules generated, seconds, start times; the records found; and what was learned."""
    from instances import cpm
    t0 = time.perf_counter()
    a, key = prep or prepare(ins)
    N = ins.N
    target = cpm(ins) if target is None else target
    st = np.array([seed * 0x9E3779B1 + 12345], np.uint64)
    fs, ns = np.array([0.5, 0.5]), np.array([1 << 30, 0, 0, 0, 0, 0], np.int64)
    best = np.zeros(N, np.int32)
    elite, ems, hist = np.zeros((64, N), np.int32), np.zeros(64, np.int32), np.zeros((64, 4))
    out, it0, extra = [], 0, 0.0
    for it1 in iters:
        advance(*a, key, it0, it1, target, st, fs, ns, best, elite, ems, hist, cfg.beta_rule,
                cfg.beta, cfg.policy_rule, cfg.policy, cfg.p_best, cfg.fbi, cfg.units)
        it0 = it1
        t1 = time.perf_counter()
        ms, start, c = int(ns[0]), best.copy(), 0
        if ms > target and ns[4] > 1:                     # does not alter the main loop
            m, s, found, c = path_relinking(*a[:7], elite, ems, int(ns[4]), ms,
                                            np.empty((2 * int(ins.dur.sum()) + 2, ins.K), np.int32),
                                            np.arange(N, dtype=np.int32))
            if found:
                ms, start = int(m), s
        t2 = time.perf_counter()
        out.append(dict(iters=it1, ms=ms, ms_nopr=int(ns[0]), schedules=int(ns[3]), pr_schedules=c,
                        time=t2 - t0 - extra, updates=int(ns[4]), it_best=int(ns[5]), start=start))
        extra += t2 - t1
    return out, hist[:int(ns[4])].copy(), dict(mode=fs[0], width=fs[1], policy=int(ns[1]))


def check(ins, start, ms):
    """Independent check of precedences, resources and makespan (plain NumPy)."""
    f = start + ins.dur
    for j in range(ins.N):
        p = ins.pred[ins.pred_ptr[j]:ins.pred_ptr[j + 1]]
        assert (f[p] <= start[j]).all(), "precedence"
    assert start.min() >= 0 and f.max() == ms, "makespan"
    for t in range(ms):
        on = (start <= t) & (t < f)
        assert (ins.req[on].sum(0) <= ins.cap).all(), "resources"
    return True
