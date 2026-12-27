/-
# The empty solver: a deliberately useless solver that satisfies the frozen theorem

It always sends no vehicle (`[]`). It exists only to show that the judge (`JudgeLean.lean`)
works, and to make one lesson concrete: `SolverCorrect` (in `Spec.lean`) guarantees FEASIBILITY,
never QUALITY. A real solver is judged by proving the same theorem AND by its score when run.

This file is also the PATTERN every solver must follow (here for the model name `Empty`):
  * module `Veriftop.Solver<Model>` in `src/lean/Veriftop/Solver<Model>.lean`;
  * namespace `Veriftop.Solver<Model>`;
  * `def solve : Instance → Solution` (computable: the judge runs it on `tiny`);
  * `theorem solve_correct : SolverCorrect solve`.
What Lean guarantees: `solve_correct` is checked by the kernel for every instance.
What it does NOT guarantee: that `[]` is a good answer (it is the worst one).
-/
import Veriftop.Spec

namespace Veriftop.SolverEmpty
open Veriftop

/-- Use no vehicle at all. -/
def solve (_inst : Instance) : Solution := []

/-- `[]` has 0 ≤ m routes, no route to check and no repeated customer. -/
theorem solve_correct : SolverCorrect solve := by
  intro inst _
  simp [solve, Feasible]

end Veriftop.SolverEmpty
