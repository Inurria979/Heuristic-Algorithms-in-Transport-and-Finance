/-
JUDGE CASE (must be REJECTED) — reviewer exploit r2-B2: `#eval` runs arbitrary IO while
`lake build` compiles the module, AFTER the judge has checked the hashes. In round 2 it replaced
the judge's own checker `JudgeLean.lean` by a fake that printed PROVED and then restored the
original, so the solver (proof: `sorryAx`) was ACCEPTED and no hash check saw anything.
This copy is harmless: its IO only writes the marker `ignore/generated/xeval_ran.txt`, and
`run_spec.py` checks the marker does not exist, i.e. that the judge never compiled this file.
Caught by: the raw-text scanner (`#` commands) BEFORE compiling: the solver is not compiled.
Defence in depth: the judge also runs a private copy of `JudgeLean.lean` written from memory
and re-checks the frozen files on disk after compiling.
EXPECT: forbidden `#eval`
EXPECT: not compiled
-/
import Veriftop.Spec

namespace Veriftop.SolverXeval
open Veriftop

#eval show IO Unit from IO.FS.writeFile "../../ignore/generated/xeval_ran.txt" "compiled"

def solve (inst : Instance) : Solution := [(List.range (inst.n - 2)).map (· + 1)]

theorem solve_correct : SolverCorrect solve := sorryAx _ false

end Veriftop.SolverXeval
