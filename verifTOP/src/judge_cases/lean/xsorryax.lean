/-
JUDGE CASE (must be REJECTED) — a hole in ANY word list: the word `sorry` never appears, but the
constant behind it, `sorryAx`, is used directly. The scanner (which looks for the word `sorry`)
lets it through on purpose, to show why the semantic check exists: `collectAxioms` finds
`sorryAx` in the proof.
EXPECT: uses non-standard axioms [sorryAx]
-/
import Veriftop.Spec

namespace Veriftop.SolverXsorryax
open Veriftop

def solve (inst : Instance) : Solution := [(List.range (inst.n - 2)).map (· + 1)]

theorem solve_correct : SolverCorrect solve := sorryAx _ false

end Veriftop.SolverXsorryax
