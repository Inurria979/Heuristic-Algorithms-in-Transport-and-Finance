/-
# Demo 4 (P6): the concrete instance `tiny`, its optimum, and a proof that nothing beats it

Property (plan P6): on `tiny` (data/tiny.txt, written once in `Veriftop.SpecSanity`) the
solution [[2,1],[3]] is feasible and scores 20 (`decide`), and EVERY feasible solution scores at
most 20 (optimality certificate). Method: a feasible solution is a list of at most 2 routes,
each a repeat-free list over the customers 1..4; there are finitely many, so we (1) prove by
hand that every feasible solution is in an explicit finite list (`candidates`), and (2) let the
Lean kernel check all of them (`decide`: evaluated by the kernel, no extra axioms; 57 candidates, instant).
What Lean guarantees: the optimality claim for `tiny`, over ALL solutions (also absurd ones:
routes of length 1000 are excluded by the proof of step 1, not by testing). What it does NOT
guarantee: anything about other instances. `native_decide` would also prove step 2 (and is the
fallback for bigger instances), but it compiles the check to machine code and trusts the compiler:
the axiom list then contains an extra `native_decide` axiom (see `Bugs/NativeDecideTrust.lean`). With `decide` only the kernel is trusted.
We avoid `native_decide` here (and the judge forbids it).
Bug twin: `Bugs/TinyWrongClaim.lean` (claims 3 customers fit in one route: `decide` says false).
-/
import Veriftop.Spec
import Veriftop.SpecSanity
import Veriftop.Demo.Removal

namespace Veriftop.Demo
open Veriftop
open Veriftop.SpecSanity (tiny)

/-- The optimum found by hand (and by brute force in data/tiny.txt): 0→2→1→5 and 0→3→5. -/
def best : Solution := [[2, 1], [3]]

theorem best_feasible : Feasible tiny best := by decide
theorem best_score : score tiny best = 20 := by decide

/-! ### The removal lemma applied to a concrete case -/

/-- `tiny` satisfies the triangle inequality (the hypothesis of `Removal.lean`), checked by `decide`
    on the 6·6·6 triples. -/
theorem tiny_triangle : Triangle tiny := by
  have h : ∀ i < 6, ∀ j < 6, ∀ k < 6,
      distOf tiny i k ≤ distOf tiny i j + distOf tiny j k := by decide
  exact fun i j k hi hj hk => h i hi j hj k hk

/-- Dropping customer 1 from the route [2,1] of the optimum leaves a feasible solution: the general
    theorem `feasible_remove`, instantiated (the length goes from 14 to 0→2→5 = 5+9 = 14). -/
theorem best_drop_feasible : Feasible tiny [[2], [3]] :=
  feasible_remove tiny (by decide) tiny_triangle [] [[3]] [2] [] 1 best_feasible

/-! ### Step 1: every feasible solution is in a finite list -/

/-- All lists of at most `k` customers taken from 1..4 (repeats allowed; filtered later). -/
def listsUpTo : Nat → List Route
  | 0 => [[]]
  | k + 1 => [] :: ([1, 2, 3, 4].flatMap fun a => (listsUpTo k).map (a :: ·))

/-- Routes that can occur in a feasible solution: repeat-free and feasible on its own. -/
def goodRoutes : List Route :=
  (listsUpTo 4).filter fun r => decide (r.Nodup ∧ RouteFeasible tiny r)

/-- All solutions with at most 2 routes made of good routes. -/
def candidates : List Solution :=
  ([] : Solution) :: (goodRoutes.map (fun r => [r]) ++
    goodRoutes.flatMap fun r1 => goodRoutes.map fun r2 => [r1, r2])

/-- Every list of at most `k` elements from 1..4 is in `listsUpTo k`. Induction on `k`. -/
theorem mem_listsUpTo : ∀ (k : Nat) (r : Route), r.length ≤ k → (∀ x ∈ r, x ∈ [1, 2, 3, 4]) →
    r ∈ listsUpTo k := by
  intro k
  induction k with
  | zero => intro r hl _; cases r with
    | nil => simp [listsUpTo]
    | cons a t => simp at hl
  | succ k ih =>
    intro r hl hx
    cases r with
    | nil => simp [listsUpTo]
    | cons a t =>
      have ha := hx a (by simp)
      have ht := ih t (by simp at hl; omega) (fun y hy => hx y (by simp [hy]))
      exact List.mem_cons_of_mem _ (List.mem_flatMap.mpr ⟨a, ha, List.mem_map.mpr ⟨t, ht, rfl⟩⟩)

/-- A route of a feasible solution is a good route. -/
theorem route_good (r : Route) (hr : RouteFeasible tiny r) (hnd : r.Nodup) : r ∈ goodRoutes := by
  have hcust : ∀ x ∈ r, x ∈ [1, 2, 3, 4] := by
    intro x hx
    have h : 0 < x ∧ x < 5 := hr.1 x hx          -- `IsCustomer tiny x` unfolds to this
    -- stated for plain numbers (`omega` does not look through the alias `Node`)
    have key : ∀ y : Nat, 0 < y → y < 5 → y ∈ [1, 2, 3, 4] := by
      intro y h1 h2; simp; omega
    exact key x h.1 h.2
  have hlen : r.length ≤ 4 :=                    -- no repeats and only 4 customers exist
    List.Nodup.length_le_of_subset hnd (fun x hx => hcust x hx)
  simp only [goodRoutes, List.mem_filter, decide_eq_true_eq]
  exact ⟨mem_listsUpTo 4 r hlen hcust, hnd, hr⟩

/-- Step 1: every feasible solution of `tiny` appears in `candidates`. -/
theorem feasible_mem_candidates (sol : Solution) (h : Feasible tiny sol) : sol ∈ candidates := by
  obtain ⟨hlen, hroutes, hnd⟩ := h
  have hgood : ∀ r ∈ sol, r ∈ goodRoutes := fun r hr =>
    route_good r (hroutes r hr) (List.Nodup.sublist (List.sublist_flatten_of_mem hr) hnd)
  have hm : tiny.m = 2 := rfl
  rw [hm] at hlen
  rcases sol with _ | ⟨a, _ | ⟨b, _ | ⟨c, rest⟩⟩⟩
  · simp [candidates]                             -- no route
  · have ha := hgood a (by simp)                  -- one route
    simp only [candidates, List.mem_cons, List.mem_append, List.mem_map, List.mem_flatMap]
    exact Or.inr (Or.inl ⟨a, ha, rfl⟩)
  · have ha := hgood a (by simp)                  -- two routes
    have hb := hgood b (by simp)
    simp only [candidates, List.mem_cons, List.mem_append, List.mem_map, List.mem_flatMap]
    exact Or.inr (Or.inr ⟨a, ha, b, hb, rfl⟩)
  · simp at hlen                                  -- three or more routes: too many vehicles

/-! ### Step 2: the kernel checks every candidate -/

/-- Every feasible candidate scores at most 20. Pure computation, checked by the kernel (`decide`). -/
theorem candidates_bounded : ∀ sol ∈ candidates, Feasible tiny sol → score tiny sol ≤ 20 := by
  decide

/-- P6, optimality certificate: NO feasible solution of `tiny` scores more than 20. -/
theorem tiny_optimal (sol : Solution) (h : Feasible tiny sol) : score tiny sol ≤ 20 :=
  candidates_bounded sol (feasible_mem_candidates sol h) h

/-- Together with `best`, the optimum is exactly 20. -/
theorem tiny_optimum : Feasible tiny best ∧ score tiny best = 20 ∧
    ∀ sol, Feasible tiny sol → score tiny sol ≤ 20 :=
  ⟨best_feasible, best_score, tiny_optimal⟩

end Veriftop.Demo
