"""Cost of the parallel runs alone, without preprocessing or hash map (twin of batch_cost.jl).
Writes results/batch_cost_numba.csv."""
import time
from pathlib import Path
from numba import set_num_threads
import instances as I, brlh as B

S = [I.load(f"sb{k:02d}") for k in range(1, 61) if (k - 1) % 5 in (1, 3, 4)]
B.solve_time(S[0], .01, 1, 2); set_num_threads(2)
with open(Path(__file__).parent.parent / "results" / "batch_cost_numba.csv", "w") as f:
    f.write("rep,parallel_ms_per_batch\n")
    for rep in range(1, 4):
        total = 0.0
        for i in S:
            s = B.Solver(i, 64, 2)
            for k in range(200):
                t = time.perf_counter()
                B.run_batch(*s.pre, i.R, i.C, i.Q, i.L, i.serv, i.dem, i.prod, i.inv, False, 5001,
                            64 * k, 64, 2, *s.buf)
                total += time.perf_counter() - t
        f.write(f"{rep},{total * 1e3 / 200 / len(S)}\n")
