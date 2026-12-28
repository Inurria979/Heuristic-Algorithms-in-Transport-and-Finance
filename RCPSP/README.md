# Does the self-learning of BR-DEH learn? A reproduction for the RCPSP

Lab activity on discrete-event heuristics. The Resource-Constrained Project Scheduling Problem
(RCPSP) asks for the start time of every task of a project so that it finishes as early as
possible, with precedences and shared resources. Following Martin, Herrero, Juan and Panadero
(2024), we implement the adaptive biased-randomised discrete-event heuristic **BR-DEH** in Python
with Numba, reproduce its experiments on PSPLIB and add an **ablation study**: one component is
changed at a time to see what each one contributes, above all the self-learning of β.

## Files

| Path | Contents |
|---|---|
| [`src/analysis.ipynb`](src/analysis.ipynb) | **Main deliverable**: tables, figures and tests, from the saved results |
| [`src/brdeh.py`](src/brdeh.py) | The algorithm (DEH, FBI, path relinking, learning rules) and a checker of the schedules |
| [`src/instances.py`](src/instances.py) | PSPLIB reader and critical path |
| [`src/experiments.py`](src/experiments.py) | All the experiments |
| [`data/`](data/) | PSPLIB instances `j30`, `j60`, `j90`, `j120` and `best_known.csv` of each set, from [ptal/kobe-scheduling](https://github.com/ptal/kobe-scheduling) |
| [`docs/`](docs/) | 3-page article (`.tex`, its figure and PDF) |
| [`results/`](results/) | CSVs written by `experiments.py`; `table_*.csv` and `figures/` written by the notebook |

## Usage

Requires [uv](https://docs.astral.sh/uv/) only. This project pins **Python 3.13**.

```bash
uv sync
uv run --with nbconvert jupyter nbconvert --to notebook --execute --inplace src/analysis.ipynb
```

The notebook reads the saved results. Repeating the experiments **overwrites `results/`** and takes
about 4 h on 2 cores: `cd src && uv run python experiments.py`. One instance:

```bash
cd src && uv run python -c "import instances as I, brdeh as B; print(B.run(I.load('j12014_3'), (1000,))[0][0]['ms'])"
```

## Our reading of the points that the paper leaves open

* **Policy choice.** "With a 20 % probability" is ambiguous: we reuse the best policy with
  probability 0.8 and draw one at random otherwise.
* **Extended FBI.** One backward pass per final task, the best is kept, and from it one forward
  pass per initial task. In PSPLIB this makes 7 schedules per iteration, DEH included.
* **Resource units.** A task takes the units that became free last before its start.
* **HWRU.** Weight ω = 0.7 and (1 − ω) in the second term (the paper prints 1 + ω and no value).
* A run stops when it reaches the critical path, since it cannot improve.

## Distance to the published values

With 1000 iterations our average gaps are 0.18 / 11.89 / 35.30 % (j30 / j60 / j120) against 0.13 / 11.63 /
34.58 % in the paper. Repeating FBI until it stops improving closes about half of the distance;
the other open points hardly matter (`results/table_readings.csv`). The rest is unexplained. The
conclusions on the learning hold with the repeated FBI too.

## Our proposal

**β narrowing (ours)**: triangular on [m − w, m + w] ∩ [0, 1], starting at m = w = 0.5. Whenever an iteration at
least equals the best makespan, m moves 20 % towards the β used and w shrinks by 5 % (minimum 0.1).
These values were fixed beforehand and not tuned.
