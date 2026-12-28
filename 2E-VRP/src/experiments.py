"""Runs the experiments with Python + Numba.   python experiments.py [quality|runs|speed|budget|cold]

quality  Tables 1-4 of the paper: LH, BRLH' (1 run), BRLH (64), BRLH* (time limit), AH, optimum
runs     Figures 5-7: solution quality against the number of runs (1..4096)
speed    Numba vs Julia: same work (64 runs), wall-clock time     -> also in experiments.jl
budget   Numba vs Julia: same time budget, cost and runs completed -> also in experiments.jl
cold     Numba vs Julia: whole process from launch to first solution, compilation included
"""
import csv, os, shutil, subprocess, sys, time
from pathlib import Path
import instances as I

RES = Path(__file__).parent.parent / "results"
REPS = 10                                          # repetitions (seeds), as in the paper
STAR = 5.0                                         # seconds of BRLH*, as in the paper
RUNS = [1, 8, 16, 32, 64, 128, 256, 512, 1024, 2048, 4096]
BUDGETS = [0.005, 0.01, 0.02, 0.05, 0.1, 0.25, 0.5, 1.0]
BUDGET_SET = [f"sb{k:02d}" for k in range(1, 61) if (k - 1) % 5 in (1, 3, 4)]   # |C| = 50, 100, 150
NT = min(2, os.cpu_count())


def write(name, header, rows):
    RES.mkdir(exist_ok=True)
    with open(RES / name, "w", newline="") as f:
        w = csv.writer(f); w.writerow(header); w.writerows(rows)
    print("written", name, len(rows), flush=True)


def seed_of(rep, method):                          # disjoint seeds for every method
    return 1000 * method + rep


def warm_up():
    import brlh as B
    for nt in (1, NT):
        B.solve(I.load("a1"), 64, 1, nt); B.solve(I.load("a1"), det=True, nthreads=nt)
        B.solve_time(I.load("a1"), 0.01, 1, nt)


def quality():
    import brlh as B, baselines as X
    warm_up(); rows = []
    for name in I.SMALL + I.LARGE:
        ins = I.load(name)
        opt = X.optimum(ins) if name in I.SMALL else ""
        def add(method, rep, sol, t, runs):
            if sol[1]:
                B.check(ins, *sol[:3])
            rows.append([name, I.scenario_of(name), ins.R, ins.C, method, rep, sol[0], t, runs, opt])
        t = time.perf_counter(); s = X.ah(ins); add("AH", 1, s, time.perf_counter() - t, 1)
        t = time.perf_counter(); s = B.solve(ins, det=True); add("LH", 1, s, time.perf_counter() - t, 1)
        for rep in range(1, REPS + 1):
            for m, (label, k) in enumerate((("BRLH_1", 1), ("BRLH_64", 64)), 1):
                t = time.perf_counter(); s = B.solve(ins, k, seed_of(rep, m), NT)
                add(label, rep, s, time.perf_counter() - t, k)
        s = B.solve_time(ins, STAR, seed_of(1, 3), NT); add("BRLH_5s", 1, s, STAR, s[3])
    write("quality.csv", "instance scenario R C method rep cost time runs optimum".split(), rows)


def runs():
    import brlh as B
    warm_up(); rows = []
    for name in I.SMALL + I.LARGE:
        ins = I.load(name)
        for k in RUNS:
            for rep in range(1, REPS + 1):
                rows.append([name, I.scenario_of(name), k, rep,
                             B.solve(ins, k, seed_of(rep, 4), NT)[0]])
    write("runs.csv", "instance scenario runs rep cost".split(), rows)


def speed():
    import brlh as B
    warm_up(); rows = []
    for name in I.SMALL + I.LARGE:
        ins = I.load(name)
        for nt in (1, NT):
            for rep in range(1, REPS + 1):
                t = time.perf_counter(); s = B.solve(ins, 64, rep, nt); t = time.perf_counter() - t
                rows.append(["numba", name, ins.R, ins.C, nt, rep, t, repr(s[0])])
        for rep in range(1, REPS + 1):
            t = time.perf_counter(); B.preprocess(ins.x, ins.y, ins.R, ins.C)
            rows.append(["numba", name, ins.R, ins.C, 0, rep, time.perf_counter() - t, ""])
    write("speed_numba.csv", "language instance R C threads rep time cost".split(), rows)


def budget():
    import brlh as B
    warm_up(); rows = []
    for name in BUDGET_SET:
        ins = I.load(name)
        for b in BUDGETS:
            for rep in range(1, REPS + 1):
                t = time.perf_counter(); s = B.solve_time(ins, b, seed_of(rep, 5), NT)
                rows.append(["numba", name, b, rep, repr(s[0]), s[3], time.perf_counter() - t])
    write("budget_numba.csv", "language instance budget rep cost runs time".split(), rows)


def cold():
    here, rows = Path(__file__).parent, []
    py = "import instances as I, brlh as B; print(B.solve(I.load('sb20'), 64, 1, 1)[0])"
    jl = 'include("brlh.jl"); println(BRLH.solve(BRLH.load_instance("../data/sb20.txt"))[1])'
    def run(label, cmd, rep):
        t = time.perf_counter()
        subprocess.run(cmd, cwd=here, check=True, capture_output=True)
        rows.append([label, rep, time.perf_counter() - t])
    for rep in range(1, 6):
        shutil.rmtree(here / "__pycache__", ignore_errors=True)
        run("numba, first ever run", [sys.executable, "-c", py], rep)
        run("numba, cached on disk", [sys.executable, "-c", py], rep)
        run("julia", ["julia", "-t", "1,0", "-e", jl], rep)
    write("cold.csv", "case rep time".split(), rows)


if __name__ == "__main__":
    for what in sys.argv[1:] or ["quality", "runs", "speed", "budget", "cold"]:
        {"quality": quality, "runs": runs, "speed": speed, "budget": budget, "cold": cold}[what]()
