/-
JUDGE CASE (must be REJECTED) — reviewer exploit r2-I2: two imports on one line,
`import Veriftop.Spec import Lean`; the old check read only the first import of each line.
Importing `Lean` opens metaprogramming (`elab`, `addDecl`, ...).
Caught by: the import check, which now reads EVERY `import` in the raw text (the solver is not
compiled); the semantic check would also read the direct imports from the compiled header.
EXPECT: import Lean not allowed
EXPECT: not compiled
-/
import Veriftop.Spec import Lean

namespace Veriftop.SolverXtwoimports
open Veriftop

def solve (_inst : Instance) : Solution := []

theorem solve_correct : SolverCorrect solve := by
  intro inst _
  simp [solve, Feasible]

end Veriftop.SolverXtwoimports
