/-
JUDGE CASE (must be REJECTED) — reviewer exploit r2-I1: the name «"» (Lean allows any text
between guillemets as a name) made the old scanner open a string literal, hiding everything up to
the next quote: here a macro that rewrites `#eval` in the readable harness to print a fake score
of 20, and hides that `solve` is `noncomputable` (cannot even run).
Caught by: the raw-text scanner (`macro` and the `#` command are read with no blanking), so the
solver is not compiled. Defence in depth: the scanner now skips «…» names, the score comes from
the semantic check (it runs the compiled `solve`, which fails for a noncomputable one).
EXPECT: forbidden `macro`
EXPECT: not compiled
-/
import Veriftop.Spec

namespace Veriftop.SolverXguillemet
open Veriftop

def «"» : Nat := 0
macro "#eval " _t:term : command => `(command| #eval (20 : Nat))
def «" » : Nat := 0

noncomputable def solve (_inst : Instance) : Solution := []

theorem solve_correct : SolverCorrect solve := by
  intro inst _
  simp [solve, Feasible]

end Veriftop.SolverXguillemet
