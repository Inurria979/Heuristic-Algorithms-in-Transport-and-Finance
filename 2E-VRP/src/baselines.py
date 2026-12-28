"""Reference methods.

ah(ins)       two-phase heuristic of Abdulkader et al. (2018), re-implemented from Section
              6.4.1 of the thesis: insertion of customers, then Clarke-Wright merging.
optimum(ins)  exact optimum of the small instances by dynamic programming (it replaces
              the CPLEX model used in the original papers).
"""
import numpy as np
from numba import njit, prange


# ---------------------------------------------------------------- AH
def ah(ins):
    R, n, L, serv = ins.R, 1 + ins.R + ins.C, ins.L, ins.serv
    d = np.sqrt((ins.x[:, None] - ins.x) ** 2 + (ins.y[:, None] - ins.y) ** 2)
    cost = lambda r: sum(d[a, b] for a, b in zip([0] + r, r + [0]))
    fits = lambda r: cost(r) + serv * len(r) <= L
    inv = ins.inv.copy()
    routes = {r: [r] for r in range(1, R + 1)}
    sup = np.zeros(n, np.int32)

    def insert(r, j):                              # cheapest position after the store
        rt = routes[r]
        delta = [d[rt[k], j] + (d[j, rt[k + 1]] - d[rt[k], rt[k + 1]] if k + 1 < len(rt)
                                else d[j, 0] - d[rt[k], 0]) for k in range(len(rt))]
        k = int(np.argmin(delta))
        new = rt[:k + 1] + [j] + rt[k + 1:]
        if not fits(new):
            return False
        routes[r] = new; sup[j] = r; inv[r - 1, ins.prod[j]] -= 1
        return True

    queue, steps = list(range(R + 1, n)), 0        # phase 1
    while queue:
        j = queue.pop(0); steps += 1
        if steps > 50 * ins.C:
            return np.inf, [], sup
        near = [r for r in np.argsort(d[j, 1:R + 1]) + 1 if inv[r - 1, ins.prod[j]] > 0]
        if any(insert(int(r), j) for r in near) or not near:
            if not near:
                return np.inf, [], sup
            continue
        r = int(near[steps % len(near)])           # corrective step: make room in one store
        while len(routes[r]) > 1 and not insert(r, j):
            v = routes[r].pop()
            inv[r - 1, ins.prod[v]] += 1; sup[v] = 0
            queue.append(v)
        if sup[j] == 0 and not insert(r, j):
            queue.append(j)

    rts = list(routes.values())                    # phase 2: savings
    while True:
        best, arg = 1e-9, None
        for a in range(len(rts)):
            for b in range(len(rts)):
                if a != b:
                    i, j = rts[a][-1], rts[b][0]
                    s = d[i, 0] + d[0, j] - d[i, j]
                    if (s > best and fits(rts[a] + rts[b])
                            and ins.dem[rts[a] + rts[b]].sum() <= ins.Q):
                        best, arg = s, (a, b)
        if arg is None:
            return float(sum(cost(r) for r in rts)), rts, sup
        a, b = arg
        rts[a] = rts[a] + rts[b]; rts.pop(b)


# ---------------------------------------------------------------- exact method
@njit(cache=True)
def _route_costs(d, R, C, P, Q, dem, prod, inv):
    """Held-Karp over the sets S of nodes: cheapest feasible route visiting exactly S.
    With unit demands an order is feasible iff, for every product, the stores already
    visited stock at least as many units as customers already served, which depends only
    on the SET of visited nodes. So (set, last node) is an exact state."""
    N = R + C
    size = 1 << N
    f = np.full((size, N), np.inf)
    best = np.full(size, np.inf)
    ok = np.zeros(size, np.bool_)
    bal = np.zeros(P, np.int64)
    for S in range(1, size):
        w = 0.0; bal[:] = 0
        for k in range(N):
            if S >> k & 1:
                if k < R:
                    w += dem[k + 1]
                    for p in range(P):
                        bal[p] += inv[k, p]
                else:
                    bal[prod[k + 1]] -= 1
        ok[S] = w <= Q and bal.min() >= 0
        if not ok[S]:
            continue
        for k in range(N):
            if S >> k & 1:
                T = S ^ (1 << k)
                if T == 0:
                    f[S, k] = d[0, k + 1]
                elif ok[T]:
                    m = np.inf
                    for q in range(N):
                        if T >> q & 1:
                            v = f[T, q] + d[q + 1, k + 1]
                            if v < m:
                                m = v
                    f[S, k] = m
                if f[S, k] + d[k + 1, 0] < best[S]:
                    best[S] = f[S, k] + d[k + 1, 0]
    return best


@njit(cache=True, parallel=True)
def _partition(rc, R, C):
    """g[A, U] = min cost of serving stores A and customers U with any number of routes.
    The first route is the one that contains the lowest store of A, so apart from the
    full set only sets A without store 1 are ever needed."""
    nu, full = 1 << C, (1 << R) - 1
    g = np.full((1 << R, nu), np.inf)
    g[0, 0] = 0.0
    for A in range(1, 1 << R):
        if A & 1 and A != full:
            continue
        low = A & -A
        B = A
        while B:
            if B & low:
                c = np.empty(nu)                   # route with stores B, by customer set
                useful = False
                for T in range(nu):
                    c[T] = rc[B | (T << R)]
                    useful |= c[T] < np.inf
                rest = A ^ B
                if useful and A == full:
                    for T in range(nu):
                        g[A, nu - 1] = min(g[A, nu - 1], c[T] + g[rest, (nu - 1) ^ T])
                elif useful and rest == 0:
                    for U in range(nu):
                        g[A, U] = min(g[A, U], c[U])
                elif useful:
                    for u in prange(nu):
                        U = np.int64(u)
                        m, T = g[A, U], U
                        while True:                # customers T go with route B
                            v = c[T] + g[rest, U ^ T]
                            if v < m:
                                m = v
                            if T == 0:
                                break
                            T = (T - 1) & U
                        g[A, U] = m
            B = (B - 1) & A
    return g[full, nu - 1]


def optimum(ins):
    d = np.sqrt((ins.x[:, None] - ins.x) ** 2 + (ins.y[:, None] - ins.y) ** 2)
    rc = _route_costs(d, ins.R, ins.C, ins.P, ins.Q, ins.dem, ins.prod, ins.inv)
    S = np.arange(len(rc))
    stops = sum((S >> k) & 1 for k in range(ins.R + ins.C))
    rc[rc + ins.serv * stops > ins.L + 1e-9] = np.inf
    return float(_partition(rc, ins.R, ins.C))
