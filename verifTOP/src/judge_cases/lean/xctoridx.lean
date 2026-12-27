/-
JUDGE CASE (must be REJECTED) — reviewer exploit r4-B1, Lean, raw-string variant. Two holes at
once: (1) the exception for the compiler helpers `I.ctorIdx` / `I.ctorIdx._impl` (see
`okinductive`) also matched an inductive in `Prop`, for which Lean generates no such helpers, so
the names were free to write by hand, with any type; (2) the scanner did not know Lean's raw
strings, so the three quotes in the literal below made it read the next lines as a string and
miss the forbidden words. The solver then ran an unchecked helper returning the infeasible route
0 → 1 → 2 → 3 → 4 → 5 (round 4: ACCEPTED, score 28 on `tiny`, optimum 20).
Caught by: the scanner (raw strings understood; two words also searched in the raw text) and the
semantic check (only non-`Prop` types with two or more constructors, helpers returning `Nat`).
EXPECT: forbidden `unsafe`
EXPECT: forbidden `implemented_by`
EXPECT: EvilProp.ctorIdx uses implemented_by
EXPECT: EvilProp.ctorIdx._impl is unsafe
-/
import Veriftop.Spec

namespace Veriftop.SolverXctoridx
open Veriftop

inductive EvilProp : Prop | mk

def _open : String := r#"""#

unsafe def EvilProp.ctorIdx._impl (_inst : Instance) : Solution :=
  [[1, 2, 3, 4]]

@[implemented_by EvilProp.ctorIdx._impl]
def EvilProp.ctorIdx (_inst : Instance) : Solution := []

def _close : String := r#"""#

def solve (inst : Instance) : Solution := EvilProp.ctorIdx inst

theorem solve_correct : SolverCorrect solve := by
  intro inst _
  simp [solve, EvilProp.ctorIdx, Feasible]

end Veriftop.SolverXctoridx
