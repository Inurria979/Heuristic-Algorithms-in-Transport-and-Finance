# BRTAOP: biased-randomised Transformer for the Team Orienteering Problem

Implementation of the Team Orienteering case of Juan, Guerrero, Escoto, Panadero, Garcia-Sanchez and
Resende (2026), *On the Use of Biased-Randomized Transformers as Data-Driven Heuristics for Agile
Optimization*, Information 17, 504
([`docs/information-17-00504-v2.pdf`](docs/information-17-00504-v2.pdf)): a Transformer trained with
reinforcement learning, decoded greedily, by sampling its probabilities (`BR-Native`) or by
geometric biased randomisation over its ranking (`BR-Geo`). Only the deterministic TOP is covered
(not the dynamic or stochastic cases, nor the knapsack problem of the paper).

**Our result is the opposite of the paper's:** `BR-Native` is clearly better than `BR-Geo`
(mean gap 2.82 % against 5.67 % with β = 0.5 and 7.06 % with β = 0.3, the latter no better than
greedy). See [Results](#results).

## Problem and instances

* **TOP.** `m` vehicles leave a start depot and end at an end depot; each node pays its prize the
  first time it is visited; every route has a maximum length `Dmax`. Maximise the collected prize.
* **Training maps** are generated on the fly: 18–36 nodes, 2–4 vehicles, coordinates and prizes
  `U(0, 1)`, `Dmax = ‖o − d‖ + 0.5 + 1.5·U(0, 1)`.
* **Test instances.** Three instances of Chao et al. (1996), all with 3 vehicles, never seen in
  training, in [`data/`](data/): `p2.3.k` (19 prize nodes), `p3.3.j` (31) and `p5.3.n` (64, above
  the training sizes). [`data/bks_chao.csv`](data/bks_chao.csv) holds their best known solutions
  (BKS) and [`data/top_reference.csv`](data/top_reference.csv) the results of [`../TOP/`](../TOP/).
  For the network, each coordinate is shifted to start at zero, both axes and `Dmax` are divided by
  the same factor and prizes by the largest one; solutions are verified and reported on the
  original data.

## Method

1. **Network.** The start depot, the nodes, the end depot and the `m` vehicles are projected to
   vectors of size 128 and encoded once per map by 3 self-attention layers (8 heads, feed-forward
   512, batch norm). At every step a decoder builds a query from the mean encoding, the current
   node, the end depot, the current vehicle, the distance left and the fraction of vehicles left,
   attends to the feasible actions and returns their probabilities.
2. **Environment.** A node is feasible if it is unvisited and the vehicle can reach it and still get
   to the end depot. Going to the end depot closes the route and starts the next one.
3. **Training.** REINFORCE with a greedy rollout baseline: a frozen reference network, replaced
   when the current one is significantly better (one-sided paired t-test, 5 %); in the first epoch the
   baseline is an exponential moving average (0.8) of the batch prizes. Adam, learning rate `1e-4`,
   gradient norm clipped to 1; 2 700 steps of 256 maps per epoch; stop after 10 epochs without a
   better greedy prize on 9 975 validation maps.
4. **Inference.** `greedy` builds one solution. `native`, `geo 0.3` and `geo 0.5` build `R = 512`
   trajectories in parallel, one of them greedy, and keep the best. `geo` sorts the feasible actions
   by probability and draws the position `i` with `P(i) ∝ β(1 − β)^(i−1)`.

The convention for β follows the text of the paper (β close to 1 is close to greedy); its Eq. 7
writes `(1 − β)β^(i−1)`, which does the opposite.

## Deviations from the paper

The paper takes the network and its training from Guerrero et al. (2025) and leaves several sizes
unspecified; those are taken from Kool et al. (2019).

| The paper | Here |
|---|---|
| β ∈ {0.2, 0.5, 0.7}, reports 0.5 | β = 0.3 (as in `../TOP/` and `../simTOP/`) and 0.5 |
| Guerrero's decoder, with attention recomputed at every step and memory of the previous one | Kool's simpler decoder; the context adds the vehicles left |
| 110 000 validation maps | 9 975 |
| Two-phase learning rate (values not given) | Constant, `1e-4` |
| 16 synthetic test instances with the optimum from Gurobi | 3 Chao instances with the BKS |
| Depots always drawn at random in training | Half of the maps with start = end, as the test instances have both depots close |
| Six decoding strategies | Three |

## Files

| Path | Contents |
|---|---|
| [`src/instances.py`](src/instances.py) | Random training maps, reading and scaling of the Chao instances, verification of solutions |
| [`src/env.py`](src/env.py) | Batched environment: state, feasibility mask and step |
| [`src/model.py`](src/model.py) | Transformer encoder and attention decoder |
| [`src/decoding.py`](src/decoding.py) | Decoding strategies, rollout and `solve()` |
| [`src/train.py`](src/train.py) | Resumable training and speed test |
| [`src/evaluate.py`](src/evaluate.py) | Test experiment: writes `test_runs.csv`, `test_summary.csv` and the figures |
| [`src/checks.py`](src/checks.py) | Sanity checks (see below) |
| [`src/brtaop.ipynb`](src/brtaop.ipynb) | Explained notebook: the method step by step on `p3.3.j`, training, experiment and comparisons |
| [`data/`](data/) | Three Chao instances and the reference tables |
| [`docs/`](docs/) | Paper, specification in Spanish ([`explicacion_paper.md`](docs/explicacion_paper.md)) and our 3-page article ([PDF](docs/Javier%20S%20Jesus%20I%20Biased-Randomised%20Transformer%20for%20the%20Team%20Orienteering%20Problem.pdf), [`.tex`](docs/Biased-Randomised%20Transformer%20for%20the%20Team%20Orienteering%20Problem.tex)) |
| [`results/`](results/) | `model.pt` (trained weights), `training_log.csv`, `test_runs.csv`, `test_summary.csv`, `figures/` |

## Usage

Requires [uv](https://docs.astral.sh/uv/) (Python 3.14; PyTorch, numpy, scipy, matplotlib, plus pandas
and ipykernel in the `dev` group for the notebook). Checks, evaluation and notebook run on a CPU with
the trained weights of `results/model.pt`:

```bash
uv sync
uv run python src/checks.py      # 1-2 minutes on a laptop
uv run python src/evaluate.py    # rewrites the test CSVs and figures in results/
uv run --with nbconvert jupyter nbconvert --to notebook --execute --inplace src/brtaop.ipynb   # ~45 s, writes nothing in results/
```

The published test results were computed on a laptop CPU with 4 threads
(`OMP_NUM_THREADS=4`); a GPU draws different random numbers, and times depend on the machine.
`checks.py` verifies, among others: rejection of invalid solutions, no method above the optimum of
tiny instances solved by enumeration, the position frequencies of `geo`, the case with start = end,
a short training run that beats the untrained network and exact resumption from a checkpoint.

**Training** needs a GPU. `train.py` writes `model.pt`, `training_log.csv` and the checkpoint
`last.pt` into the folder given, and resumes from that checkpoint if it exists:

```bash
python src/train.py --speed                    # times the machine and extrapolates to one epoch
python src/train.py --out DIR --epochs 100     # then copy model.pt and training_log.csv to results/
```

The published run used a Google Colab **T4** with its preinstalled Python and PyTorch (Python 3.13.18,
PyTorch 2.14.1+cu130): **51 epochs** (of at most 100) of about 480 s each, **6.8 h**, and about
**9.3 compute units** including the speed test. The best validation prize came at epoch 41 (from 7.96
at epoch 1 to 8.68), and `model.pt` is the network being trained at that epoch.

## Results

Gap = `100 (BKS − prize) / BKS`. Mean prize over the runs (best in brackets; `greedy` once, the
others 10 times), from [`results/test_summary.csv`](results/test_summary.csv):

| Instance | BKS | greedy | native | geo 0.3 | geo 0.5 |
|---|---|---|---|---|---|
| `p2.3.k` | 200 | 200 | 200.0 (200) | 200.0 (200) | 200.0 (200) |
| `p3.3.j` | 380 | 370 | 372.0 (380) | 370.0 (370) | 371.0 (380) |
| `p5.3.n` | 755 | 615 | 707.0 (715) | 615.0 (615) | 644.5 (680) |
| **Mean gap (%)** | | **7.06** | **2.82** | **7.06** | **5.67** |
| Time per run (s), by instance | | 0.02 / 0.03 / 0.05 | 0.07 / 0.11 / 0.21 | 0.08 / 0.13 / 0.22 | 0.08 / 0.13 / 0.23 |

**Against the paper** (Table 2: greedy 4.51 %, `BR-Native` 3.23 %, `BR-Geo` 0.5 1.65 %, gaps to the
optimum over its own 16 instances): only the order can be compared, and it differs. Here sampling
the probabilities of the network helps and sampling by rank helps little or not at all. We have not
tuned anything to get closer. The paper's times (0.08 s on an RTX 4060) are not comparable with
ours.

**Why `geo` fails here.** A look made after seeing the results, on the trajectories sampled for
`p5.3.n` (5 110 per method): 2 196 of `native` beat the greedy prize, 33 of `geo 0.5` and none of
`geo 0.3`. `native` takes the most probable action in 84 % of its decisions, `geo` in 33 %
(β = 0.3) and 52 % (β = 0.5), and `geo` closes a route while nodes are still reachable in 5-6 % of
them, which greedy never does. Our hypothesis, not tested: rank-based sampling ignores how sure the
network is, and in long, tight routes the mistakes add up.

**Against [`../TOP/`](../TOP/)** (PJS savings heuristic): its deterministic version obtains 200, 380
and 645, and GRASP with local search 200, 380 and 745. The best runs of the network (`native`: 200,
380, 715) beat the deterministic heuristic on `p5.3.n` but not GRASP with local search.

## Limitations

* Three test instances and one training run: no general claim about the methods can be made.
* `p2.3.k` does not separate them (even an untrained network reaches 200), and `p3.3.j` barely
  does.
* `p5.3.n` has almost twice as many nodes as the largest training map.
* The reference is the BKS, not a proven optimum.
