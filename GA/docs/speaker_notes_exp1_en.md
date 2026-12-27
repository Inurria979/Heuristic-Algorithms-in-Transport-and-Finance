# Speaker notes: introduction and experiment 1 (slides 1–11)

## 1. Title
- We reproduce the One-Max GA from class with DEAP and fine-tune it to beat the basic version.
- Our contribution: compare tournament selection with biased-randomized (BR) selection, the same idea we use in simheuristics.
- The rows of bits show a population filling up with ones, generation after generation.

## 2. The One-Max problem
- Each solution is a bit string. Its fitness is its number of ones.
- The optimum (all ones) is obvious to us, but the GA only sees the fitness value.
- That is why it is a classic benchmark: we know exactly when the optimum is found and how much it cost.

## 3. How a GA searches
- Loop: selection → crossover → mutation → evaluation.
- Selection sets the **selection pressure**, that is, how strongly the best individuals are favored.
  - Too much pressure: everyone becomes alike early and diversity is lost.
  - Too little: the search drifts blindly.
- Crossover recombines existing bits but never creates new ones.
- Mutation is the only way to recover a 1 that the whole population has lost.

## 4. Starting point
- We reproduced the course code: 20 bits, 100 individuals, 50 generations, tournament k = 3.
- The best individual reaches 20 at generation 5, and the population average is about 19.8 by generation 10, as in class.
- That is too easy to compare settings, so from here on we use **100 bits**.

## 5. Three experiments
1. Selection: which way of choosing parents works best?
2. Full tuning: what is the best configuration for the two finalists?
3. Validation: does the improvement hold on new seeds?
- Metric: **fitness evaluations until the optimum** (lower is better), the median over 30 seeds.
- We count evaluations, not generations, so that different population sizes can be compared fairly.

## 6. Section: parent selection

## 7. Three ways of choosing parents (key slide)
- In every generation we pick 100 parents from 100 individuals, with replacement.
- **Roulette:** probability proportional to fitness.
  - It depends on fitness **ratios**. At the start everyone has about 50 ones, so the best (about 62) is only about 25 % more likely to be picked than an average individual.
  - The ratios get even flatter as the population improves (90 vs 85), so the curve is almost flat.
- **Tournament:** draw k individuals at random; the best one wins.
  - k = 1 is random selection. A larger k means more pressure.
  - With n = 100, the best individual wins about 3 % of tournaments with k = 3 and about 10 % with k = 10.
- **BR:** rank the population and pick position i with a geometric distribution, P(i) = β(1−β)^i.
  - The best individual is picked with probability ≈ β.
  - β → 0 is uniform selection; β → 1 is greedy.
- Key difference: tournament and BR are **rank-based** (only *who* is better matters); roulette is **fitness-proportional** (*how much* better matters).
  - Transform the fitness (for example, square it) and tournament and BR pick exactly the same parents; roulette does not.
- Caveat: the chart compares BR β = 0.20 with tournament k = 3. With n = 100, the tournament equivalent to β ≈ 0.10 is k = 10.

## 8. What is fixed and what is tested
- Fixed, from the course tuning slides:
  - 100 bits and 100 individuals;
  - two-point crossover with probability 0.9;
  - mutation probability 0.9 and about 1 bit flipped per mutated individual;
  - at most 100 generations.
- Mutation 0.9 sounds high, but it is the chance that an individual **enters** mutation. Each bit flips with probability 1/L, so each child changes about 0.9 bits out of 100 on average.
- Tested:
  - roulette (no parameter);
  - tournament k = 2, 3, 5, 10;
  - BR β = 0.02 … 0.40;
  - 30 runs each.

## 9. Roulette gets stuck
- Tournament and BR reach the optimum in every run.
- Roulette never does: it stalls at about 74/100, because with such similar fitness values it picks almost at random.
- Course setup (k = 3) reaches the optimum around generation 35–40.
- k = 10 and β = 0.20 reach it around generation 25.

## 10. More selection pressure, less effort
- Tournament: about 5,700 evaluations with k = 2, about 3,560 with k = 3 and about 2,480 with k = 10. Each extra step in k helps less.
- BR: the best value is β = 0.20, with about 2,280 evaluations. β = 0.40 gives the same.
- Both methods cover the same range of pressures and reach the same floor:
  - β = 0.02 ≈ k = 2;
  - β = 0.10 ≈ k = 10;
  - rule of thumb: β ≈ k/n.
- BR β = 0.20 vs course setup: **−36 %**, Mann-Whitney p < 0.001.
- BR β = 0.20 vs best tournament: **−8 %**, p ≈ 0.12, not significant.

## 11. Experiment 1: conclusions
- **Roulette is discarded:** 0/30 runs reach the optimum.
- **More pressure helps:** k = 10 needs 30 % fewer evaluations than k = 3, because One-Max has no local optima.
  - On problems with traps (such as Knapsack), this much pressure could cause premature convergence.
- **BR and tournament are tied:** BR is 8 % ahead, but the difference is not significant.
  - Finalists for experiment 2: BR β = 0.20 and tournament k = 10.

---

## Backup: likely questions
- **Doesn't mutation 0.9 wash out selection?**
  - No: each child changes about 0.9 bits out of 100, so it keeps 99 % of the parents that selection chose.
  - With the same mutation, roulette gets 0 % success and tournament 100 %.
  - What would wash selection out is a high per-bit rate (`indpb` ≈ 0.5, close to random search), not a high `mutpb`.
  - Near the optimum most mutations are harmful, so selection matters *more*, not less.
- **Why mutation if we already have crossover?**
  - Crossover cannot bring back a bit value that the whole population has lost.
  - The last few ones on the way to 100 usually come from mutation.
- **Isn't roulette just a softmax of the fitness?**
  - Both are value-based, but roulette depends on ratios and softmax on differences.
  - Softmax (Boltzmann selection) keeps the same pressure as the fitness level rises, and its temperature T controls that pressure. Roulette loses pressure as the population improves.
  - Roulette = softmax with T = 1 applied to ln f.
- **Tournament vs BR, if both are rank-based?**
  - The two probability curves are almost the same (β ≈ k/n), but:
    - k is an integer, β is continuous.
    - Scaling with population size: BR fixes **how many** top individuals become parents (β = 0.20 → about 10, for any n). The tournament fixes **what fraction** does (k = 10 → the top 21 %, for any n). If n changes, β must be re-tuned.
    - Cost: BR sorts the population (O(n log n)); the tournament makes k comparisons per parent and gives equal chances to tied individuals.
- **Why Mann-Whitney?**
  - It is non-parametric (no normality assumption) and compares 30 vs 30 runs.
  - We report medians because they are robust to outlier runs.
- **Selection bias from picking the best β and k on the same seeds?**
  - Slightly, yes. Experiment 3 re-checks the comparison on 50 new seeds.
- **Evaluations or generations?**
  - Here they are almost the same: about 99 evaluations per generation.
  - The difference matters in experiment 2, where the population size changes.
