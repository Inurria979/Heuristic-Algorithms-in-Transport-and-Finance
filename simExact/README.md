# simExact: sim-exact method for the VRP with stochastic demands

Implementation of the **sim-exact** method of Juan, Uguina, Escoto and Medina (2026), *Sim-Exact Methods for Stochastic
Optimization: A Complementary Approach to Simheuristics* (Mathematics 14(9), 1518), on its case study, the **Vehicle Routing
Problem with Stochastic Demands (VRPSD)**, following the course slides in [`docs/`](docs/). Everything runs on open-source software.

## Problem

* Identical vehicles of capacity `Q`, a depot and customers visited once. The number of vehicles is free and distances are Euclidean, not rounded.
* Demands are only known on arrival: `D_i ~ LogNormal`, `E[D_i] = d_i`, `Var[D_i] = α d_i`, with `α` = 0.05, 0.25 and 0.75. The code generates them.
* **Recourse.** When the load runs out at customer `i`, the vehicle goes to the depot, reloads and comes back: `2 c_0i`. Neither the slides nor
  the paper give the formula; it is consistent with the costs published by the authors (one to four round trips explain the maximum cost of the 169 rows with failures).
* Objective: planned distance + expected recourse.

## Method

| Stage | What it does |
|---|---|
| 1. Exploration | Solves the deterministic MILP `Z(δ)`, with capacity `Q − δ`, and prices its routes with a **fast simulation** (1,000 replicas). The feedback moves the safety stock `δ`: it is raised until the reliability is 100 % (`δ_UB`) and then bisected from `δ_LB = 0`, the midpoint replacing the worse end, until the interval is 1 |
| 2. Intensive simulation | The 5 best promising solutions, in 10,000 **new** scenarios, the same for all of them |
| 3. Risk analysis | Expected cost, standard deviation, P95, CVaR95, reliability and failures of each elite solution |

`Z(δ)` is the single-commodity flow model of the slides, solved with **HiGHS**. Rounded capacity cuts at the root and a starting solution (savings with biased
randomisation + 2-opt) speed it up without changing the optimum. OSQP, the solver of [`../POP/`](../POP/), cannot be used: it has no integer variables. In a short
trial with SCIP and OR-Tools CP-SAT, HiGHS with cuts and CP-SAT proved the same three of four instances optimal (`δ = 0`).

### Sim-exact and simheuristics

| | Sim-exact (here) | Simheuristic (e.g. [`../simTOP/`](../simTOP/)) |
|---|---|---|
| Who proposes solutions | an exact solver, on a deterministic model | a heuristic or metaheuristic |
| Guarantee | optimality of each deterministic subproblem | none |
| What the simulation feeds back | a parameter of the model (`δ`) | which solutions to keep and where to search |
| Simulation effort | fast in the search, intensive for the elite | the same scheme |
| Bottleneck | the MILP: tens of nodes | scales to much larger instances |

## Decisions and differences from the paper

* **8 of the 16 instances** (19 to 40 nodes). The goal is to learn the methodology; with the limits of the paper the whole set could need up to 48 h of solver time (16 × 3 × 1 h, an upper bound, not a measurement).
* HiGHS instead of Gurobi, with 10 min per MILP and 1 h of solver time per case, as in the paper.
* Not given by the slides or the paper, chosen by us: steps of 5 % of `Q` to find `δ_UB`, and 5 elite solutions.
* `δ` cannot exceed `Q − max d_i`; otherwise the largest customer would not fit.
* An optimum of `Z(δ)` that fits in a smaller capacity is reused instead of solving again, and the three variances share the MILPs.
* A solution is *promising* if its planned cost is below the best expected cost so far.
* SAA is not implemented: its results are those published by the authors.

## Results

Expected cost in 10,000 scenarios. *Det.* is the plan with `δ = 0`; *Authors* is their published sim-exact cost.

| Instance | α | δ | Det. | Reliab. det. | Sim-exact | Reliab. | Improv. % | Authors |
|---|---|---|---|---|---|---|---|---|
| `A-n32-k5` | 0.05 | 5 | 820.04 | 54.7 % | 797.64 | 99.6 % | 2.73 | 798.00 |
| `A-n32-k5` | 0.25 | 5 | 869.93 | 28.5 % | 816.39 | 79.1 % | 6.15 | 820.85 |
| `A-n32-k5` | 0.75 | 10 | 898.99 | 22.7 % | 863.71 | 78.2 % | 3.92 | 866.75 |
| `E-n22-k4` | 0.05 | 0 | 375.28 | 100.0 % | 375.28 | 100.0 % | 0.00 | 375.28 |
| `E-n22-k4` | 0.25 | 0 | 375.49 | 99.5 % | 375.49 | 99.5 % | 0.00 | 375.54 |
| `E-n22-k4` | 0.75 | 0 | 378.37 | 93.0 % | 378.37 | 93.0 % | 0.00 | 378.19 |
| `E-n30-k3` | 0.05 | 225 | 505.01 | 100.0 % | 505.01 | 100.0 % | 0.00 | 505.01 |
| `E-n30-k3` | 0.25 | 225 | 505.01 | 100.0 % | 505.01 | 100.0 % | 0.00 | 505.01 |
| `E-n30-k3` | 0.75 | 225 | 505.01 | 100.0 % | 505.01 | 100.0 % | 0.00 | 505.01 |
| `P-n19-k2` | 0.05 | 0 | 217.28 | 85.4 % | 217.28 | 85.4 % | 0.00 | 217.16 |
| `P-n19-k2` | 0.25 | 8 | 225.37 | 60.5 % | 222.29 | 96.2 % | 1.36 | 222.33 |
| `P-n19-k2` | 0.75 | 8 | 231.46 | 46.6 % | 227.33 | 84.8 % | 1.79 | 227.32 |
| `P-n20-k2` | 0.05 | 4 | 226.18 | 63.6 % | 221.22 | 92.5 % | 2.19 | 220.38 |
| `P-n20-k2` | 0.25 | 0 | 230.01 | 53.3 % | 230.01 | 53.3 % | 0.00 | 235.75 |
| `P-n20-k2` | 0.75 | 0 | 234.87 | 43.8 % | 234.87 | 43.8 % | 0.00 | 239.02 |
| `P-n22-k2` | 0.05 | 4 | 229.35 | 63.6 % | 223.44 | 95.6 % | 2.58 | 224.29 |
| `P-n22-k2` | 0.25 | 3 | 232.18 | 55.3 % | 231.49 | 68.7 % | 0.30 | 228.96 |
| `P-n22-k2` | 0.75 | 0 | 236.44 | 46.6 % | 236.44 | 46.6 % | 0.00 | 232.71 |
| `P-n22-k8` | 0.05 | 75 | 620.17 | 50.0 % | 589.39 | 100.0 % | 4.96 | 589.39 |
| `P-n22-k8` | 0.25 | 75 | 620.09 | 50.1 % | 589.40 | 100.0 % | 4.95 | 589.41 |
| `P-n22-k8` | 0.75 | 75 | 620.47 | 49.6 % | 591.01 | 96.6 % | 4.75 | 592.03 |
| `P-n40-k5` | 0.05 | 7 | 466.13 | 78.0 % | 464.51 | 100.0 % | 0.35 | 464.51 |
| `P-n40-k5` | 0.25 | 7 | 470.95 | 60.2 % | 467.06 | 89.7 % | 0.83 | 467.35 |
| `P-n40-k5` | 0.75 | 7 | 477.64 | 47.7 % | 474.28 | 64.1 % | 0.70 | 474.92 |

* The safety stock lowers the expected cost in 14 of 24 cases: 1.57 % on average over the 24, up to 6.15 %.
* 58 of the 66 different MILPs were proven optimal; the other 8 (`A-n32-k5`, `P-n40-k5`) stopped at 10 min with gaps of 0.8–4.7 %. The 24 chosen plans are proven optima of their `Z(δ)`.
* 19 of 24 costs are within 0.5 % of the authors' sim-exact; the rest between −2.4 and +1.6 %.
* The averages of the slides (2.80, 3.31 and 3.37 %) are **not comparable** with ours: 16 instances, and measured against the best-known deterministic solution.

## Files

| Path | Contents |
|---|---|
| [`src/simexact.ipynb`](src/simexact.ipynb) | **Main deliverable**: the method step by step, results and comparison |
| [`src/model.py`](src/model.py) | instances, lognormal demands, simulator (Numba), risk metrics |
| [`src/solver.py`](src/solver.py) | the MILP `Z(δ)`, capacity cuts and starting solution |
| [`src/simexact.py`](src/simexact.py) | the three stages and the experiment |
| [`src/checks.py`](src/checks.py) | solver against enumeration, demand moments, recourse by hand, stored results |
| [`data/`](data/) | the 16 `.vrp` instances and `authors_all_solutions_stats.csv`, unmodified, from the [authors' repository](https://github.com/MarcEscoto/MarcEscoto-Sim-exact-method-results) (commit `b969174`). The 7 also present in `../VRP/data` are identical |
| [`results/`](results/) | `milp.csv` (every MILP solved, with its routes), `trace.csv` (search), `elites.csv`, `summary.csv`, `figures/` |
| [`docs/`](docs/) | course slides and the 3-page article |

## Usage

Requires [uv](https://docs.astral.sh/uv/); Python 3.14.

```bash
uv sync
uv run python src/checks.py      # less than a minute
uv run python src/simexact.py    # about 1 s: reads the MILPs already solved
uv run --with nbconvert jupyter nbconvert --to notebook --execute --inplace src/simexact.ipynb
```

To solve the MILPs again, delete `results/milp.csv` first: about 55 min on an AMD Ryzen 5 5500U (6 cores, 12 threads). MILPs stopped by the time limit may then give other routes.
