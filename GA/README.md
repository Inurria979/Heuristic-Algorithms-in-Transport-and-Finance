# Genetic algorithm for One-Max: selection and parameter tuning (DEAP)

Lab activity on genetic algorithms (GA) with the **One-Max** problem: find the string of
`L = 100` bits with the most ones. The optimum is known (all ones), so the measure is the
number of **fitness evaluations until it is reached**. The class example, built with
[DEAP](https://github.com/DEAP/deap), is tuned, and tournament and roulette selection are
compared with a selection of our own based on **biased randomisation (BR)**.

## Files

| Path | Contents |
|---|---|
| [`src/OneMax_exp1_selection_BR_tournament_roulette.ipynb`](src/OneMax_exp1_selection_BR_tournament_roulette.ipynb) | Experiment 1: roulette, tournament and BR selection, everything else fixed |
| [`src/OneMax_exp2_3_full_tuning_and_validation.ipynb`](src/OneMax_exp2_3_full_tuning_and_validation.ipynb) | Experiments 2 and 3: tuning of the other parameters and validation with new seeds |
| `data/` | Empty: One-Max needs no instance files |
| [`docs/`](docs/) | Class presentation (`.pptx` + PDF), script in Spanish and speaker notes in English for experiment 1 |
| [`results/figures/`](results/figures/) | The six figures written by the notebooks (the tables are in the notebook outputs) |
| `ignore/` (git-ignored) | Scratch files |

## Usage

Requires [uv](https://docs.astral.sh/uv/) only. This project pins **Python 3.13**, the
version the saved results were produced with.

```bash
uv sync    # deap, numpy, scipy, pandas, matplotlib (+ ipykernel)
```

Open the notebooks with this folder's `.venv` as the kernel. The runs of experiment 1 take
about 35 s and the tuning of experiment 2 about 2 min. Headless:

```bash
uv run --with nbconvert jupyter nbconvert --to notebook --execute --inplace src/OneMax_exp1_selection_BR_tournament_roulette.ipynb
uv run --with nbconvert jupyter nbconvert --to notebook --execute --inplace src/OneMax_exp2_3_full_tuning_and_validation.ipynb
```

## Method in short

* **BR selection.** Sort the population from best to worst and pick position `i` with
  probability `P(i) ∝ β (1 − β)^i`; β sets the selection pressure continuously.
* **Experiment 1.** Population 100, two-point crossover (0.9), mutation (0.9, `1/L` per bit),
  100 generations. Ten selection settings, 30 seeds each.
* **Experiment 2.** One parameter at a time, for the best tournament and the best BR:
  population, crossover operator, `cxpb`, `indpb`, `mutpb`, elitism and, again, `k` and β.
  30 seeds, at most 20 000 evaluations per run.
* **Experiment 3.** Both tuned versions against the course reference setup, with 50 seeds
  never used for tuning. Differences are checked with the Mann–Whitney test.

## Results (saved notebook run)

Experiment 1, median evaluations until the optimum:

| Selection | Success | Median evaluations |
|---|---|---|
| Roulette | 0 % | – |
| Tournament k = 3 (course reference) | 100 % | 3560 |
| Tournament k = 10 (best tournament) | 100 % | 2478 |
| BR β = 0.20 (best BR) | 100 % | 2283.5 |

BR needs 36 % fewer evaluations than the reference (p < 0.001); its 8 % advantage over the
best tournament is not significant (p = 0.12).

Experiment 3, 50 new seeds, 100 % success in the three versions:

| Version | Median evaluations | Saving |
|---|---|---|
| Course reference setup | 3712 | – |
| Tuned tournament (pop. 10, uniform crossover, 3 elites, k = 10) | 835 | 77.5 % |
| Tuned BR (pop. 20, uniform crossover, 10 elites, β = 0.40) | 875 | 76.4 % |

Once tuned, the two selections perform the same (p = 0.054). One-Max has no local optima, so
these very exploitative settings should not be carried over to problems that do.
