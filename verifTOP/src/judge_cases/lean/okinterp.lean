/-
JUDGE CASE (must be ACCEPTED) — false positive found by the reviewer in round 3: in an
interpolated string `s!"…{term}…"` the term may contain its own literals, e.g. the character
`'"'`; the scanner took that quote as the end of the string and rejected the file as
"unterminated comment or literal". The scanner now follows the `{…}` of `s!"…"`.
VERDICT: ACCEPTED
-/
import Veriftop.Spec

namespace Veriftop.SolverOkinterp
open Veriftop

/-- A label with a quote character inside an interpolation (not used by the proof). -/
def label (inst : Instance) : String := s!"{ '"' }n = {inst.n}{ '"' }"

def solve (_inst : Instance) : Solution := []

theorem solve_correct : SolverCorrect solve := by
  intro inst _
  simp [solve, Feasible]

end Veriftop.SolverOkinterp
