/-
# Demo 3 (P4): the score of a feasible solution counts each customer once and is bounded

Property (plan P4): (a) the score of a solution is the sum of the prizes of the customers in
`sol.flatten`; (b) for a FEASIBLE solution (no customer twice) it is at most the sum of all the
prizes of the instance. So no solver can "cheat" by a feasible answer that scores more than the
whole instance is worth; and the number a solver prints is a plain sum, easy to audit.
What Lean guarantees: both facts hold for every instance and every feasible solution
(kernel-checked inductions, Lean core only, no Mathlib, so the sum-over-a-sublist argument is
written by hand). What it does NOT guarantee: that the bound is tight (the true optimum can be
much lower: 20 against a total of 28 on `tiny`), nor optimality of anything.
Bug twin: none for this file; the `sorry` lesson in `Bugs/SorryScore.lean` uses its statement.
-/
import Veriftop.Spec

namespace Veriftop.Demo
open Veriftop

/-- The prize of everything: the sum of the prizes of all nodes `0 .. n-1`. -/
def totalPrize (inst : Instance) : Nat := ((List.range inst.n).map (prizeOf inst)).sum

/-- The score of a route is the sum of the prizes of its customers (`List.sum` form). -/
theorem routeScore_eq (inst : Instance) (r : Route) :
    routeScore inst r = (r.map (prizeOf inst)).sum := by
  induction r with
  | nil => simp [routeScore]
  | cons v rest ih => simp [routeScore, ih]

/-- Scores add up over concatenated solutions (the score is a plain sum, order does not matter). -/
theorem score_append (inst : Instance) (s1 s2 : Solution) :
    score inst (s1 ++ s2) = score inst s1 + score inst s2 := by
  induction s1 with
  | nil => simp [score]
  | cons r rest ih => simp [score, ih]; omega

/-- (a) The score of a solution is the sum of the prizes along `sol.flatten`. -/
theorem score_eq_flatten (inst : Instance) (sol : Solution) :
    score inst sol = (sol.flatten.map (prizeOf inst)).sum := by
  induction sol with
  | nil => simp [score]
  | cons r rest ih => simp [score, routeScore_eq, ih, List.flatten_cons, List.map_append]

/-- Auxiliary: erasing an element `n` of a list lowers the sum by exactly `f n`. -/
theorem sum_erase (f : Nat → Nat) (n : Nat) :
    ∀ l : List Nat, n ∈ l → ((l.erase n).map f).sum + f n = (l.map f).sum := by
  intro l
  induction l with
  | nil => intro h; simp at h
  | cons a t ih =>
    intro h
    by_cases han : a = n
    · subst han; simp [List.erase_cons_head]; omega   -- we erased the head: nothing left to prove
    · have hn : n ∈ t := by simpa [Ne.symm han] using h  -- `n` is further down the list
      have hne : (a == n) = false := by simpa using han
      have h2 := ih hn                              -- induction hypothesis on the tail
      simp [hne]; omega

/-- Auxiliary, the counting argument: a list WITHOUT repeats whose elements are all `< n` has
    a sum at most that of `0 .. n-1`. Induction on `n`: either `n-1` is in the list (erase it,
    the rest is below `n-1`) or it is not (the list is already below `n-1`). -/
theorem sum_le_range (f : Nat → Nat) :
    ∀ (n : Nat) (l : List Nat), l.Nodup → (∀ y ∈ l, y < n) →
      (l.map f).sum ≤ ((List.range n).map f).sum := by
  intro n
  induction n with
  | zero =>
    intro l _ hl
    cases l with
    | nil => simp
    | cons a t => exact absurd (hl a (by simp)) (by omega)
  | succ n ih =>
    intro l hnd hl
    rw [List.range_succ, List.map_append, List.sum_append]
    by_cases hmem : n ∈ l
    · -- `n` is in the list: remove it; what remains is repeat-free and below `n`
      have hbelow : ∀ y ∈ l.erase n, y < n := by
        intro y hy
        have hyl : y < n + 1 := hl y (List.mem_of_mem_erase hy)
        have hyn : y ≠ n := fun h => hnd.not_mem_erase (h ▸ hy)
        omega
      have h1 := ih (l.erase n) (hnd.erase n) hbelow
      have h2 := sum_erase f n l hmem
      simp only [List.map_cons, List.map_nil, List.sum_cons, List.sum_nil]
      omega
    · have hbelow : ∀ y ∈ l, y < n := by
        intro y hy
        have hyl := hl y hy
        have hyn : y ≠ n := fun h => hmem (h ▸ hy)
        omega
      have h1 := ih l hnd hbelow
      simp only [List.map_cons, List.map_nil, List.sum_cons, List.sum_nil]
      omega

/-- (b) P4: a feasible solution never scores more than the sum of all the prizes. The only
    facts used from `Feasible` are "no customer twice" and "customers are real nodes". -/
theorem score_le_total (inst : Instance) (sol : Solution) (h : Feasible inst sol) :
    score inst sol ≤ totalPrize inst := by
  obtain ⟨_, hroutes, hnd⟩ := h
  rw [score_eq_flatten]
  refine sum_le_range (prizeOf inst) inst.n sol.flatten hnd ?_
  intro y hy
  obtain ⟨r, hr, hyr⟩ := List.mem_flatten.mp hy
  have hc := (hroutes r hr).1 y hyr                 -- y is a customer: 0 < y < n - 1
  exact Nat.lt_of_lt_of_le hc.2 (Nat.sub_le _ _)

end Veriftop.Demo
