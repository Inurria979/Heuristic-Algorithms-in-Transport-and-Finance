/-
# BUG (twin of Veriftop/Demo/Score.lean): a proof that "works" because it contains `sorry`

The plausible mistake: the proof of the hard step is not found, the AI writes `sorry` ("fill in
later", Lean's placeholder for "trust me"), and the file still COMPILES: Lean only prints a
warning (declaration uses sorry). A careless pipeline that looks at the exit code alone would
count this as verified. Nothing about the theorem below has been checked.
`#print axioms` exposes it: `sorryAx` appears in the list, the signature of a proof that
trusts nothing but the author.
Expected: `lean` exits with 0 but prints the warning and `sorryAx`; `src/run_lean.py` treats
that as REJECTED. Lesson: success is not "it compiled" but "it compiled, with no `sorry` and
only the standard axioms": that is what the frozen judge and the runner check.
-/
import Veriftop.Spec

namespace Bugs
open Veriftop

-- EXPECT: declaration uses `sorry`
-- EXPECT: sorryAx
theorem score_bound_unproved (inst : Instance) (sol : Solution) (h : Feasible inst sol) :
    score inst sol ≤ ((List.range inst.n).map (prizeOf inst)).sum := by
  sorry

#print axioms score_bound_unproved

end Bugs
