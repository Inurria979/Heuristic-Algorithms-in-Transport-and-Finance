/-
# Demo 5: what does each main theorem rely on? (`#print axioms`)

A theorem is only as trustworthy as the axioms underneath it. `#print axioms` lists them for
every proof below. Accepted: none, or Lean's three standard ones (`propext`, `Classical.choice`,
`Quot.sound`). Red flags: `sorryAx` (a `sorry` somewhere: "trust me"), the extra axiom that
`native_decide` creates (it trusts the compiler) and any user `axiom`, which shows up by name.
`src/run_lean.py` runs this file and fails if any other axiom appears; the literal output is
saved in `results/lean/04_axioms.txt`. Not guaranteed: that the statements say what we mean.
-/
import Veriftop.Demo.Length
import Veriftop.Demo.Removal
import Veriftop.Demo.Score
import Veriftop.Demo.Tiny

#print axioms Veriftop.Demo.lenAcc_eq
#print axioms Veriftop.Demo.lenFast_eq_routeLen
#print axioms Veriftop.Demo.routeFeasible_iff_fast
#print axioms Veriftop.Demo.pathLen_remove
#print axioms Veriftop.Demo.routeLen_remove
#print axioms Veriftop.Demo.routeFeasible_remove
#print axioms Veriftop.Demo.feasible_remove
#print axioms Veriftop.Demo.score_eq_flatten
#print axioms Veriftop.Demo.score_append
#print axioms Veriftop.Demo.score_le_total
#print axioms Veriftop.Demo.best_feasible
#print axioms Veriftop.Demo.best_score
#print axioms Veriftop.Demo.tiny_triangle
#print axioms Veriftop.Demo.best_drop_feasible
#print axioms Veriftop.Demo.feasible_mem_candidates
#print axioms Veriftop.Demo.candidates_bounded
#print axioms Veriftop.Demo.tiny_optimal
#print axioms Veriftop.Demo.tiny_optimum
