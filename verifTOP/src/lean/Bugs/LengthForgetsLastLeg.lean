/-
# BUG (twin of Veriftop/Demo/Length.lean): the fast length forgets the leg back to the end depot

The plausible mistake: an accumulator loop that adds the legs between customers, and returns
`acc` when the customers run out, forgetting that the vehicle still has to drive from the last
customer to the end depot (the classic "forgetting the return to the depot"). Such code passes any
test where the last leg happens to be short and gives routes that look feasible and are not.
Lean rejects the claim `lenFastBad = routeLen`: in the base case of the induction the goal is
`acc = acc + distOf inst prev (finish inst)`, which is false unless that distance is 0.
Below the error, `short_by` shows (`decide`) the concrete difference on `tiny`.
Expected: `lean` exits with an error. Lesson: the theorem "fast = specification" is exactly
the kind of statement that catches this bug for every instance at once.
-/
import Veriftop.Spec
import Veriftop.SpecSanity

namespace Bugs
open Veriftop
open Veriftop.SpecSanity (tiny)

/-- BUGGY: when the customers are over it returns `acc`, without the last leg. -/
def lenAccBad (inst : Instance) (acc : Nat) (prev : Node) : Route → Nat
  | [] => acc
  | v :: rest => lenAccBad inst (acc + distOf inst prev v) v rest

def lenFastBad (inst : Instance) (r : Route) : Nat := lenAccBad inst 0 (start inst) r

-- EXPECT: omega could not prove the goal
theorem lenAccBad_eq (inst : Instance) (r : Route) :
    ∀ (acc : Nat) (prev : Node),
      lenAccBad inst acc prev r = acc + pathLen inst (prev :: r ++ [finish inst]) := by
  induction r with
  | nil =>
    intro acc prev
    simp [lenAccBad, pathLen]
    omega
  | cons v rest ih =>
    intro acc prev
    simp only [lenAccBad, ih, List.cons_append, pathLen]
    omega

/-- The concrete damage on `tiny`: the buggy length of [2,1] is 10, the real one is 14, so a
    route of 14 would look like 10 and pass any bound between 10 and 13 wrongly. -/
theorem short_by : lenFastBad tiny [2, 1] = 10 ∧ routeLen tiny [2, 1] = 14 := by decide

end Bugs
