"""E1 (our sim-learnheuristic against the paper) and E2 (with and without Numba, 1 and 12
threads). Each experiment rewrites its CSV. From simLearnCDP/:

    uv run python src/experiments.py e1 e2                          into results/, about 3 h
    uv run python src/experiments.py e2                             only E2, about 20 min
    uv run python src/experiments.py e1 e2 --seconds 1 --out DIR    short test
"""
import argparse
from pathlib import Path

import pandas as pd

from model import SRC, instance_names
from search import THREADS, solve, solve_without_numba

RESULTS = SRC.parent / "results"
REFERENCE = SRC.parent / "docs" / "paper_reference.csv"    # Tables 3 and 4 of the paper
CSV = {"e1": "e1_simlearn.csv", "e2": "e2_performance.csv"}
SEED = 1
E2_INSTANCES = ("GKD-b_11", "GKD-b_41", "GKD-c_01")


def runs(experiment):
    """(instance, level, mode, threads) of every run of an experiment, one after another."""
    if experiment == "e1":
        return [(name, level, "numba", THREADS)
                for level in ("high", "low") for name in instance_names()]
    return [(name, "high", mode, threads)
            for name in E2_INSTANCES for mode in ("python", "numba") for threads in (1, THREADS)]


def label(beta):
    """Geometric parameter as text; the greedy solution has none."""
    return "greedy" if beta is None else f"{beta:g}"


def csv_row(mode, result):
    """Everything kept from one run; lists are written as "a b c"."""
    keys = ("threads", "seed", "time_limit", "value", "f", "R", "generated", "simulated",
            "search_seconds", "cpu_seconds", "p_error", "observations")
    finals = result["finalists"]
    return ({"instance": result["instance"], "level": result["level"], "mode": mode}
            | {key: result[key] for key in keys}
            | {"time_best": result["time"], "beta": label(result["beta"])}
            | {f"beta_hat{i}": b for i, b in enumerate(result["beta_hat"])}
            | {"nodes": " ".join(map(str, result["nodes"])),
               "finalist_betas": " ".join(label(e["beta"]) for e in finals),
               "finalist_values": " ".join(f"{e['value']:.6g}" for e in finals)})


def against_paper(paper, row):
    """Figures of the paper for an E1 run and the gap of our value, in %."""
    theirs = paper.at[row["instance"], row["level"]]
    return {"paper_det": paper.at[row["instance"], "det"], "paper_value": theirs,
            "paper_R": paper.at[row["instance"], row["level"] + "_R"],
            "gap": 100 * (row["value"] - theirs) / theirs}


def run(experiment, out, seconds):
    """Run one experiment, saving its CSV after every run."""
    paper, rows = pd.read_csv(REFERENCE, index_col="instance"), []
    todo = runs(experiment)
    for number, (name, level, mode, threads) in enumerate(todo, 1):
        solver = solve if mode == "numba" else solve_without_numba
        result = solver(name, level, seed=SEED, threads=threads, seconds=seconds)
        assert result["numba"] == (mode == "numba"), "is NUMBA_DISABLE_JIT set?"
        row = csv_row(mode, result)
        row |= (against_paper(paper, row) if experiment == "e1"
                else {"per_second": row["generated"] / row["search_seconds"]})
        rows.append(row)
        pd.DataFrame(rows).to_csv(out / CSV[experiment], index=False)
        busy = 100 * row["cpu_seconds"] / (row["search_seconds"] * threads)
        print(f"{experiment} {number}/{len(todo)} {name} {level} {mode} {threads}: "
              f"value={row['value']:.3f} generated={row['generated']} CPU {busy:.0f}%", flush=True)


def main():
    """Run the experiments asked for."""
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("experiments", nargs="+", choices=("e1", "e2"))
    parser.add_argument("--out", type=Path, default=RESULTS, help="output folder")
    parser.add_argument("--seconds", type=float, help="time limit of every run (short test)")
    args = parser.parse_args()
    if args.seconds is not None and args.out.resolve() == RESULTS:
        parser.error("a short test needs --out, so that results/ is not overwritten")
    args.out.mkdir(parents=True, exist_ok=True)
    for experiment in args.experiments:
        run(experiment, args.out, args.seconds)


if __name__ == "__main__":
    main()
