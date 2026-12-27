/-
# Sanity checks of the frozen specification (Lean)

A specification can be wrong in a way no proof will ever reveal: if `Feasible` were always
true, a solver returning garbage would "verify"; if `WellFormed` were always false, the solver
theorem would hold for free ("for every well-formed instance ..." with none existing). So we
test the spec itself on the didactic instance `tiny` (`data/tiny.txt`, copied by hand below;
`src/run_spec.py` checks that the numbers match the file):
  * non-vacuity: `tiny` is well formed, and the known optimum is feasible with score 20;
  * it rejects seven infeasible solutions, each breaking exactly ONE rule (each theorem also
    proves that the other rules hold, so the rejection happens for the stated reason).
What `decide` guarantees: the kernel evaluates the definitions on these inputs, so each result
is a real proof. What it does NOT guarantee: that the spec is right on other instances; these
are tests of the spec, not proofs about it.
-/
import Veriftop.Spec

namespace Veriftop.SpecSanity
open Veriftop

-- BEGIN tiny (same order as data/tiny.txt: n, m, tmax, prizes, distance rows)
/-- The didactic instance: 6 nodes (0 start, 5 end), 2 vehicles, routes of length at most 14. -/
def tiny : Instance where
  n := 6
  m := 2
  tmax := 14
  prizes := [0, 6, 9, 5, 8, 0]
  dist := [[0, 4, 5, 8, 10, 6],
           [4, 0, 5, 4, 6, 4],
           [5, 5, 0, 5, 5, 9],
           [8, 4, 5, 0, 4, 4],
           [10, 6, 5, 4, 0, 8],
           [6, 4, 9, 4, 8, 0]]
-- END tiny

/-- Non-vacuity: the solver theorem really applies to at least one instance. -/
theorem tiny_wellFormed : WellFormed tiny := by decide

/-- The rules for "well formed" are not trivially true: a missing prize breaks them. -/
theorem missing_prize_not_wellFormed : ¬ WellFormed { tiny with prizes := [0, 6, 9, 5, 8] } := by
  decide

/-- The optimum of `tiny`: 0→2→1→5 (5+5+4 = 14) and 0→3→5 (8+4 = 12). -/
def optimum : Solution := [[2, 1], [3]]

theorem optimum_lengths : routeLen tiny [2, 1] = 14 ∧ routeLen tiny [3] = 12 := by decide
theorem optimum_feasible : Feasible tiny optimum := by decide
theorem optimum_score : score tiny optimum = 9 + 6 + 5 := by decide

/-- Sending no vehicle at all is feasible (score 0): what `SolverEmpty` returns. -/
theorem empty_feasible : Feasible tiny [] := by decide

/-! Each infeasible solution below breaks exactly ONE rule: every theorem proves that it is not
`Feasible` AND that all the other rules hold, so it is rejected for the reason we claim. -/

/-- Too long: 0→2→1→3→5 has length 5+5+4+4 = 18 > 14. -/
theorem over_tmax : ¬ Feasible tiny [[2, 1, 3]] ∧
    routeLen tiny [2, 1, 3] = 18 ∧ (∀ v ∈ [2, 1, 3], IsCustomer tiny v) ∧
    [[2, 1, 3]].length ≤ tiny.m ∧ [[2, 1, 3]].flatten.Nodup := by decide

/-- Customer 1 in two routes (lengths 14 and 4+4 = 8): repeated ACROSS routes. -/
theorem repeated_across_routes : ¬ Feasible tiny [[2, 1], [1]] ∧
    (∀ r ∈ [[2, 1], [1]], RouteFeasible tiny r) ∧ [[2, 1], [1]].length ≤ tiny.m := by decide

/-- Customer 1 twice in the same route (length 4+0+4 = 8): repeated INSIDE a route. -/
theorem repeated_inside_route : ¬ Feasible tiny [[1, 1]] ∧
    (∀ r ∈ [[1, 1]], RouteFeasible tiny r) ∧ [[1, 1]].length ≤ tiny.m := by decide

/-- The start depot 0 listed as a customer (length 0+8+4 = 12). -/
theorem contains_start : ¬ Feasible tiny [[0, 3]] ∧
    routeLen tiny [0, 3] ≤ tiny.tmax ∧ [[0, 3]].length ≤ tiny.m ∧ [[0, 3]].flatten.Nodup := by
  decide

/-- The end depot 5 listed as a customer (length 6+0 = 6). -/
theorem contains_finish : ¬ Feasible tiny [[5]] ∧
    routeLen tiny [5] ≤ tiny.tmax ∧ [[5]].length ≤ tiny.m ∧ [[5]].flatten.Nodup := by decide

/-- Node 6 does not exist (n = 6 means nodes 0..5); its made-up distances are 0, so only the
    customer rule can reject it. -/
theorem out_of_range : ¬ Feasible tiny [[6]] ∧
    routeLen tiny [6] ≤ tiny.tmax ∧ [[6]].length ≤ tiny.m ∧ [[6]].flatten.Nodup := by decide

/-- Three routes with only m = 2 vehicles (lengths 8, 14, 12, no repeats). -/
theorem too_many_routes : ¬ Feasible tiny [[1], [2], [3]] ∧
    (∀ r ∈ [[1], [2], [3]], RouteFeasible tiny r) ∧ [[1], [2], [3]].flatten.Nodup := by decide

/-! Maximality (optional theorem `SolverMaximal`). -/

/-- The optimum is maximal: customer 4 does not fit anywhere (best insertion 0→2→4→1→5 = 20 > 14,
    0→4→3→5 = 18 > 14) and both vehicles are in use. -/
theorem optimum_maximal : Maximal tiny optimum := by decide

/-- Sending no vehicle is NOT maximal: a vehicle is free and the route [1] (length 8) fits. -/
theorem empty_not_maximal : ¬ Maximal tiny [] := by decide

/-- Feasible but NOT maximal, with no free vehicle: customer 2 fits in front of 1
    (0→2→1→5 = 14). This exercises rule (1), insertion into an existing route. -/
theorem feasible_not_maximal : Feasible tiny [[1], [3]] ∧ ¬ Maximal tiny [[1], [3]] := by decide

end Veriftop.SpecSanity
