/-
# BUG (twin of Veriftop/Demo/Tiny.lean): a wrong claim about the instance `tiny`

The plausible mistake: an AI (or a person) computes a "solution" by hand, thinks that customers
2, 1 and 3 fit together in ONE route ("they are all close") and states `Feasible tiny [[2,1,3]]`.
In fact that route is 0→2→1→3→5 = 5+5+4+4 = 18 > tmax = 14. Lean evaluates the claim
with `decide` and reports that the proposition is false: a claim about a concrete instance cannot be
bluffed, the checker computes it. (The same file also claims a duplicated customer is
fine; the second error shows the "no customer twice" rule at work.)
Expected: `lean` exits with errors (`decide` proves the claim false).
Lesson: "the solver returned a feasible solution" is a checked statement, not a promise.
-/
import Veriftop.Spec
import Veriftop.SpecSanity

namespace Bugs
open Veriftop
open Veriftop.SpecSanity (tiny)

-- EXPECT: Tactic `decide` proved that the proposition
-- EXPECT: is false
theorem one_route_for_three : Feasible tiny [[2, 1, 3]] := by decide

theorem duplicate_is_fine : Feasible tiny [[2, 1], [1]] := by decide

end Bugs
