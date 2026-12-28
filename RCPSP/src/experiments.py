"""Runs the experiments and writes results/*.csv.   python experiments.py [part ...]

main       configuration of the paper, 1000 iterations, 32 seeds            (Tables 2-3)
long       the same with 5000 iterations, 5 seeds, and 50000, 1 seed; it also saves the state
           after 143 and 714 iterations, about 1000 and 5000 schedules      (Tables 2-6)
j90        set j90, 5000 iterations, 2 seeds                                 (Figures 7-8)
ablation   one component changed at a time, 1000 iterations, 5 seeds
nofbi7     without FBI but with 7000 iterations: the same number of schedules, 5 seeds
readings   other readings of points that the paper leaves open, 1000 iterations, 5 seeds
repeated   ablation of the learning when FBI is repeated until it does not improve, 5 seeds
ablation5  the comparison of beta rules with 5000 iterations, 3 seeds, j60 and j120
"""
from concurrent.futures import ProcessPoolExecutor
import csv, os, sys, time
from pathlib import Path
import instances as I, brdeh as B

RES = Path(__file__).parent.parent / "results"
WORKERS = min(2, os.cpu_count())
SETS = ["j30", "j60", "j120"]
C, LFT = B.Config, B.POLICIES.index("LFT")
VARIANTS = {
    "paper": C(),
    "beta not learned": C(beta_rule=1),
    "beta = 0.3": C(2, 0.3), "beta = 0.5": C(2, 0.5), "beta = 0.7": C(2, 0.7), "beta = 0.9": C(2, 0.9),
    "beta narrowing (ours)": C(3),
    "policy random": C(policy_rule=1),
    "policy LFT": C(policy_rule=2, policy=LFT),
    "nothing learned": C(1, policy_rule=1),
    "no FBI": C(fbi=0),
}
READINGS = {                                               # other readings of the paper's text
    "FBI: forward from every backward": C(fbi=2),
    "FBI: standard, one pass each way": C(fbi=3),
    "FBI: until no improvement": C(fbi=4),
    "units: first ones to become free": C(units=1),
    "best policy reused with p = 0.2": C(p_best=0.2),
}
REPEATED = {                                               # the learning ablation with repeated FBI
    "repeated FBI, beta not learned": C(beta_rule=1, fbi=4),
    "repeated FBI, nothing learned": C(1, policy_rule=1, fbi=4),
    "repeated FBI, beta narrowing (ours)": C(3, fbi=4),
}
_cache = {}


def job(a):
    name, variant, seed, iters = a
    if name not in _cache:
        ins = I.load(name)
        _cache[name] = ins, I.cpm(ins), B.prepare(ins)
    ins, lb, prep = _cache[name]
    out, hist, learned = B.run(ins, iters, seed, {**VARIANTS, **READINGS, **REPEATED}[variant], lb, prep)
    rows = []
    for r in out:
        B.check(ins, r["start"], r["ms"])
        rows.append([name, variant, seed, r["iters"], lb, r["ms"], r["ms_nopr"], r["schedules"],
                     r["pr_schedules"], f"{r['time']:.5f}", r["updates"], r["it_best"]])
    last = [name, variant, seed, iters[-1], f"{learned['mode']:.4f}", f"{learned['width']:.4f}",
            B.POLICIES[learned["policy"]]]
    return rows, last, [[name, variant, seed, int(h[0]), int(h[1]), f"{h[2]:.4f}", B.POLICIES[int(h[3])]]
                        for h in hist]


def execute(file, jobs):
    t = time.time()
    RES.mkdir(exist_ok=True)
    B.run(I.load("j301_1"), (20,))                         # compile once
    with ProcessPoolExecutor(WORKERS) as pool:
        res = list(pool.map(job, jobs, chunksize=10))
    head = ("instance variant seed iters cpm makespan makespan_nopr schedules pr_schedules time "
            "records it_best").split()
    files = [(file, head, [r for a in res for r in a[0]]),
             (file + "_learned", "instance variant seed iters mode width policy".split(), [a[1] for a in res])]
    if file == "long50000":                                # every improvement of the best makespan
        files.append((file + "_records", "instance variant seed iter makespan beta policy".split(),
                      [r for a in res for r in a[2]]))
    for name, h, rows in files:
        with open(RES / f"{name}.csv", "w", newline="") as f:
            w = csv.writer(f); w.writerow(h); w.writerows(rows)
    print(f"{file}: {len(jobs)} runs, {time.time() - t:.0f} s", flush=True)


ALL = lambda sets=SETS: [n for s in sets for n in I.names(s)]
PARTS = {
    "main": lambda: execute("main", [(n, "paper", s, (1000,)) for s in range(1, 33) for n in ALL()]),
    "long": lambda: (
        execute("long5000", [(n, "paper", s, (143, 714, 1000, 5000)) for s in range(1, 6) for n in ALL()]),
        execute("long50000", [(n, "paper", 1, (1000, 5000, 50000)) for n in ALL()])),
    "j90": lambda: execute("j90", [(n, "paper", s, (1000, 5000)) for s in (1, 2) for n in ALL(["j90"])]),
    "ablation": lambda: execute("ablation", [(n, v, s, (1000,)) for v in VARIANTS if v != "paper"
                             for s in range(1, 6) for n in ALL()]),
    "nofbi7": lambda: execute("ablation_nofbi7", [(n, "no FBI", s, (7000,)) for s in range(1, 6) for n in ALL()]),
    "readings": lambda: execute("readings", [(n, v, s, (1000,)) for v in READINGS for s in range(1, 6) for n in ALL()]),
    "repeated": lambda: execute("repeated", [(n, v, s, (1000,)) for v in REPEATED for s in range(1, 6) for n in ALL()]),
    "ablation5": lambda: execute("ablation5000", [
        (n, v, s, (1000, 5000)) for v in ("beta not learned", "beta = 0.7", "beta narrowing (ours)")
        for s in range(1, 4) for n in ALL(["j60", "j120"])]),
}

if __name__ == "__main__":
    for part in sys.argv[1:] or PARTS:
        PARTS[part]()
