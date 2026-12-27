/-
# HARNESS SANITY CHECK — a WRONG solver that the judge must reject (`src/check_solver.py allin`)

Plausible mistake: "send one vehicle through every customer". The definition compiles, and the
"proof" is `sorry`: Lean's way of saying "trust me". `lake build` ACCEPTS the file with only a
warning ("declaration uses 'sorry'"), which is exactly why the judge does not stop at the build:
it rejects the word `sorry` in the source, and the semantic check (`JudgeLean.lean`) shows that
the theorem depends on `sorryAx`. The claim is in fact false: on `tiny` the route
0→1→2→3→4→5 has length 4+5+5+4+8 = 26 > 14.
Lesson: "it compiles" is not "it is proved". This module is NOT imported by `Veriftop.lean`, so
`lake build` of the library never sees it; only the judge builds it on purpose.
It follows the solver pattern of `SolverEmpty.lean` exactly.
-/
import Veriftop.Spec

namespace Veriftop.SolverAllin
open Veriftop

/-- One route visiting customers 1, 2, ..., n-2 in order (WRONG: ignores tmax and m). -/
def solve (inst : Instance) : Solution := [(List.range (inst.n - 2)).map (· + 1)]

/-- Not a proof: `sorry` closes any goal, true or false. -/
theorem solve_correct : SolverCorrect solve := by
  intro inst _
  sorry

end Veriftop.SolverAllin
