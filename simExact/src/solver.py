"""The exact engine: the single-commodity flow MILP Z(delta) of the CVRP, solved with HiGHS.

Z(delta) minimises the planned distance with vehicles of effective capacity Q - delta. Rounded
capacity cuts are added at the root: they are valid for every feasible solution, so they do not
change the optimum, they only help to prove it sooner.
"""
import time
from typing import NamedTuple

import highspy
import numpy as np

from model import planned_cost

MILP_LIMIT = 600.0      # seconds per MILP, as in the paper
THREADS = 2
MAX_CUTS = 60           # cuts added per separation round
START_TRIES = 1000      # randomised savings solutions tried to warm-start the MILP


class Solution(NamedTuple):
    delta: int
    routes: list
    cost: float         # planned cost
    bound: float        # proven lower bound of Z(delta)
    optimal: bool
    seconds: float


def min_vehicles(demand, nodes, capacity):
    """Rounded-up number of vehicles that the expected demand of `nodes` needs."""
    return -(-int(demand[list(nodes)].sum()) // capacity)


def add_row(h, low, high, cols, vals):
    """Add the constraint low <= vals * cols <= high."""
    h.addRow(float(low), float(high), len(cols), np.array(cols, np.int32), np.array(vals, float))


def build_model(inst, capacity):
    """Linear relaxation of Z(delta): arcs x_ij (columns 0..m-1) and flows f_ij (columns m..2m-1)."""
    n, d, inf = len(inst.demand), inst.demand, highspy.kHighsInf
    arcs = [(i, j) for i in range(n) for j in range(n) if i != j]
    m, col = len(arcs), {a: k for k, a in enumerate(arcs)}
    h = highspy.Highs()
    for option, value in (("output_flag", False), ("threads", THREADS), ("mip_rel_gap", 1e-6)):
        h.setOptionValue(option, value)
    for k, arc in enumerate(arcs):
        h.addVar(0.0, 1.0)
        h.changeColCost(k, float(inst.dist[arc]))
    for i, j in arcs:
        h.addVar(0.0, float(capacity) if j else 0.0)            # vehicles go back empty
    for v in range(1, n):
        out, into = [col[v, j] for j in range(n) if j != v], [col[j, v] for j in range(n) if j != v]
        add_row(h, 1, 1, out, [1] * len(out))
        add_row(h, 1, 1, into, [1] * len(into))
        add_row(h, d[v], d[v], [m + k for k in into + out], [1] * len(into) + [-1] * len(out))
    add_row(h, min_vehicles(d, range(1, n), capacity), inf, [col[0, j] for j in range(1, n)], [1] * (n - 1))
    for (i, j), k in col.items():
        if j:                                                   # d_j x_ij <= f_ij <= (Q - delta - d_i) x_ij
            add_row(h, -inf, 0, [m + k, k], [1, -(capacity - d[i])])
            add_row(h, 0, inf, [m + k, k], [1, -d[j]])
    return h, arcs


def violated_sets(x, demand, capacity, rng, rounds=6):
    """Customer sets S whose cut x(S) <= |S| - k(S) is violated, found by greedy growth."""
    n, found = len(demand), {}
    for r in range(rounds):
        guide = x * (rng.uniform(0.5, 1.5, (n, n)) if r else 1.0)
        for seed in range(1, n):
            nodes, inside, link, pull = [seed], 0.0, x[seed].copy(), guide[seed].copy()
            pull[[0, seed]] = -np.inf
            for _ in range(n - 2):
                v = int(pull.argmax())
                inside += link[v]
                nodes.append(v)
                link += x[v]
                pull += guide[v]
                pull[v] = -np.inf
                excess = inside - (len(nodes) - min_vehicles(demand, nodes, capacity))
                if excess > 1e-3:
                    found[tuple(sorted(nodes))] = excess
    return sorted(found, key=found.get, reverse=True)[:MAX_CUTS]


def add_capacity_cuts(h, arcs, demand, capacity):
    """Cutting-plane loop on the linear relaxation; returns the number of cuts and the root bound."""
    rng, n, seen = np.random.default_rng(1), len(demand), set()
    while True:
        h.run()
        x = np.zeros((n, n))
        x[tuple(np.array(arcs).T)] = h.getSolution().col_value[:len(arcs)]
        new = [s for s in violated_sets(x + x.T, demand, capacity, rng) if s not in seen]
        if not new:
            return len(seen), h.getInfo().objective_function_value
        for nodes in new:
            inside = set(nodes)
            cols = [k for k, (i, j) in enumerate(arcs) if i in inside and j in inside]
            add_row(h, -highspy.kHighsInf, len(nodes) - min_vehicles(demand, nodes, capacity),
                    cols, [1] * len(cols))
        seen.update(new)


def savings_routes(inst, capacity, order):
    """Clarke and Wright savings (as in ../VRP), trying the customer pairs in the given order."""
    route_of, load = {}, {}
    for i in range(1, len(inst.demand)):
        route_of[i], load[i] = [i], int(inst.demand[i])         # load is indexed by the first customer
    for i, j in order:
        a, b = route_of[i], route_of[j]
        if a is b or load[a[0]] + load[b[0]] > capacity or i not in (a[0], a[-1]) or j not in (b[0], b[-1]):
            continue
        total = load[a[0]] + load[b[0]]
        merged = (a if a[-1] == i else a[::-1]) + (b if b[0] == j else b[::-1])
        route_of.update(dict.fromkeys(merged, merged))
        load[merged[0]] = total
    return [r for i, r in route_of.items() if r[0] == i]


def two_opt(route, dist):
    """Reverse segments of a route while it gets shorter."""
    tour, improved = [0, *route, 0], True
    while improved:
        improved = False
        for i in range(1, len(tour) - 2):
            for j in range(i + 1, len(tour) - 1):
                a, b, c, d = tour[i - 1], tour[i], tour[j], tour[j + 1]
                if dist[a, c] + dist[b, d] < dist[a, b] + dist[c, d] - 1e-9:
                    tour[i:j + 1] = tour[i:j + 1][::-1]
                    improved = True
    return tour[1:-1]


def starting_routes(inst, capacity, tries=START_TRIES, beta=0.3):
    """Best of `tries` savings solutions with geometric biased randomisation (the first is greedy) + 2-opt."""
    n, dist, rng = len(inst.demand), inst.dist.tolist(), np.random.default_rng(1)
    pairs = sorted(((i, j) for i in range(1, n) for j in range(i + 1, n)),
                   key=lambda p: dist[p[0]][p[1]] - dist[0][p[0]] - dist[0][p[1]])
    best, best_cost = None, np.inf
    for k in range(tries):
        left, order = pairs[:], []
        for step in (rng.geometric(beta, len(pairs)) - 1).tolist() if k else []:
            order.append(left.pop(step % len(left)))
        routes = [two_opt(r, inst.dist) for r in savings_routes(inst, capacity, order or pairs)]
        cost = planned_cost(inst, routes)
        if cost < best_cost:
            best, best_cost = routes, cost
    return best


def start_vector(inst, routes, arcs):
    """Values of x and f of a solution, to warm-start HiGHS."""
    col, values = {a: k for k, a in enumerate(arcs)}, np.zeros(2 * len(arcs))
    for route in routes:
        load = inst.demand[route].sum()
        for i, j in zip([0, *route], [*route, 0]):
            values[col[i, j]], values[len(arcs) + col[i, j]] = 1, load
            load -= inst.demand[j]
    return values


def extract_routes(x, arcs):
    """Routes of an integer solution, each oriented from its smallest-index end."""
    succ = {i: j for (i, j), value in zip(arcs, x) if value > 0.5 and i}
    routes = []
    for (i, j), value in zip(arcs, x):
        if i == 0 and value > 0.5:
            route = [j]
            while succ[route[-1]]:
                route.append(succ[route[-1]])
            routes.append(route if route[0] <= route[-1] else route[::-1])
    return sorted(routes)


def solve(inst, delta, limit=MILP_LIMIT):
    """Solve Z(delta) to proven optimality, or return the best solution found within the limit."""
    start, capacity = time.perf_counter(), inst.capacity - delta
    h, arcs = build_model(inst, capacity)
    add_capacity_cuts(h, arcs, inst.demand, capacity)
    m = len(arcs)
    h.changeColsIntegrality(m, np.arange(m, dtype=np.int32),
                            np.array([highspy.HighsVarType.kInteger] * m))
    warm = highspy.HighsSolution()
    warm.col_value = list(start_vector(inst, starting_routes(inst, capacity), arcs))
    h.setSolution(warm)
    h.setOptionValue("time_limit", h.getRunTime() + max(1.0, limit - (time.perf_counter() - start)))
    h.run()
    routes = extract_routes(h.getSolution().col_value[:m], arcs)
    optimal = h.getModelStatus() == highspy.HighsModelStatus.kOptimal
    return Solution(delta, routes, planned_cost(inst, routes), h.getInfo().mip_dual_bound, optimal,
                    time.perf_counter() - start)
