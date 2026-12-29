"""Checks of section 9 of docs/explicacion_paper.md, including the independent verification of
the CSVs of E1 and E2. From simLearnCDP/: uv run python src/checks.py [folder, default results/]
Prints PASS/FAIL, rewrites *_verified.csv and exits with code 1 if anything fails."""
import sys
from math import isclose
from pathlib import Path

import matplotlib.pyplot  # noqa: F401  (imported to test that it does not turn the GIL on)
import numpy as np
import pandas as pd

from experiments import CSV, REFERENCE, RESULTS, SEED, against_paper, runs
from model import (Instance, black_box, conditions, instance_names, kernel, load_instance,
                   make_world, total_capacity)
from search import solve, solve_without_numba

# Table 2 of the paper, typed again so that the recalculations do not reuse model.py
TABLE2 = {"high": ((-1.5, 0.005, 2.0, 1.0), 10.0), "low": ((-0.7, 0.010, 0.8, 1.0), 5.0)}
PRINTED_MEANS = {"det": 71.5, "high": 61.7, "high_R": 0.97, "low": 64.7, "low_R": 0.99}
SHORT_RUNS = [("GKD-b_11", "high"), ("GKD-b_11", "low"), ("GKD-b_41", "high"), ("GKD-c_01", "low")]
VERIFY_SEED = 20261228      # draws of the verification, unrelated to those of the search
SCENARIOS = 100_000


def check_data():
    """The GIL is off, the 40 instances are well read and the paper reference is complete."""
    instances = [load_instance(name) for name in instance_names()]
    wrong = [i.name for i in instances if not (np.array_equal(i.d, i.d.T)
             and not np.diag(i.d).any() and abs(i.demand - 0.2 * i.cap.sum()) <= 1)]
    paper = pd.read_csv(REFERENCE, index_col="instance")
    means_ok = all(round(float(paper[c].mean()), 2 if c.endswith("_R") else 1) == printed
                   for c, printed in PRINTED_MEANS.items())
    ok = len(instances) == len(paper) == 40 and not wrong and means_ok
    return ok and not sys._is_gil_enabled(), [
        f"{len(instances)} instances, {len(wrong)} wrong; reference means ok: {means_ok}; "
        f"GIL enabled: {sys._is_gil_enabled()}"]


@kernel
def sample(node, world, draws, rng, counts):
    """`draws` capacities of one node, drawn with the kernel of the simulation."""
    x = np.empty(draws)
    for k in range(draws):
        x[k] = total_capacity(node, world, rng, counts)
    return x


def check_lognormal():
    """1. Mean c and variance factor * c of the log-normal capacities (1e6 draws each)."""
    inst = Instance("moments", np.array([10.0, 100.0, 1000.0]), 0.0, np.zeros((3, 3)))
    ok, lines = True, []
    for level, (_, factor) in TABLE2.items():
        world = make_world(inst, level, *conditions(inst.name, 3))
        for node in (0, 2):     # even nodes are the stochastic ones
            x = sample(np.array([node]), world, 10**6, np.random.default_rng(node),
                       np.zeros((2, 3), np.int64))
            mean, var = x.mean() / inst.cap[node], x.var() / (factor * inst.cap[node])
            ok &= abs(mean - 1) < 0.005 and abs(var - 1) < 0.03
            lines.append(f"{level} c={inst.cap[node]:g}: mean x{mean:.4f} var x{var:.4f}")
    return ok, lines


def check_p_true():
    """2. Black box probabilities of Fig. 5 (sd, od = 0, 0 and 1, 1)."""
    ok, lines, both = True, [], np.array([0, 1])
    for level, c, worst, best in (("high", 10.0, 0.19, 0.82), ("low", 100.0, 0.57, 0.89)):
        p = black_box(c, both, both, level)
        ok &= np.array_equal(p.round(2), [worst, best])
        lines.append(f"{level} c={c:g}: {p.round(3).tolist()}")
    return ok, lines


def recalculate(inst, level, nodes, rng):
    """Exact f(S) and Monte Carlo R(S) with vectorised NumPy, without the kernels."""
    (b0, b1, b2, b3), factor = TABLE2[level]
    S = np.array(nodes)
    f = inst.d[np.ix_(S, S)][~np.eye(S.size, dtype=bool)].min()
    sd, od = conditions(inst.name, inst.cap.size)
    odd, even = S[S % 2 == 1], inst.cap[S[S % 2 == 0]]
    p = 1 / (1 + np.exp(-(b0 + b1 * inst.cap[odd] + b2 * sd[odd] + b3 * od[odd])))
    s2 = np.log(1 + factor * even / even**2)
    total = rng.lognormal(np.log(even) - s2 / 2, np.sqrt(s2), (SCENARIOS, even.size)).sum(1)
    total += (rng.random((SCENARIOS, odd.size)) < p) @ inst.cap[odd]
    return float(f), float((total >= inst.demand).mean())


def verify_row(row, paper, rng):
    """Recalculate one stored run; return the new figures and the names of what disagrees."""
    inst = load_instance(row["instance"])
    nodes = [int(v) for v in row["nodes"].split()]
    if not (len(nodes) == len(set(nodes)) >= 2 and 0 <= min(nodes) and max(nodes) < inst.cap.size):
        return {}, ["nodes"]
    f, R = recalculate(inst, row["level"], nodes, rng)
    error = np.sqrt(max(R * (1 - R), 0.001) / 1000)     # of an estimate with 1000 scenarios
    wrong = {"seed": row["seed"] != SEED, "f": f != row["f"], "R": abs(R - row["R"]) > 5 * error,
             "value": not isclose(row["value"], row["f"] * row["R"], rel_tol=1e-12)}
    if paper is not None:       # E1: figures of the paper and gap
        wrong |= {key: not isclose(row[key], right, abs_tol=1e-9)
                  for key, right in against_paper(paper, row).items()}
    return ({"f_check": f, "R_check": R, "value_check": f * R},
            [name for name, bad in wrong.items() if bad])


def verify_csv(path, experiment, paper, rng):
    """Verify every run of a CSV and save the recalculated figures; return the errors."""
    rows = pd.read_csv(path, dtype={"nodes": str}).to_dict("records")
    found = sorted((r["instance"], r["level"], r["mode"], r["threads"]) for r in rows)
    errors = [] if found == sorted(runs(experiment)) else ["missing, repeated or extra runs"]
    verified = []
    for row in rows:
        new, wrong = verify_row(row, paper if experiment == "e1" else None, rng)
        keys = ("instance", "level", "mode", "threads", "f", "R", "value")
        verified.append({key: row[key] for key in keys} | new)
        if wrong:
            errors.append(f"{row['instance']} {row['level']} {row['mode']}: wrong {wrong}")
    pd.DataFrame(verified).to_csv(path.with_name(f"{path.stem}_verified.csv"), index=False)
    return errors


def check_csvs(folder):
    """3. f, R, value and paper figures of every final solution of E1 and E2."""
    paper, rng = pd.read_csv(REFERENCE, index_col="instance"), np.random.default_rng(VERIFY_SEED)
    errors = [f"{CSV[e]}: {error}" for e in ("e1", "e2")
              for error in verify_csv(folder / CSV[e], e, paper, rng)]
    return not errors, [f"{folder}: {len(errors)} errors", *errors]


def check_white_box():
    """4. After a short reproducible search the white box is close to the black box."""
    results = [solve(name, level, threads=1, solutions=20) for name, level in SHORT_RUNS]
    lines = [f"{r['instance']} {r['level']}: beta = {np.round(r['beta_hat'], 4).tolist()} vs "
             f"{TABLE2[r['level']][0]}, max |p_hat - p| = {r['p_error']:.4f}" for r in results]
    return all(r["p_error"] <= 0.05 for r in results), lines


def comparable(result):
    """Everything in a result that must not depend on the clock or on Numba."""
    clock = {"numba", "time", "time_limit", "search_seconds", "cpu_seconds", "finalists"}
    finalists = [(e["nodes"], e["R"], e["beta"]) for e in result["finalists"]]
    return {k: v for k, v in result.items() if k not in clock}, finalists


def check_numba_equals_python():
    """5. Same seed and number of solutions: same result, run twice and without Numba."""
    ok, lines, options = True, [], {"seed": 7, "threads": 1, "solutions": 3}
    for name, level in SHORT_RUNS:
        results = [solve(name, level, **options), solve(name, level, **options),
                   solve_without_numba(name, level, **options)]
        same = comparable(results[0]) == comparable(results[1]) == comparable(results[2])
        ok &= same and [r["numba"] for r in results] == [True, True, False]
        lines.append(f"{name} {level}: {'identical' if same else 'DIFFERENT'}, "
                     f"{results[0]['search_seconds']:.3f} vs {results[2]['search_seconds']:.1f} s")
    return ok, lines


def main():
    """Run every check; exit code 1 if any fails."""
    folder = Path(sys.argv[1]) if len(sys.argv) > 1 else RESULTS
    checks = {"0. data, paper reference and free threading": check_data,
              "1. log-normal moments": check_lognormal,
              "2. true probabilities": check_p_true,
              "3. final solutions of E1 and E2": lambda: check_csvs(folder),
              "4. white box close to black box": check_white_box,
              "5. with and without Numba": check_numba_equals_python}
    passed = 0
    for title, check in checks.items():
        try:
            ok, lines = check()
        except Exception as error:      # an exception is a failure of that check
            ok, lines = False, [repr(error)]
        print(f"[{'PASS' if ok else 'FAIL'}] {title}", *lines, sep="\n       ", flush=True)
        passed += ok
    print(f"\n{passed}/{len(checks)} checks passed")
    sys.exit(0 if passed == len(checks) else 1)


if __name__ == "__main__":
    main()
