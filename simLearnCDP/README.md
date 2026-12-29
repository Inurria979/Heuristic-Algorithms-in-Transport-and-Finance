# simLearnCDP: sim-learnheuristic for the stochastic and non-static Capacitated Dispersion Problem

Implementation of the **sim-learnheuristic** of Ghorbani, Gomez, Panadero and Juan (2024),
*A sim-learnheuristic algorithm for solving a capacitated dispersion problem under stochastic and
non-static conditions* (AIMS Mathematics 9(9), pp. 24247–24270;
[`docs/math-09-09-1180.pdf`](docs/math-09-09-1180.pdf)). Only the full `MSBR-Sim-ML` variant
(column `(d)` of Tables 3–4) is implemented.

## Problem and instances

* **CDP.** Select a subset `S` of facilities from `n` nodes so that the minimum pairwise distance
  `f(S) = min_{i < j in S} d_ij` is maximised while total delivered capacity meets a minimum demand
  `B`.
* **Uncertain capacities.** Using 0-based node indices (matching the authors' code):
  * **Even nodes (stochastic):** capacity follows a log-normal distribution with mean `c_i` and
    variance `factor · c_i` (`factor = 10` at level `high`, `5` at level `low`).
  * **Odd nodes (non-static):** each node delivers either `c_i` or `0` with hidden probability
    `p_i = 1 / (1 + exp(-(β_0 + β_1 c_i + β_2 sd_i + β_3 od_i)))` (the **black box**), where `sd_i`
    and `od_i` are binary seasonal demand and operational disruption indicators (`1` = favourable).
* **Objective.** The paper poses the capacity condition as a probabilistic constraint (eq. 3.5) with
  reliability `R(S) = P(Σ_{i in S} C_i ≥ B)`. Following the authors' code (consistent with Tables 3–4,
  though the formula is not written in the paper), we maximise `f(S) · R(S)`, estimating `R(S)` by
  Monte Carlo simulation.
* **Instances and provenance.** The 40 `b02` instances from Tables 3–4 of the paper, unmodified, in
  [`data/`](data/): `GKD-b` 11–20 (`n = 50`) and 41–50 (`n = 150`), `GKD-c` 01–10 (`n = 500`), and
  `MDG-b` 01–10 (`n = 500`). They were downloaded on 28-12-2026 from the authors' repository cited
  in the paper (`https://github.com/Elnazghorbani/Sim-learnheuristic_CDP`, commit
  `5ecd42aed473017503a95cf76cef63a07595cfd9`; see [`docs/scratchpad.md`](docs/scratchpad.md)). Demand
  `B` is approximately `0.2 · Σ c_i`. The `MDG-b` instances contain 2–8 pairs of nodes with distance
  0 (present in the original data). [`docs/paper_reference.csv`](docs/paper_reference.csv) stores
  the deterministic, `(d)` and reliability columns extracted from Tables 3–4 of the paper.

## Method

Kernel compilation (`warm_up`) and instance preparation (`prepare`) happen before the clock starts.
Once the clock starts, a greedy solution is built, improved and evaluated with 100 fast scenarios
(counting toward `generated` and the time limit), and then **12 GIL-free Python threads** run in
parallel until the wall-clock limit (60 s for `n < 500`, 180 s for `n = 500`), sharing the
white-box probabilities and the elite list under a lock held only for reads and updates:

1. **Construction (biased randomisation).** Score edges with eq. 4.2 (normalised distance and
   expected capacity `c_i · p̂_i`), pick the initial edge by a geometric law with parameter `β`, and
   iteratively add nodes, also picked by the geometric law, scored with eq. 4.3, until `S` passes
   the reliability test (**20 scenarios out of 20**, stopping at the first failure). Each
   construction cycles `β` over `(0.2, 0.3, 0.4, 0.5, 0.6, 0.7)` and samples `δ ~ U(0.6, 0.9)`.
2. **Local search.** Remove the oldest node of `S` and refill with the farthest remaining node
   (excluding the just-removed node for that iteration) until the 20/20 reliability test passes.
   Keep the best `f(S)` seen and stop after `MaxIt = 50` iterations without improvement.
3. **Promising filter and short simulation.** If the elite list of 10 is not yet full or `f(S)`
   exceeds the worst `f · R` value in the elite (since `R ≤ 1`, no solution that could enter is
   discarded), run **100** Monte Carlo scenarios, pool all odd-node draw/success counts (including
   those from the 20/20 test), update the elite list if `S` is not duplicated, and refit the
   **white box** (binomial logistic regression over `1, c/1000, sd, od` solved with Newton's method
   and ridge `1e-6`).
4. **Intensive simulation.** When time runs out, evaluate the 10 elite solutions with **1 000 fresh**
   scenarios and return the one with the highest `f(S) · R(S)`.

Heavy loops are `@njit(nogil=True, cache=True)` Numba kernels. Setting `NUMBA_DISABLE_JIT=1` runs
the exact same code as plain Python functions, which is used for E2 and the Numba-vs-Python check.

| Parameter | Value | Origin |
|---|---|---|
| Black-box `β`, `high` | `−1.5, 0.005, 2.0, 1.0` | paper (Table 2, p. 24261) |
| Black-box `β`, `low` | `−0.7, 0.010, 0.8, 1.0` | paper (Table 2, p. 24261) |
| Log-normal variance factor | `10` (`high`), `5` (`low`) | values: Table 2; meaning: authors' code |
| Time limit | `60 s` (`n < 500`), `180 s` (`n = 500`) | paper (p. 24262) |
| Short / long replicas | `100` / `1 000` | paper (p. 24261) |
| Geometric `β` | `0.2, 0.3, 0.4, 0.5, 0.6, 0.7` in turn (+ 1 greedy) | our choice (paper omits it; authors' code: `0.3`) |
| Elite size | `10` | our choice |
| Threads | `12` (GIL disabled via Python `3.14t`) | our choice (parallelise on available threads) |
| `δ` | `U(0.6, 0.9)` per construction | authors' code |
| `MaxIt` | `50` | authors' code |
| Reliability test while building | `20` scenarios, 0 failures | authors' code |
| Initial `p̂` (odd nodes) | `0.5` | authors' code |
| `sd`, `od` | `Bernoulli(0.5)` per node, fixed per instance (`WORLD_SEED = 2024`) | our choice |

**Seeds.** Per-instance `sd` and `od` use `default_rng([2024, crc32(name)])`. Search runs use
`SeedSequence(seed).spawn(threads + 2)` (`seed = 1` in E1 and E2), giving separate generators for
the greedy solution, the long simulation and each worker thread. Because threads share the white
box and stop on wall-clock time, multi-threaded timed runs are not bit-identical; a 1-thread
fixed-solution mode is provided for reproducibility checks.

## Files

| Path | Contents |
|---|---|
| [`src/model.py`](src/model.py) | Instance loading, black box, log-normal/Bernoulli simulation kernels (Numba), and logistic-regression white box |
| [`src/heuristic.py`](src/heuristic.py) | Biased-randomised construction, incremental `dmin`, reliability refill and local-search kernels |
| [`src/search.py`](src/search.py) | Multi-threaded sim-learnheuristic with shared white box and elite list, long simulation, `solve()` and `solve_without_numba()` |
| [`src/experiments.py`](src/experiments.py) | CLI runner for E1 and E2; writes CSVs to `results/` after each run |
| [`src/checks.py`](src/checks.py) | 6 checks (0–5) including independent recalculation of `e1_simlearn.csv` and `e2_performance.csv` |
| [`src/simlearncdp.ipynb`](src/simlearncdp.ipynb) | Explained notebook walking through the method step by step, then analysing E1 and E2 |
| [`data/`](data/) | 40 `b02` CDP instances (`GKD-b`, `GKD-c`, `MDG-b`) |
| [`docs/`](docs/) | Paper PDF, specification ([`explicacion_paper.md`](docs/explicacion_paper.md)), [`paper_reference.csv`](docs/paper_reference.csv), [`scratchpad.md`](docs/scratchpad.md) |
| [`results/`](results/) | `e1_simlearn.csv`, `e1_simlearn_verified.csv`, `e2_performance.csv`, `e2_performance_verified.csv`, `figures/` |
| `ignore/` (git-ignored) | Authors' repo copy, Numba cache, review reports and scratch files |

## Environment and usage

Requires [uv](https://docs.astral.sh/uv/) and free-threaded **Python 3.14t** (pinned in
[`.python-version`](.python-version)), with `numpy`, `numba`, `pandas` and `matplotlib`.
`solve()` raises an error if `sys._is_gil_enabled()` is `True`.

```bash
uv sync
uv run python src/checks.py                           # checks 0–5; rewrites results/*_verified.csv
uv run python src/experiments.py e1                   # 80 runs, ~160 min (80 min per level)
uv run python src/experiments.py e2                   # 12 runs, ~20 min
uv run python src/experiments.py e1 e2 --seconds 1 --out ignore/smoke
uv run --with nbconvert jupyter nbconvert --to notebook --execute --inplace src/simlearncdp.ipynb
```

`checks.py` verifies: (0) GIL is disabled, all 40 instances are symmetric with zero diagonal and
`B ≈ 0.2 Σc`, and reference means match Tables 3–4; (1) log-normal mean and variance over `10^6`
draws; (2) black-box probabilities from Fig. 5; (3) exact `f(S)` and independent 100 000-scenario
`R(S)` for every row of E1 and E2, plus the paper figures and gap for E1; (4) white-box accuracy
(`max |p̂ − p| ≤ 0.05`) after short 1-thread runs; and (5) identical results across repeated Numba
runs and plain Python with a fixed seed and number of solutions.

## Results

All figures below are computed directly from [`results/e1_simlearn.csv`](results/e1_simlearn.csv),
[`results/e1_simlearn_verified.csv`](results/e1_simlearn_verified.csv),
[`results/e2_performance.csv`](results/e2_performance.csv) and
[`results/e2_performance_verified.csv`](results/e2_performance_verified.csv).

**Run provenance.** E1 was generated on 28-12-2026 with the code prior to refactoring (so
`e1_simlearn.csv` keeps `wall_seconds` and `overrun`, which the current `experiments.py` omits); the
refactored code was verified to give exactly the same results with 1 thread, a fixed seed and a
fixed number of solutions, and to run at an equivalent speed. E2 is a second measurement taken with
the current code: the first was discarded because another workload was using the machine (at 12
threads the program received only 58%–90% CPU). Because throughput depends on machine load and the
two CSVs come from different code versions, solution counts from E1 and E2 should not be compared as
pure run-to-run variance.

### E1: comparison with column `(d)` of the paper

One run per instance and level (`seed = 1`, Numba, 12 threads; total search time 160.02 min, no run
exceeded its limit by more than 0.04 s). **Gap** = `100 · (ours − paper) / paper`, so positive
values are better than column `(d)`. Because there is only a **single run per instance**, no
statistical significance or run-to-run variability is reported.

| Level | Mean value: ours / paper `(d)` / det. | Gap: mean / median (Q1–Q3) | Gap without `MDG-b`: mean / median | Mean `R`: ours / paper | Below / equal / above paper |
|---|---|---|---|---|---|
| `high` (40) | 67.80 / 61.71 / 71.46 | +19.60% / +4.72% (+2.86% to +29.53%) | +5.14% / +3.44% | 0.9925 / 0.9683 | 4 / 0 / 36 |
| `low` (40) | 70.50 / 64.73 / 71.46 | +15.86% / +5.13% (+3.10% to +12.58%) | +4.17% / +4.42% | 0.9962 / 0.9918 | 1 / 1 / 38 |

The **overall mean gap is pulled up strongly by `MDG-b`** (mean +62.97% at `high` and +50.94% at
`low`); on the other 30 instances the mean gap is +5.14% (`high`) and +4.17% (`low`), close to the
medians.

* **Below paper `(d)`:** at `high`, 4 instances (`GKD-b_11` −4.95%, `GKD-b_12` −1.13%, `GKD-b_13`
  −2.16%, `GKD-b_42` −0.28%); at `low`, 1 instance (`GKD-b_20` −0.09%, and `GKD-b_14` ties at
  81.20).
* **Breakdown by family:**

| Level | Family (`n`) | Instances | Mean value: ours / paper `(d)` | Gap: mean / median (min to max) | Mean `R`: ours / paper | Below / eq / above | Mean generated |
|---|---|---|---|---|---|---|---|
| `high` | `GKD-b` (50, 150) | 20 | 109.53 / 105.69 | +5.35% / +3.01% (−4.95% to +28.73%) | 0.9892 / 0.9665 | 4 / 0 / 16 | 469 607 |
| `high` | `GKD-c` (500) | 10 | 8.95 / 8.55 | +4.73% / +4.05% (+2.20% to +10.29%) | 0.9979 / 0.9910 | 0 / 0 / 10 | 135 221 |
| `high` | `MDG-b` (500) | 10 | 43.21 / 26.91 | +62.97% / +58.50% (+31.91% to +111.28%) | 0.9937 / 0.9490 | 0 / 0 / 10 | 127 386 |
| `low` | `GKD-b` (50, 150) | 20 | 112.95 / 109.17 | +3.94% / +3.81% (−0.09% to +11.47%) | 0.9944 / 0.9930 | 1 / 1 / 18 | 494 788 |
| `low` | `GKD-c` (500) | 10 | 9.08 / 8.68 | +4.61% / +4.52% (+2.22% to +7.14%) | 0.9998 / 0.9930 | 0 / 0 / 10 | 135 455 |
| `low` | `MDG-b` (500) | 10 | 47.02 / 31.91 | +50.94% / +51.25% (+15.90% to +81.53%) | 0.9964 / 0.9880 | 0 / 0 / 10 | 120 131 |

Splitting `GKD-b` by size (`high` / `low`): for `n = 50` mean gap is +5.84% / +3.71% (median
+1.81% / +2.20%; mean generated 699k / 728k; `R` 0.9846 / 0.9891), and for `n = 150` mean gap is
+4.85% / +4.18% (median +4.14% / +4.61%; mean generated 240k / 261k; `R` 0.9939 / 0.9996).

* **Diagnostics.** Across all 80 E1 runs, the white box learns the black box accurately
  (`max |p̂ − p|` between `1.20e−5` and `1.80e−4` after `4.67e8` to `9.07e9` odd-node draws). CPU
  utilisation (`100 · cpu_seconds / (search_seconds · threads)`) is 75.2%–98.1% (mean 92.6%). All
  6 geometric `β` values produce winners (16, 13, 16, 13, 9 and 13 for `0.2` to `0.7`; greedy
  produces 0 winners and 1 of the 800 finalists). On 8 `low` instances (`GKD-b_44` and `MDG-b`
  02–07, 09) our value exceeds the paper's deterministic column; comparing `f` alone there are 9,
  because `MDG-b_01` has `f = 52.8 > 52.0` but value `f · R = 51.85`.
* **Independent verification** (`e1_simlearn_verified.csv`, 100 000 scenarios): all 80 `f(S)` values
  match exactly, `max |R_check − R| = 0.0124` (relative value difference `−1.21%` to `+1.29%`),
  leaving mean/median gaps virtually unchanged (`high`: +19.53% / +4.70%, 4 below; `low`: +15.82% /
  +5.00%, 2 below).

The comparison against the paper is **not strictly equivalent**: we run 12 threads on different
hardware (the paper reports an i3 at 2 GHz and does not mention parallelism), and the paper's `sd`
and `od` vectors are unknown. Accordingly, **the advantage is not attributed to any single
modification**.

### E2: performance (Numba and threads)

Three instances (`GKD-b_11`, `GKD-b_41`, `GKD-c_01`) at level `high`, `seed = 1`, total search time
20.07 min. Speedup is measured **against the same uncompiled code on 1 thread** (not against the
authors, whose solution count is not published). That baseline **iterates over NumPy arrays in
plain Python loops** and runs on free-threaded Python `3.14t` (which can be slower single-threaded
than standard Python), so the large Numba factor largely reflects loop-dispatch and runtime overhead
rather than a comparison against vectorised NumPy.

| Instance (limit) | Config | Generated | Sol./s | Speedup (sol./s) | Value (`f`, `R`) | Δ value vs Python 1t | CPU% |
|---|---|---|---|---|---|---|---|
| `GKD-b_11` (60 s) | Python, 1t | 813 | 13.5 | 1.0× | 136.16 (136.3, 0.999) | — | 99.6% |
| `GKD-b_11` (60 s) | Python, 12t | 4 754 | 79.0 | 5.8× | 136.30 (136.3, 1.000) | +0.10% | 93.6% |
| `GKD-b_11` (60 s) | Numba, 1t | 81 773 | 1 362.8 | 100.7× | 136.30 (136.3, 1.000) | +0.10% | 99.3% |
| `GKD-b_11` (60 s) | Numba, 12t | 557 026 | 9 283.3 | 685.7× | 135.75 (136.3, 0.996) | −0.30% | 82.8% |
| `GKD-b_41` (60 s) | Python, 1t | 207 | 3.4 | 1.0× | 154.85 (155.0, 0.999) | — | 99.6% |
| `GKD-b_41` (60 s) | Python, 12t | 1 299 | 21.4 | 6.2× | 156.04 (156.2, 0.999) | +0.77% | 94.6% |
| `GKD-b_41` (60 s) | Numba, 1t | 22 992 | 383.2 | 111.2× | 156.89 (157.2, 0.998) | +1.32% | 99.3% |
| `GKD-b_41` (60 s) | Numba, 12t | 179 950 | 2 998.7 | 870.6× | 158.01 (158.8, 0.995) | +2.04% | 81.3% |
| `GKD-c_01` (180 s) | Python, 1t | 133 | 0.73 | 1.0× | 8.791 (8.8, 0.999) | — | 99.5% |
| `GKD-c_01` (180 s) | Python, 12t | 848 | 4.65 | 6.3× | 8.782 (8.8, 0.998) | −0.10% | 93.0% |
| `GKD-c_01` (180 s) | Numba, 1t | 14 530 | 80.7 | 109.8× | 8.964 (9.0, 0.996) | +1.97% | 99.5% |
| `GKD-c_01` (180 s) | Numba, 12t | 130 175 | 723.1 | 984.1× | 8.991 (9.0, 0.999) | +2.27% | 95.5% |

* **Throughput scaling.** On 12 threads, plain Python reaches 5.8×–6.3× the 1-thread rate
  (confirming the GIL is off) and Numba reaches 6.8×–9.0× its 1-thread rate (686×–984× over the
  uncompiled 1-thread baseline).
* **CPU usage.** The three Numba 12-thread runs in E2 use **81%–96%** CPU (81.3%, 82.8% and 95.5%).
* **Final value.** Differences between Numba 12t and the Python 1t baseline are small: **−0.3% to
  +2.3%** (`−0.30%`, `+2.04%`, `+2.27%`). Independent verification (`e2_performance_verified.csv`,
  100 000 scenarios) confirms all 12 `f(S)` values with `max |R_check − R| = 0.0028` (relative value
  difference `−0.28%` to `+0.10%`).

## Limitations and deviations from the paper

Details are documented in §8, §10 and §11 of [`docs/explicacion_paper.md`](docs/explicacion_paper.md):

* **Parallelism.** Same wall-clock limit (`60/180 s`) with 12 threads, while the paper does not
  mention parallelism; more compute is spent per run.
* **Variants omitted.** Only `MSBR-Sim-ML` (column `(d)`) is run, not the deterministic, `Sim` or
  `ML` variants, so the individual contribution of learning is not measured.
* **Reliability test while building.** Construction requires 20/20 successful scenarios instead of
  deterministic expected-capacity feasibility, and refill repeats node additions until the same
  20/20 test passes (on p. 24256 the paper swaps one node for another and omits what to do if
  feasibility is lost). The 20/20 test matches the authors' code; their refill, however, tests
  before adding, so it may remove a node without adding any, while ours always adds at least one,
  as in the paper.
* **Unspecified details and ablations.** The paper omits the geometric `β`, `δ`, `MaxIt`, elite
  size, `sd`/`od` generation, promising threshold and white-box refit schedule. Cycling `β` in
  `0.2–0.7` and sharing the white box across threads have no separate ablation experiments.
* **Single run and non-reproducibility.** Timed multi-threaded runs vary across executions and
  depend on machine load. Only one run per instance is stored in E1, and E1 and E2 cannot be
  compared directly as pure run-to-run variation (see *Run provenance* above).
* **Paper/code discrepancies not reproduced.** Fig. 5 swaps the `sd`/`od` labels relative to
  eq. 3.10 and Table 2 (we follow eq. 3.10 and Table 2); Table 2 labels a variance factor as `σ`;
  Fig. 3's loop jumps back to node addition, skipping node removal (we follow the text on p. 24256);
  table headers rotate `(a)`/`(b)`/`(c)` relative to p. 24262 (Tables 3–4: `a` = Sim, `b` = ML,
  `c` = deterministic; p. 24262: `a` = deterministic, `b` = Sim, `c` = ML); bugs in the authors'
  code (duplicated regression coefficient, capacity target instead of `0/1`, single accepted
  stochastic improvement, resampled `sd`/`od`) are not reproduced.
* **Future work.** Repeat E1 without learning (constant `p̂`) and compare against a deterministic
  baseline with a capacity safety margin.
