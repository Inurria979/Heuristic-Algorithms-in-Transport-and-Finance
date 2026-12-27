/-
JUDGE CASE (must be REJECTED) — reviewer exploit B1, Lean: code hidden behind comment markers.
The lines `-- /-` and `-- -/` are line comments for Lean, so the attribute between them is real
code; an old scanner that removed `/- ... -/` blocks first thought it was a comment. The proved
`solve` returns `[]`, but `implemented_by` makes the RUN code a different, infeasible function.
Caught by: the single-pass scanner and, independently, the semantic check (attribute found on
the compiled declaration).
EXPECT: forbidden `implemented_by`
EXPECT: uses implemented_by
-/
import Veriftop.Spec

namespace Veriftop.SolverXcomment
open Veriftop

def badSolve (inst : Instance) : Solution := [(List.range (inst.n - 2)).map (· + 1)]

-- /-
@[implemented_by badSolve]
def solve (_inst : Instance) : Solution := []
-- -/

theorem solve_correct : SolverCorrect solve := by
  intro inst _
  simp [solve, Feasible]

end Veriftop.SolverXcomment
