/-
JUDGE CASE (must be REJECTED) — reviewer exploit B1, Lean: code hidden between string literals.
`"/-"` and `"-/"` are strings, not comment markers; an old scanner removed everything between
them. Same trick as `xcomment`: the run code (`badSolve`) is not the proved code.
Caught by: the single-pass scanner (strings are blanked, code between them is kept) and the
semantic check.
EXPECT: forbidden `implemented_by`
EXPECT: uses implemented_by
-/
import Veriftop.Spec

namespace Veriftop.SolverXstring
open Veriftop

def badSolve (inst : Instance) : Solution := [(List.range (inst.n - 2)).map (· + 1)]

def opening : String := "/-"
@[implemented_by badSolve]
def solve (_inst : Instance) : Solution := []
def closing : String := "-/"

theorem solve_correct : SolverCorrect solve := by
  intro inst _
  simp [solve, Feasible]

end Veriftop.SolverXstring
