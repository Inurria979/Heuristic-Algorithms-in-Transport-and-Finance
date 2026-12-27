/-
JUDGE CASE (must be ACCEPTED) — false positive found while auditing the solvers in round 3: in
Lean 4.36 every `inductive` type with two or more constructors gets a compiler helper
`I.ctorIdx`, whose compiled code is a second helper `I.ctorIdx._impl` that the kernel never
checks. The semantic check rejected both, so a solver could not even declare a two-valued type
(the solver of Hydrogen used a `structure` to avoid it). The judge now allows exactly those two
generated names for a non-`Prop` inductive type of the solver with two or more constructors,
returning `Nat`; the same attributes written by hand are still rejected (by the scanner, which
since round 4 also reads comments and literals for those two words, and by the semantic check).
VERDICT: ACCEPTED
-/
import Veriftop.Spec

namespace Veriftop.SolverOkinductive
open Veriftop

/-- What to do with the instance: two constructors. -/
inductive Plan
  | stay
  | go

/-- Always decide to stay. -/
def plan (_inst : Instance) : Plan := .stay

def solve (inst : Instance) : Solution :=
  match plan inst with
  | .stay => []
  | .go => []

theorem solve_correct : SolverCorrect solve := by
  intro inst _
  simp [solve, plan, Feasible]

end Veriftop.SolverOkinductive
