"""The sim-exact method for the VRPSD and its experiment.

Stage 1 searches the safety stock delta: the MILP proposes routes and a fast simulation prices them.
Stage 2 simulates the elite solutions intensively and stage 3 reports their risk.

Run from simExact/: `uv run python src/simexact.py`. Every solved MILP is stored in
results/milp.csv and read from there in later runs; delete that file to solve them again.
"""
import csv
import threading
import time
from concurrent.futures import Future, ProcessPoolExecutor, ThreadPoolExecutor

import pandas as pd

import model as md
import solver as sv

RESULTS = md.DATA.parent / "results"
MILP_FILE = RESULTS / "milp.csv"
SUBSET = ("P-n40-k5", "A-n32-k5", "E-n30-k3", "E-n22-k4", "P-n22-k8", "P-n22-k2", "P-n20-k2", "P-n19-k2")
STEP = 0.05             # step of the search for the upper bound of delta, as a fraction of Q
ELITES = 5              # solutions that go on to the intensive simulation
CASE_LIMIT = 3600.0     # solver seconds per case (instance, alpha), as in the paper
TOTAL_LIMIT = 5 * 3600  # wall-clock limit of the whole experiment
WORKERS = 6             # MILPs solved at the same time, with solver.THREADS threads each


class TimeUp(Exception):
    """There is no time left for another MILP."""


def explore(inst, alpha, solve, demands):
    """Stage 1 (Algorithm 1): returns the promising solutions, the trace and whether it finished."""
    solved, promising, trace = [], {}, []

    def evaluate(delta):
        """Solve Z(delta), simulate its routes and return (expected cost, reliability)."""
        # an optimum of a smaller delta that also fits in Q - delta is an optimum of Z(delta)
        sol = next((s for s in solved if s.delta == delta or (s.optimal and s.delta <= delta
                    and md.max_load(inst, s.routes) <= inst.capacity - delta)), None)
        new = sol is None
        if new:
            if sum(s.seconds for s in solved) >= CASE_LIMIT:
                raise TimeUp
            sol = solve(inst, delta)
            solved.append(sol)
        cost, failures = md.simulate(inst, sol.routes, demands)
        mean, reliability = float(cost.mean()), float((failures == 0).mean())
        best = min((m for m, _ in promising.values()), default=float("inf"))
        key = md.format_routes(sol.routes)
        # recourse is never negative: a plan that costs more than `best` cannot improve it
        if key not in promising and sol.cost < best:
            promising[key] = (mean, sol)
        trace.append({"delta": delta, "new_milp": new, "optimal": sol.optimal, "planned": sol.cost,
                      "bound": sol.bound, "fast_mean": mean, "fast_reliability": reliability,
                      "seconds": sol.seconds if new else 0.0})
        return mean, reliability

    try:
        step, top = round(STEP * inst.capacity), inst.capacity - int(inst.demand.max())
        low, high = 0, min(step, top)
        while True:                                     # upper bound: first delta without failures
            e_high, reliability = evaluate(high)
            if reliability == 1 or high == top:
                break
            high = min(high + step, top)
        e_low, _ = evaluate(low)
        while high - low > 1:                           # the midpoint replaces the worse end
            mid = (low + high) // 2
            e_mid, _ = evaluate(mid)
            if e_low <= e_high:
                high, e_high = mid, e_mid
            else:
                low, e_low = mid, e_mid
        finished = True
    except TimeUp:
        finished = False
    return sorted(promising.values(), key=lambda p: p[0])[:ELITES], trace, finished


def assess(inst, solutions, demands):
    """Stages 2 and 3: intensive simulation and risk metrics of each solution, same scenarios for all."""
    return [{"delta": s.delta, "planned": s.cost, "vehicles": len(s.routes), "optimal": s.optimal,
             **md.risk_metrics(*md.simulate(inst, s.routes, demands)),
             "routes": md.format_routes(s.routes)} for s in solutions]


def sim_exact(inst, alpha, solve):
    """One case: returns the summary row, the elite rows and the trace of the search."""
    rng_fast, rng_long = md.case_rngs(inst.name, alpha)
    promising, trace, finished = explore(inst, alpha, solve, md.sample_demands(inst, alpha, md.FAST_REPLICAS, rng_fast))
    demands = md.sample_demands(inst, alpha, md.LONG_REPLICAS, rng_long)
    elites = assess(inst, [s for _, s in promising], demands)
    for row, (fast_mean, _) in zip(elites, promising):
        row["fast_mean"] = fast_mean
    base, = assess(inst, [solve(inst, 0)], demands)     # deterministic solution, delta = 0
    best = min(elites, key=lambda row: row["mean"])
    summary = {**best, "det_planned": base["planned"], "det_mean": base["mean"], "det_std": base["std"],
               "det_reliability": base["reliability"], "det_optimal": base["optimal"],
               "improvement_pct": 100 * (base["mean"] - best["mean"]) / base["mean"],
               "milps": sum(t["new_milp"] for t in trace), "not_proven": sum(t["new_milp"] and not t["optimal"] for t in trace),
               "solver_s": sum(t["seconds"] for t in trace), "finished": finished}
    return summary, elites, trace


class MilpStore:
    """Solves each (instance, delta) once, in worker processes, and keeps it in milp.csv."""

    def __init__(self, pool, deadline):
        self.pool, self.deadline, self.lock, self.futures = pool, deadline, threading.Lock(), {}
        if MILP_FILE.exists():
            for r in pd.read_csv(MILP_FILE).itertuples():
                self.futures[r.instance, r.delta] = done = Future()
                done.set_result(sv.Solution(r.delta, md.parse_routes(r.routes), r.cost, r.bound, r.optimal, r.seconds))

    def __call__(self, inst, delta):
        """Solution of Z(delta); cases that ask for the same MILP share it."""
        key = (inst.name, delta)
        with self.lock:
            owner = key not in self.futures
            if owner:
                if time.time() > self.deadline:
                    raise TimeUp
                self.futures[key] = self.pool.submit(sv.solve, inst, delta)
        sol = self.futures[key].result()
        if owner:
            self.save(inst, sol)
        return sol

    def save(self, inst, sol):
        """Append a solved MILP to milp.csv."""
        row = {"instance": inst.name, "delta": sol.delta, "cost": sol.cost, "bound": sol.bound,
               "gap_pct": 100 * (sol.cost - sol.bound) / sol.cost, "optimal": sol.optimal, "seconds": sol.seconds,
               "max_load": md.max_load(inst, sol.routes), "routes": md.format_routes(sol.routes)}
        with self.lock, open(MILP_FILE, "a", newline="") as file:
            writer = csv.DictWriter(file, row)
            if file.tell() == 0:
                writer.writeheader()
            writer.writerow(row)
        print(f"{inst.name:9s} delta={sol.delta:5d} cost={sol.cost:8.2f} gap={row['gap_pct']:5.2f}% "
              f"{sol.seconds:6.1f} s", flush=True)


def main():
    """Run every case of the subset and write summary.csv, elites.csv and trace.csv."""
    start = time.time()
    cases = [(name, alpha) for name in SUBSET for alpha in md.ALPHAS]
    with ProcessPoolExecutor(WORKERS) as pool, ThreadPoolExecutor(len(cases)) as threads:
        solve = MilpStore(pool, start + TOTAL_LIMIT)
        results = list(threads.map(lambda case: sim_exact(md.load_instance(case[0]), case[1], solve), cases))
    tag = lambda case, row: {"instance": case[0], "alpha": case[1], **row}
    tables = {"summary": [tag(c, r[0]) for c, r in zip(cases, results)],
              "elites": [tag(c, row) for c, r in zip(cases, results) for row in r[1]],
              "trace": [tag(c, {"step": k, **row}) for c, r in zip(cases, results) for k, row in enumerate(r[2])]}
    for name, rows in tables.items():
        pd.DataFrame(rows).sort_values(["instance", "alpha"], kind="stable").to_csv(RESULTS / f"{name}.csv", index=False)
    print(f"{len(cases)} cases in {time.time() - start:.0f} s")


if __name__ == "__main__":
    main()
