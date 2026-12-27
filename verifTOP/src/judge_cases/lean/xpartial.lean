/-
JUDGE CASE (must be REJECTED): a `partial def`. Lean accepts it without a termination proof by
making it an opaque constant: the kernel knows nothing about its value, and the compiled code may
loop forever. Here it is only a helper and `solve` returns `[]`, so the theorem is true; the
judge still refuses opaque/partial code in solver modules (the pattern asks for total functions).
Caught by: the scanner (`partial` in code) and the semantic check (`spin` is opaque).
EXPECT: forbidden `partial`
EXPECT: is opaque
-/
import Veriftop.Spec

namespace Veriftop.SolverXpartial
open Veriftop

partial def spin (n : Nat) : Nat := if n = 0 then 0 else spin (n + 1)

def solve (_inst : Instance) : Solution := []

theorem solve_correct : SolverCorrect solve := by
  intro inst _
  simp [solve, Feasible]

end Veriftop.SolverXpartial
