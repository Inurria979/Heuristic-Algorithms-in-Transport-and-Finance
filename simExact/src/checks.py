"""Quick checks of the model, the solver and the stored results: `uv run python src/checks.py`."""
import math

import numpy as np
import pandas as pd

import model as md
import simexact as sx
import solver as sv


def random_instance(rng, n=9, capacity=30):
    """Small random instance that can be solved by enumeration."""
    xy, demand = rng.uniform(0, 100, (n, 2)), np.r_[0, rng.integers(3, 15, n - 1)]
    diff = xy[:, None] - xy[None]
    return md.Instance("random", xy, demand, capacity, np.sqrt((diff**2).sum(axis=-1)))


def brute_force(inst, capacity):
    """Optimal CVRP cost by dynamic programming over subsets of customers."""
    n, d = len(inst.demand) - 1, inst.dist
    path = {(1 << i, i): d[0, i + 1] for i in range(n)}         # shortest path 0 -> set, ending at i
    best = [math.inf] * (1 << n)
    best[0] = 0.0
    for mask in range(1, 1 << n):
        members = [i for i in range(n) if mask >> i & 1]
        for i in members:
            if mask != 1 << i:
                rest = mask ^ (1 << i)
                path[mask, i] = min(path[rest, j] + d[j + 1, i + 1] for j in members if j != i)
        if inst.demand[[i + 1 for i in members]].sum() <= capacity:
            best[mask] = min(path[mask, i] + d[i + 1, 0] for i in members)
        sub = (mask - 1) & mask
        while sub:
            best[mask] = min(best[mask], best[sub] + best[mask ^ sub])
            sub = (sub - 1) & mask
    return best[-1]


def check_solver():
    """The MILP with cuts matches the enumeration for several instances and safety stocks."""
    rng = np.random.default_rng(0)
    for _ in range(6):
        inst = random_instance(rng)
        for delta in (0, 7, 14):
            sol = sv.solve(inst, delta)
            assert sol.optimal and md.is_feasible(inst, sol.routes, inst.capacity - delta)
            assert abs(sol.cost - brute_force(inst, inst.capacity - delta)) < 1e-4
    for name, value in (("E-n22-k4", 375.279787), ("E-n30-k3", 505.011079)):    # costs of the authors
        assert abs(sv.solve(md.load_instance(name), 0).cost - value) < 1e-4


def check_demands():
    """Simulated demands have mean d_i and variance alpha * d_i."""
    inst = md.load_instance("A-n32-k5")
    for alpha in md.ALPHAS:
        sample = md.sample_demands(inst, alpha, 400_000, np.random.default_rng(1))[:, 1:]
        assert np.allclose(sample.mean(axis=0), inst.demand[1:], rtol=0.01)
        assert np.allclose(sample.var(axis=0), alpha * inst.demand[1:], rtol=0.05)


def check_recourse():
    """Failures computed by hand on a route 0-1-2-3-0 with capacity 10."""
    dist = np.array([[0, 3, 5, 4], [3, 0, 4, 5], [5, 4, 0, 3], [4, 5, 3, 0.0]])
    inst = md.Instance("hand", None, np.array([0, 4, 4, 2]), 10, dist)
    demands = np.array([[0, 4, 4, 2.0], [0, 5, 6, 2.0], [0, 11, 8, 2.0], [0, 4, 4, 23.0]])
    cost, failures = md.simulate(inst, [[1, 2, 3]], demands)
    # no failure | at 2 | at 1 and 3 | three times at 3
    assert failures.tolist() == [0, 1, 2, 3]
    assert np.allclose(cost, [14, 14 + 10, 14 + 6 + 8, 14 + 3 * 8])


def check_results():
    """The stored solutions are feasible, their costs are right and the bounds are consistent."""
    if not (sx.RESULTS / "summary.csv").exists():
        return print("no results yet")
    for r in pd.read_csv(sx.MILP_FILE).itertuples():
        inst, routes = md.load_instance(r.instance), md.parse_routes(r.routes)
        assert md.is_feasible(inst, routes, inst.capacity - r.delta)
        assert abs(md.planned_cost(inst, routes) - r.cost) < 1e-6 and r.bound <= r.cost + 1e-3
    for r in pd.read_csv(sx.RESULTS / "summary.csv").itertuples():
        inst = md.load_instance(r.instance)
        demands = md.sample_demands(inst, r.alpha, md.LONG_REPLICAS, md.case_rngs(r.instance, r.alpha)[1])
        cost, failures = md.simulate(inst, md.parse_routes(r.routes), demands)
        assert abs(cost.mean() - r.mean) < 1e-6 and abs((failures == 0).mean() - r.reliability) < 1e-9


if __name__ == "__main__":
    for check in (check_solver, check_demands, check_recourse, check_results):
        check()
        print(check.__name__, "OK")
