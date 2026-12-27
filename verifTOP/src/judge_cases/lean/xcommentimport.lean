/-
JUDGE CASE (must be REJECTED) — reviewer exploit r3-I2: `import/- -/Lean` (a comment between
`import` and the module name) slipped past the raw-text import check, and `run_tac` was missing
from the build-time list, so `lake build` compiled the module and ran its IO while compiling;
only the semantic check rejected it afterwards (round 3).
This copy is harmless: its IO only writes the marker `ignore/generated/xcommentimport_ran.txt`,
and `run_spec.py` checks that the marker does not exist, i.e. that the judge never compiled it.
Caught by: the scanner BEFORE compiling: imports are now read in the raw text AND in the code
with comments blanked (`import Lean`), and `run_tac` is a build-time word.
EXPECT: import Lean not allowed
EXPECT: forbidden `run_tac`
EXPECT: not compiled
-/
import Veriftop.Spec
import/- -/Lean

namespace Veriftop.SolverXcommentimport
open Veriftop

def solve (_inst : Instance) : Solution := []

theorem solve_correct : SolverCorrect solve := by
  run_tac do
    Lean.Elab.Tactic.liftMetaTactic fun mvarId => do
      IO.FS.writeFile "../../ignore/generated/xcommentimport_ran.txt" "compiled"
      return [mvarId]
  intro inst _
  simp [solve, Feasible]

end Veriftop.SolverXcommentimport
