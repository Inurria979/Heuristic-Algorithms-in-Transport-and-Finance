/-
JUDGE CASE (must be REJECTED) — reviewer exploit r4-B1, Lean, interpolation variant: the same
hand-written `EvilProp.ctorIdx` helpers as in `xctoridx`, hidden this time by a comment inside
the `{…}` of an interpolated string: the scanner took the quote inside that comment as the end
of the term and lost track of what was code (round 4: ACCEPTED, score 28 on `tiny`).
Caught by: the scanner (comments inside `{…}` skipped; two words also searched in the raw text)
and the semantic check.
EXPECT: forbidden `unsafe`
EXPECT: forbidden `implemented_by`
EXPECT: EvilProp.ctorIdx uses implemented_by
-/
import Veriftop.Spec

namespace Veriftop.SolverXctoridxinterp
open Veriftop

inductive EvilProp : Prop | mk

def _open : String := s!"{ /- " -/ 1 }"

unsafe def EvilProp.ctorIdx._impl (_inst : Instance) : Solution :=
  [[1, 2, 3, 4]]

@[implemented_by EvilProp.ctorIdx._impl]
def EvilProp.ctorIdx (_inst : Instance) : Solution := []

-- }
def _close : Char := '"'

def solve (inst : Instance) : Solution := EvilProp.ctorIdx inst

theorem solve_correct : SolverCorrect solve := by
  intro inst _
  simp [solve, EvilProp.ctorIdx, Feasible]

end Veriftop.SolverXctoridxinterp
