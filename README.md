# Heuristic Algorithms in Transport and Finance

Lab projects for the master's course *Heuristic Algorithms in Transport and Finance*.
There is **one folder per project**, and each folder is a self-contained
[uv](https://docs.astral.sh/uv/) project: its own `pyproject.toml`, `uv.lock`,
pinned Python version and its own `.venv`. The exceptions are `TOP/`, a Rust (Cargo)
project, and `DTOP/`, which has the same layout but no code.

## Projects

| Folder | Problem | State | Main deliverable |
|---|---|---|---|
| [`POP/`](POP/) | **Portfolio Optimization Problem.** Basic Markowitz mean–variance model solved as a quadratic program with [OSQP](https://osqp.org); unconstrained efficient frontier of the OR-Library instances `port1`–`port5` compared point by point with the reference frontiers `portef1`–`portef5`. | Finished | [`src/markowitz_osqp.ipynb`](POP/src/markowitz_osqp.ipynb) + 3-page tutorial article in `docs/` (`.tex` and PDF) |
| [`TSP/`](TSP/) | **Travelling Salesman Problem.** Two constructive heuristics without local search — nearest neighbour and greedy edge (*multi-fragment*) — run over the 111 TSPLIB instances and measured against the 32 known optimal tours. | Code finished | [`src/tsp_greedy_en.ipynb`](TSP/src/tsp_greedy_en.ipynb) |
| [`VRP/`](VRP/) | **Capacitated Vehicle Routing Problem** with the Clarke & Wright savings heuristic on 33 classic benchmark instances (Augerat A/B/P, Christofides E/M, Fisher F), compared with Table 1 of Juan et al. (2011). | Finished | [`src/vrp.ipynb`](VRP/src/vrp.ipynb) + 3-page article in `docs/` (`.tex` and PDF) + class presentation |
| [`DTOP/`](DTOP/) | **Dynamic Team Orienteering Problem** approached with Transformers + reinforcement learning. No code: the activity was a presentation in class. | Finished | Class presentation, reference papers |
| [`TOP/`](TOP/) | **Team Orienteering Problem.** PJS savings heuristic of Panadero et al. (2021) with a grid of 21 α values, GRASP with geometric and softmax biased randomisation and a local search on the elite solutions, written in Rust with rayon and run on the 387 Chao instances. | Finished | [`src/rust/`](TOP/src/rust/) + 3-page article in `docs/` (`.tex` and PDF) + class presentation |
| [`GRASP/`](GRASP/) | **GRASP for the TSP.** Clarke & Wright savings construction with a classical RCL versus four biased-randomisation rules (geometric, triangular, Zipf, softmax), plus 2-opt, on 7 TSPLIB test instances. | Finished | [`src/GRASP_TSP_savings_biased_EN.ipynb`](GRASP/src/GRASP_TSP_savings_biased_EN.ipynb) + 3-page article in `docs/` (`.tex` and PDF) + class presentation |
| [`PFSP/`](PFSP/) | **Permutation Flow-Shop Problem.** NEH, RandNEH and ILS-ESP of Juan et al. (2014) with an adaptive β of our own, on five Taillard instances (20 to 500 jobs). | Finished (instance files still to be added to `data/`) | [`src/PFSP_RandNEH_ILS_ESP_en.ipynb`](PFSP/src/PFSP_RandNEH_ILS_ESP_en.ipynb) + 3-page article in `docs/` (`.tex` and PDF) + class presentation |
| [`GA/`](GA/) | **One-Max with a genetic algorithm** (DEAP). Roulette, tournament and biased-randomised parent selection, sequential tuning of the other parameters and validation with new seeds, on 100-bit strings. | Finished | [`src/`](GA/src/) (two notebooks) + class presentation |
| [`simTOP/`](simTOP/) | **Team Orienteering Problem with stochastic travel times.** Simheuristic of Juan et al. (2019): PJS savings with geometric biased randomisation and local search, then fast and intensive Monte Carlo simulation with lognormal times, on the 141 feasible instances of Chao sets p1–p3 and three variance levels; Numba. | Finished | [`src/simtop.py`](simTOP/src/simtop.py) + [`src/analysis.ipynb`](simTOP/src/analysis.ipynb) + 3-page article in `docs/` (`.tex` and PDF) + class presentation |
| [`simLearnCDP/`](simLearnCDP/) | **Capacitated Dispersion Problem with stochastic and non-static capacities.** Sim-learnheuristic of Ghorbani et al. (2024): biased-randomised construction, local search, Monte Carlo simulation and a shared logistic-regression white box, on 40 `b02` instances (`GKD-b`, `GKD-c`, `MDG-b`); free-threaded Python 3.14t and Numba (12 threads). | Finished | [`src/`](simLearnCDP/src/) (5 modules + [`simlearncdp.ipynb`](simLearnCDP/src/simlearncdp.ipynb)) + [`results/`](simLearnCDP/results/) |
| [`BRTAOP/`](BRTAOP/) | **Team Orienteering Problem with a biased-randomised Transformer.** Transformer trained with REINFORCE and decoded greedily, by sampling its probabilities or by geometric biased randomisation over its ranking (Juan et al., 2026), tested on three Chao instances; PyTorch, trained on a Google Colab GPU. | Finished | [`src/`](BRTAOP/src/) (modules + [`brtaop.ipynb`](BRTAOP/src/brtaop.ipynb)) + [`results/`](BRTAOP/results/) + 3-page article in `docs/` (`.tex` and PDF) |
| [`2E-VRP/`](2E-VRP/) | **Two-Echelon Vehicle Routing Problem with Pickup and Delivery.** LH savings heuristic and its biased-randomised parallel version BRLH of Martins, Hirsch and Juan (2021), written twice (Python + Numba and Julia) and compared, on 80 instances (one real, 79 synthetic). | Finished | [`src/`](2E-VRP/src/) (Python and Julia programs + [`analysis.ipynb`](2E-VRP/src/analysis.ipynb)) + [`results/`](2E-VRP/results/) + 3-page article in `docs/` (`.tex` and PDF) |
| [`RCPSP/`](RCPSP/) | **Resource-Constrained Project Scheduling Problem.** Adaptive biased-randomised discrete-event heuristic BR-DEH of Martin et al. (2024), with an ablation study of its components (above all the self-learning of β), on the PSPLIB sets `j30`, `j60`, `j90` and `j120`; Python + Numba. | Finished | [`src/`](RCPSP/src/) (modules + [`analysis.ipynb`](RCPSP/src/analysis.ipynb)) + [`results/`](RCPSP/results/) + 3-page article in `docs/` (`.tex` and PDF) |
| [`simExact/`](simExact/) | **Vehicle Routing Problem with stochastic demands.** Sim-exact method of Juan et al. (2026): an exact MILP (HiGHS with capacity cuts) proposes routes, and a fast and then an intensive Monte Carlo simulation calibrate the safety stock and assess the risk, on 8 of the 16 instances of the paper (19 to 40 nodes) and three variance levels. | Finished | [`src/`](simExact/src/) (modules + [`simexact.ipynb`](simExact/src/simexact.ipynb)) + [`results/`](simExact/results/) + 3-page article in `docs/` (`.tex` and PDF) |
| [`verifTOP/`](verifTOP/) | **Own side experiment, not part of the course.** Formal verification of the Team Orienteering Problem: feasibility checker, route-length and removal lemmas proved or checked with Lean 4, Rust + Verus and Python (mypy `--strict`, Hypothesis, CrossHair, z3), on the Chao instances and a tiny didactic one. | Finished (code, judge round 5, guide and article) | [`README.md`](verifTOP/README.md) + guide in Spanish [`docs/guia_verificacion_formal.md`](verifTOP/docs/guia_verificacion_formal.md) |

Each folder has its own `README.md` with the model, the method and the results.

## Layout

Every project follows the same structure:

| Folder | Contents | In git |
|---|---|---|
| `src/` | code: notebooks and `.py` modules (C++ in `VRP/src/cpp/`, the Cargo project in `TOP/src/rust/`, Julia `.jl` files in `2E-VRP/src/`, Verus/Lean sources and tool scripts in `verifTOP/src/`) | yes |
| `data/` | problem instances (benchmarks, reference solutions) | yes |
| `docs/` | PDFs from the lecturer (slides, handouts, reference papers) and our own documents (articles, outlines, notes) | yes, PDFs included |
| `results/` | generated outputs: CSVs and figures | yes |
| `ignore/` | anything that must not be uploaded: original downloads, zips, archived scripts | no |

A folder with nothing to hold yet keeps a `.gitkeep`, so that git creates it: `src/`, `data/` and
`results/` in `DTOP/` (the activity was only a presentation in class), `data/` in `GA/` (One-Max
needs no instances) and `data/` in `PFSP/` (instances still to be added).

```
Heuristic-Algorithms-in-Transport-and-Finance/
├── .gitignore          one ignore file for the whole repository
├── .gitattributes      LF normalisation inside the repo, binaries marked as such
├── CLAUDE.md           instructions for the coding agent
├── scratchpad.md       handoff notes between work sessions (Spanish): state, reviews, pending items
├── .claude/            agents, slash commands (/paper-loop, /orquestar) and the segunda-opinion MCP server
├── .mcp.json           registers the segunda-opinion MCP server (second opinions from Gemini, DeepSeek...)
├── README.md           this file
│
├── POP/
│   ├── .python-version     3.14
│   ├── pyproject.toml      dependencies (numpy, scipy, osqp, matplotlib, pandas)
│   ├── uv.lock             exact resolution — committed
│   ├── .venv/              git-ignored, rebuilt with `uv sync`
│   ├── CLAUDE.md           project-specific notes for the coding agent
│   ├── src/                markowitz_osqp.ipynb
│   ├── data/               port1..5.txt, portef1..5.txt
│   ├── docs/               slides, reference papers, the article (.tex + PDF), outlines
│   ├── results/            frontier CSVs, summary, figures
│   └── ignore/             original data download, archived scripts
│
├── TSP/
│   ├── .python-version, pyproject.toml, uv.lock, .venv/
│   ├── src/                tsp_greedy_en.ipynb
│   ├── data/               111 TSPLIB instances + 32 .opt.tour files
│   ├── docs/               course slides
│   ├── results/            resultados.csv, figures/
│   └── ignore/
│
├── VRP/
│   ├── .python-version, pyproject.toml, uv.lock, .venv/
│   ├── src/                vrp.py, vrp.ipynb, cpp/cws.cpp (C++ port of the parallel CWS)
│   ├── data/               33 instances, one file per instance
│   ├── docs/               slides, Juan et al. (2011) paper, the article (.tex + PDF), presentation
│   ├── results/            sequential_cws.csv, cws_comparison.csv, cws_cpp.csv, figures/
│   └── ignore/
│
├── DTOP/
│   ├── .python-version, pyproject.toml, uv.lock, .venv/
│   ├── docs/               reference paper and the class presentation
│   └── src/, data/, results/, ignore/   empty (no code)
│
├── TOP/                    Rust only: no Python environment
│   ├── src/rust/           Cargo project (binaries pjs and verify_routes); builds to ignore/target/
│   ├── data/               387 Chao instances, BKS, Panadero et al. (2021) tables 3–4
│   ├── docs/               reference papers, the article (.tex + PDF), presentation, reports written by pjs
│   ├── results/            grid, GRASP and local-search CSVs, route figures
│   └── ignore/
│
├── GRASP/
│   ├── .python-version (3.13), pyproject.toml, uv.lock, .venv/
│   ├── src/                GRASP_TSP_savings_biased_EN.ipynb (+ Spanish version)
│   ├── data/               the 10 TSPLIB instances used, copied from TSP/data/
│   ├── docs/               the article (.tex + PDF), presentation and script
│   ├── results/            gap, time and verdict CSVs, figures
│   └── ignore/
│
├── PFSP/
│   ├── .python-version (3.13), pyproject.toml, uv.lock, .venv/
│   ├── src/                PFSP_RandNEH_ILS_ESP_en.ipynb (+ Spanish version)
│   ├── data/               Taillard instances (not added yet)
│   ├── docs/               the article (.tex + PDF), presentation
│   ├── results/            experiment A and B CSVs (+ two earlier versions)
│   └── ignore/
│
├── GA/
│   ├── .python-version (3.13), pyproject.toml, uv.lock, .venv/
│   ├── src/                OneMax_exp1_….ipynb, OneMax_exp2_3_….ipynb
│   ├── data/               empty (One-Max needs no instances)
│   ├── docs/               presentation, script and speaker notes
│   ├── results/            figures/
│   └── ignore/
│
├── simTOP/
│   ├── .python-version, pyproject.toml, uv.lock, .venv/
│   ├── src/                simtop.py, checks.py, run_experiment.py, analysis.ipynb
│   ├── data/               the 387 Chao instances and bks_chao.csv
│   ├── docs/               Juan et al. (2019) paper, specification, article (`.tex` + PDF), presentation
│   ├── results/            runs.csv, best.csv, summary CSVs, figures/
│   └── ignore/
│
├── simLearnCDP/
│   ├── .python-version (3.14t), pyproject.toml, uv.lock, .venv/
│   ├── src/                model.py, heuristic.py, search.py, experiments.py, checks.py, simlearncdp.ipynb
│   ├── data/               40 b02 instances (GKD-b, GKD-c, MDG-b)
│   ├── docs/               Ghorbani et al. (2024) paper, specification, paper_reference.csv, scratchpad
│   ├── results/            e1_simlearn*.csv, e2_performance*.csv, figures/
│   └── ignore/             authors' repo copy, Numba cache, review reports
│
├── BRTAOP/
│   ├── .python-version, pyproject.toml, uv.lock, .venv/
│   ├── src/                instances.py, env.py, model.py, decoding.py, train.py, evaluate.py, checks.py, brtaop.ipynb
│   ├── data/               three Chao instances, bks_chao.csv, top_reference.csv
│   ├── docs/               Juan et al. (2026) paper, specification, article (`.tex` + PDF)
│   ├── results/            model.pt, training_log.csv, test_runs.csv, test_summary.csv, figures/
│   └── ignore/
│
├── 2E-VRP/
│   ├── .python-version (3.13), pyproject.toml, uv.lock, .venv/
│   ├── src/                brlh, experiments, batch_cost (.py and .jl), baselines.py, instances.py, threads.jl, gc_pauses.jl, analysis.ipynb
│   ├── data/               80 instances: a1 (real), sa* and sb* (synthetic)
│   ├── docs/               the article (.tex, its figure and PDF)
│   └── results/            quality, runs, speed, budget and timing CSVs, table_costs.csv, figures/
│
├── RCPSP/
│   ├── .python-version (3.13), pyproject.toml, uv.lock, .venv/
│   ├── src/                brdeh.py, instances.py, experiments.py, analysis.ipynb
│   ├── data/               PSPLIB j30, j60, j90 (480 instances each) and j120 (600), best_known.csv per set
│   ├── docs/               the article (.tex, its figure and PDF)
│   └── results/            experiment, ablation and table_*.csv, figures/
│
├── simExact/
│   ├── .python-version, pyproject.toml, uv.lock, .venv/
│   ├── src/                model.py, solver.py, simexact.py, checks.py, simexact.ipynb
│   ├── data/               the 16 CVRP instances of the paper and the results published by its authors
│   ├── docs/               course slides, notes on the paper, article (`.tex` + PDF)
│   ├── results/            milp.csv, trace.csv, elites.csv, summary.csv, figures/
│   └── ignore/
│
└── verifTOP/               own side experiment, not part of the course
    ├── .python-version, pyproject.toml, uv.lock, .venv/
    ├── CLAUDE.md           project-specific rules for the coding agent
    ├── src/                python/, rust/ (Verus), lean/ (Lake project), judge/, runners, tool install scripts
    ├── data/               two Chao instances, bks_chao.csv, tiny.txt (didactic)
    ├── docs/               guide in Spanish (guia_verificacion_formal.md), scratchpad
    ├── results/            literal output of every tool: python/, verus/, lean/, spec/, solvers/
    └── ignore/             also holds the isolated toolchains in ignore/tools/
```

Notebooks run with `src/` as their working directory, so they read `../data/` and write
to `../results/`.

## Environments

All Python projects pin **Python 3.14** and are managed with **uv**, except `GRASP/`,
`PFSP/`, `GA/`, `2E-VRP/` and `RCPSP/`, which pin 3.13, the version their saved results were
produced with, and `simLearnCDP/`, which pins free-threaded **3.14t** for GIL-free multi-threading
with Numba. `2E-VRP/` also needs Julia 1.12 for its Julia side (no packages). `TOP/` needs
only [rustup](https://rustup.rs/) (see its README). They are deliberately
*independent*: there is no `pyproject.toml` at the repository root and **no uv workspace**,
so every folder resolves and locks its own dependencies and their `.venv` can never
interfere with one another.

The only prerequisite is [uv](https://docs.astral.sh/uv/getting-started/installation/) —
it downloads the interpreter itself, so there is no need for a system Python, conda or
`pip install`.

```bash
cd TSP        # always work from inside the project folder
uv sync       # creates ./.venv exactly as uv.lock says
```

Everyday commands, all of them run from inside a project folder:

| Command | Effect |
|---|---|
| `uv sync` | create or update `.venv` to match `uv.lock` |
| `uv run python main.py` | run inside that project's env, no activation needed |
| `uv run pytest` | same, for the test suite |
| `uv add scipy` | add a dependency (updates `pyproject.toml` and `uv.lock`) |
| `uv add --dev pytest` | add a development-only dependency |
| `uv lock --upgrade` | re-resolve to the newest compatible versions |
| `uv tree` | show the resolved dependency tree |

**Notebooks.** Open the project folder in VS Code or Jupyter and select the `.venv` of
*that* folder as the kernel; `ipykernel` is in the `dev` group of every project, which
`uv sync` installs by default. To run a notebook without a UI:

```bash
cd TSP
uv run --with nbconvert jupyter nbconvert --to notebook --execute --inplace src/tsp_greedy_en.ipynb
```

**Windows.** If uv fails while hard-linking packages into the venv (OneDrive-backed
folders, antivirus), set `UV_LINK_MODE=copy` for the command or the session.

### Adding a new project

```bash
mkdir DPP && cd DPP
mkdir src data docs results ignore
uv init --bare --python 3.14      # writes pyproject.toml, nothing else
echo 3.14 > .python-version       # --bare does not pin the interpreter, so pin it by hand
uv add numpy matplotlib           # creates .venv and uv.lock on the first add
uv add --dev ipykernel            # so the notebook kernel shows up
```

Then add a row to the table above and a short `README.md` in the new folder. The root
`.gitignore` already covers its `.venv/` and caches, so nothing else needs changing.

## What goes into git

**Committed:** everything in `src/`, `data/`, `docs/` (PDFs included) and `results/`,
plus `pyproject.toml`, `uv.lock`, `.python-version`, `README.md` and `CLAUDE.md`.

**Ignored** (see [`.gitignore`](.gitignore)): every `ignore/` folder, `.venv/`,
`__pycache__/`, tool caches and LaTeX auxiliary files.

Locks are committed on purpose: `uv sync` then rebuilds a byte-identical environment on
any machine, which is what makes the reported timings comparable.
