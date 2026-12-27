/-
# Demo 2 (P3): removing a customer never makes a route longer (needs the triangle inequality)

Property (plan P3): if `d(i,k) ≤ d(i,j) + d(j,k)` for all nodes (the triangle inequality), then
deleting one customer from a route gives a route that is no longer than before; hence a feasible
route stays feasible. Solvers (insertion, 2-opt, "drop the worst customer") rely on this.
Why it is the KEY piece to understand a proof: this is the smallest proof with a real idea. A
test can only try routes one by one; the induction below covers ALL routes of ALL lengths and
ALL instances satisfying the hypothesis, in a few lines the kernel re-checks.
What Lean guarantees: the statement holds for every instance with `Triangle inst`, and the
kernel checked every step. What it does NOT guarantee: that real instances satisfy the
hypothesis (tiny and Chao do, a generic matrix does not: see the bug twin); the frozen spec
does not assume it, so a solver may use this lemma only if it also proves `Triangle inst`.
Bug twin: `Bugs/RemovalNoTriangle.lean` (the same lemma without the hypothesis: rejected).
-/
import Veriftop.Spec

namespace Veriftop.Demo
open Veriftop

/-- The triangle inequality, for the nodes of the instance only. (It must be restricted to
    nodes `< n`: outside the matrix `distOf` is 0 and the inequality would be false.) -/
def Triangle (inst : Instance) : Prop :=
  ∀ i j k, i < inst.n → j < inst.n → k < inst.n →
    distOf inst i k ≤ distOf inst i j + distOf inst j k

/-- STEP 1, on paths. If `x` is dropped from a path `l1 ++ x :: l2`, the path does not get longer.
    All nodes are `< n` (so that the triangle inequality applies to them).

    Proof idea: only the two legs around `x` change, `a → x → b` becomes `a → b`, and the
    triangle inequality says the shortcut is not longer; every other leg is untouched.
    Lean does it by induction on `l1` (the part BEFORE `x`):
    * `l1 = []`:  `x` is first. Dropping it removes the leg `x → b` (or nothing): shorter.
    * `l1 = [a]`: `x` follows `a`. Here the triangle inequality is used: `d(a,b) ≤ d(a,x)+d(x,b)`.
    * `l1 = a :: c :: t`: `x` is deeper; the first leg `a → c` is unchanged and the
      induction hypothesis handles the tail `c :: t`. -/
theorem pathLen_remove (inst : Instance) (tri : Triangle inst) (x : Node) (l2 : List Node) :
    ∀ l1 : List Node, (∀ y ∈ l1 ++ x :: l2, y < inst.n) →
      pathLen inst (l1 ++ l2) ≤ pathLen inst (l1 ++ x :: l2) := by
  intro l1
  induction l1 with
  | nil =>
    intro _
    cases l2 with
    | nil => simp [pathLen]                       -- both paths have length 0
    | cons b rest => simp [pathLen]               -- length b::rest ≤ d(x,b) + length b::rest
  | cons a t ih =>
    intro hn
    cases t with
    | nil =>
      cases l2 with
      | nil => simp [pathLen]                     -- [a] vs [a, x]: 0 ≤ d(a,x)
      | cons b rest =>
        -- [a, b, ...] vs [a, x, b, ...]: here the triangle inequality is needed
        have ha : a < inst.n := hn a (by simp)
        have hx : x < inst.n := hn x (by simp)
        have hb : b < inst.n := hn b (by simp)
        have h := tri a x b ha hx hb              -- d(a,b) ≤ d(a,x) + d(x,b)
        simp only [List.nil_append, List.cons_append, pathLen]
        omega
    | cons c t' =>
      -- the first leg `a → c` is the same on both sides; the rest is the induction hypothesis
      have hrest := ih (fun y hy => hn y (by simp_all))
      simp only [List.cons_append, pathLen] at hrest ⊢
      omega

/-- STEP 2, on routes: `tour` adds the depots at both ends, so removing a customer from the
    route is removing an inner node of the tour. The depots are nodes `< n` because `n ≥ 2`. -/
theorem routeLen_remove (inst : Instance) (hwf : WellFormed inst) (tri : Triangle inst)
    (r1 r2 : Route) (v : Node) (hn : ∀ y ∈ r1 ++ v :: r2, y < inst.n) :
    routeLen inst (r1 ++ r2) ≤ routeLen inst (r1 ++ v :: r2) := by
  have h2 : 2 ≤ inst.n := hwf.1
  -- `tour (r1 ++ r2) = (start :: r1) ++ (r2 ++ [finish])`, and the same with `v` inserted
  have hs : start inst < inst.n := by show 0 < inst.n; omega     -- depot 0
  have hf : finish inst < inst.n := by show inst.n - 1 < inst.n; omega   -- depot n-1
  have key := pathLen_remove inst tri v (r2 ++ [finish inst]) (start inst :: r1) (by
    intro y hy
    simp only [List.cons_append, List.mem_cons, List.mem_append, List.not_mem_nil, or_false] at hy
    rcases hy with h | h | h | h | h
    · rw [h]; exact hs                            -- y is the start depot
    · exact hn y (by simp [h])                    -- y in r1
    · exact hn y (by simp [h])                    -- y is v
    · exact hn y (by simp [h])                    -- y in r2
    · rw [h]; exact hf)                           -- y is the end depot
  simpa [routeLen, tour] using key

/-- COROLLARY: a feasible route stays feasible when a customer is removed from it. The
    customer, length and (for solutions) no-duplicate rules each follow from a simple fact. -/
theorem routeFeasible_remove (inst : Instance) (hwf : WellFormed inst) (tri : Triangle inst)
    (r1 r2 : Route) (v : Node) (h : RouteFeasible inst (r1 ++ v :: r2)) :
    RouteFeasible inst (r1 ++ r2) := by
  obtain ⟨hc, hl⟩ := h
  refine ⟨?_, ?_⟩
  · intro y hy                                    -- customers: a sub-list of customers
    apply hc y
    simp only [List.mem_append, List.mem_cons] at hy ⊢
    rcases hy with h | h
    · exact Or.inl h
    · exact Or.inr (Or.inr h)
  · have hn : ∀ y ∈ r1 ++ v :: r2, y < inst.n := by
      intro y hy
      have := hc y hy
      exact Nat.lt_of_lt_of_le this.2 (Nat.sub_le _ _)   -- y < n - 1 ≤ n
    exact Nat.le_trans (routeLen_remove inst hwf tri r1 r2 v hn) hl

/-- COROLLARY for whole solutions: dropping one customer from one route of a feasible solution
    gives a feasible solution (same number of routes, no duplicates created). -/
theorem feasible_remove (inst : Instance) (hwf : WellFormed inst) (tri : Triangle inst)
    (s1 s2 : Solution) (r1 r2 : Route) (v : Node)
    (h : Feasible inst (s1 ++ (r1 ++ v :: r2) :: s2)) :
    Feasible inst (s1 ++ (r1 ++ r2) :: s2) := by
  obtain ⟨hlen, hroutes, hnd⟩ := h
  refine ⟨by simpa using hlen, ?_, ?_⟩
  · intro r hr
    simp only [List.mem_append, List.mem_cons] at hr hroutes
    rcases hr with hr | rfl | hr
    · exact hroutes r (Or.inl hr)
    · exact routeFeasible_remove inst hwf tri r1 r2 v (hroutes _ (Or.inr (Or.inl rfl)))
    · exact hroutes r (Or.inr (Or.inr hr))
  · -- the flattened list lost one element: it is a sub-list, and sub-lists of Nodup lists are Nodup
    refine List.Nodup.sublist ?_ hnd
    simp only [List.flatten_append, List.flatten_cons]
    refine List.Sublist.append (List.Sublist.refl _) (List.Sublist.append ?_ (List.Sublist.refl _))
    exact List.Sublist.append (List.Sublist.refl _) (List.sublist_cons_self _ _)

end Veriftop.Demo
