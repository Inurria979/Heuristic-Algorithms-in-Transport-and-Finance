# Agile optimization of the two-echelon VRP with pickup and delivery: Numba vs Julia

Lab activity on agile optimization. Vehicles leave a depot, deliver raw material to stores,
collect finished products there and take them to customers (`2E-VRP-PD`). Following Martins,
Hirsch and Juan (2021), we implement the savings heuristic **LH** and its biased-randomised,
parallel version **BRLH**, reproduce the experiments of the paper and add a comparison between
**Python + Numba** and **Julia**.

## Files

| Path | Contents |
|---|---|
| [`src/analysis.ipynb`](src/analysis.ipynb) | **Main deliverable**: validation on the real instance `a1` → tables and figures of the article, from the saved results |
| [`src/brlh.py`](src/brlh.py), [`src/brlh.jl`](src/brlh.jl) | LH and BRLH, twin programs (same seed, same solution), with a checker of all the constraints |
| [`src/baselines.py`](src/baselines.py) | AH heuristic (Abdulkader et al., 2018) and exact optimum of the small instances |
| [`src/instances.py`](src/instances.py) | Instance reader and generator |
| [`src/experiments.py`](src/experiments.py), [`src/experiments.jl`](src/experiments.jl) | Main experiments |
| `src/batch_cost.py`, `src/batch_cost.jl`, `src/threads.jl`, `src/gc_pauses.jl` | Extra measurements quoted in the article |
| [`data/`](data/) | The 80 instances: `a1` is real, `sa*` (small) and `sb*` (large) are synthetic |
| [`docs/`](docs/) | 3-page article (`.tex`, its figure and PDF) |
| [`results/`](results/) | CSVs written by the scripts, and `table_costs.csv` and `figures/` written by the notebook |

## Usage

Requires [uv](https://docs.astral.sh/uv/), and Julia 1.12 for the Julia side (no packages).
This project pins **Python 3.13**; `uv.lock` has the versions the saved results were produced with.

```bash
uv sync    # numpy, scipy, pandas, matplotlib, numba (+ ipykernel)
```

The notebook reads the saved results and does not repeat the experiments. Headless:

```bash
uv run --with nbconvert jupyter nbconvert --to notebook --execute --inplace src/analysis.ipynb
```

One solution:

```bash
cd src
uv run python -c "import instances as I, brlh as B; print(B.solve(I.load('sb20'), nruns=64, nthreads=2))"
julia -t 2,0 -e 'include("brlh.jl"); println(BRLH.solve(BRLH.load_instance("../data/sb20.txt"); nruns=64, nthreads=2))'
```

Repeating the experiments **overwrites `results/`** (about 1 h). `cold` also needs `julia` in the PATH:

```bash
cd src
uv run python experiments.py speed cold budget quality runs
julia -t 2,0 experiments.jl        # keep the ",0": it removes an extra thread that slows it down
uv run python batch_cost.py
julia -t 2,0 batch_cost.jl
julia -t 2,0 gc_pauses.jl
julia -t 2 threads.jl; julia -t 2,0 threads.jl
```

## Method in short

* **Instances.** The 80 original files are not public. `a1` comes from Table 6.1 of
  Abdulkader's thesis (Univ. of Manitoba, 2017); the other 79 are synthetic, with its rules and the
  same sizes. Absolute costs are comparable with the paper only on `a1`.
* **BRLH.** Savings heuristic with a geometric choice of the next edge, β drawn from
  [0.45, 0.75] in every run, plus a precedence-aware 2-opt and a hash map with the best order
  of every set of nodes. 64 parallel runs, best one kept.
* **Quality.** 10 repetitions per instance; LH, BRLH with 1 and 64 runs, BRLH for 5 s, AH and, on
  the small instances, the exact optimum.
* **Languages.** Equal work (64 runs) and equal time (5 ms to 1 s), on 2 cores.

Differences from the paper: 5 min per stop count towards the 8 h limit but not towards the cost
(from the thesis); customers left without supplier are inserted at the cheapest feasible
position; edges that can never be used again are dropped when found; the hash map is filled
after each batch of runs; the paper's MAC metaheuristic is not re-implemented; the corrective
step of AH is our interpretation of an outline.

## Results (saved run)

On `a1` the code returns the published values: AH 479.19, BRLH 398.3 (1 run) and 386.9 (64
runs, optimum). Mean gap (%) of the best of 10 repetitions
([`results/quality.csv`](results/quality.csv)):

| Instances | LH vs AH | BRLH 64 vs AH | same, in the paper | BRLH 64 vs LH | same, in the paper |
|---|---|---|---|---|---|
| Large, tight inventory | −12.9 | −20.1 | −25 | −8.2 | −11 |
| Large, relaxed | −10.0 | −17.7 | −24 | −8.4 | −10 |
| Large, abundant | −5.9 | −12.0 | −19 | −6.4 | −8 |

| 64 runs, 150 customers | 1 thread | 2 threads | Gap to best known in 1 s | Largest delay |
|---|---|---|---|---|
| Julia | 13.7 ms | 8.0 ms | 2.01 % | 81 ms |
| Numba | 19.4 ms | 11.6 ms | 2.11 % | 13 ms |

* On the small instances BRLH with 64 runs is 7.5 % from the optimum (7 % from MAC in the paper).
* Julia is about 1.4 times faster, but with equal time the costs differ by 0.1–0.3 points.
* `sb05` is left out of the averages: LH finds no feasible solution. BRLH with 64 runs always does.
