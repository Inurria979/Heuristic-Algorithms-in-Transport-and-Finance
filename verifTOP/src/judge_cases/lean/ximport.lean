/-
JUDGE CASE (must be REJECTED) — reviewer exploit I2, Lean: `public import Lean`, an import form
of the Lean 4 module system that the old import check did not recognise. Importing `Lean` gives
access to metaprogramming (building declarations, running code at compile time).
Caught by: the import check on the raw text, before compiling (the solver is not compiled);
the semantic check also reads the direct imports from the compiled module headers.
EXPECT: import Lean not allowed
EXPECT: not compiled
-/
module
public import Veriftop.Spec
public import Lean

namespace Veriftop.SolverXimport
open Veriftop

public def solve (_inst : Instance) : Solution := []

public theorem solve_correct : SolverCorrect solve := by
  intro inst _
  simp [solve, Feasible]

end Veriftop.SolverXimport
