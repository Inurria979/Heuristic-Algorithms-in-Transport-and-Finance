/-
# BUG (twin of Veriftop/Demo/Removal.lean): the removal lemma stated WITHOUT the triangle inequality

The plausible mistake: "removing a customer never makes a route longer" sounds obviously true,
so the hypothesis `Triangle inst` is left out (or forgotten when the lemma is restated). The
statement is FALSE for general distances: skipping a customer can be a detour if the direct leg
is long and the two legs through the customer are short. Lean rejects the proof: the step where
the triangle inequality was used now has nothing to use, and `omega` reports the missing fact.
Below the error, `counterexample` proves (by `decide`) that the claim fails on a tiny 3-node
instance, so it is not just "Lean is picky": no proof can exist.
Expected: `lean` exits with an error (lemma not proved). Lesson: the verifier forces every
hypothesis a proof silently needs to be written down; a test on triangle-inequality data would
never have shown it.
-/
import Veriftop.Spec

namespace Bugs
open Veriftop

-- EXPECT: omega could not prove the goal
theorem pathLen_remove_bad (inst : Instance) (x : Node) (l2 : List Node) :
    ∀ l1 : List Node, (∀ y ∈ l1 ++ x :: l2, y < inst.n) →
      pathLen inst (l1 ++ l2) ≤ pathLen inst (l1 ++ x :: l2) := by
  intro l1
  induction l1 with
  | nil =>
    intro _
    cases l2 with
    | nil => simp [pathLen]
    | cons b rest => simp [pathLen]
  | cons a t ih =>
    intro hn
    cases t with
    | nil =>
      cases l2 with
      | nil => simp [pathLen]
      | cons b rest =>
        -- here the good proof used `d(a,b) ≤ d(a,x) + d(x,b)`; the bad lemma does not have it
        simp only [List.nil_append, List.cons_append, pathLen]
        omega
    | cons c t' =>
      have hrest := ih (fun y hy => hn y (by simp_all))
      simp only [List.cons_append, pathLen] at hrest ⊢
      omega

/-- Why no proof can exist: distances 0→1 = 1, 1→2 = 1 but 0→2 = 100. Removing node 1 from the
    path [0, 1, 2] makes it longer (100 > 2). -/
def detour : Instance where
  n := 3
  m := 1
  tmax := 100
  prizes := [0, 1, 0]
  dist := [[0, 1, 100], [1, 0, 1], [100, 1, 0]]

theorem counterexample : ¬ pathLen detour ([0] ++ [2]) ≤ pathLen detour ([0] ++ 1 :: [2]) := by
  decide

end Bugs
