/-
# Feasibility proof of the greedy solver `haiku` (Lean)

Property P1 of the plan: `SolverCorrect solve`, i.e. for EVERY instance the answer is feasible. The
proof never looks at the distances: each route is only ever extended by an insertion that the frozen
`RouteFeasible` has accepted (`bestAt_spec`, `best_spec`), so it is feasible by construction. The
no-repeat rule across routes comes from a permutation invariant: routes plus leftovers are always a
permutation of the customers, so no customer is taken twice (`insert_perm`, `routesIter_spec`).
The kernel checks every step; nothing is tested.
-/
import Veriftop.SolverHaiku.Greedy

namespace Veriftop.SolverHaiku
open Veriftop

/-- Inserting `v` into `cur` and removing it from `rem` keeps the customers as a permutation. -/
theorem insert_perm (cur : Route) (i v : Nat) (rem : List Node) (hv : v ∈ rem) :
    (insertAt cur i v ++ rem.erase v).Perm (cur ++ rem) := by
  have h1 : (insertAt cur i v).Perm (v :: cur) := by
    have h := List.perm_middle (a := v) (l₁ := cur.take i) (l₂ := cur.drop i)
    unfold insertAt
    rwa [List.take_append_drop] at h
  have h2 : (v :: (cur ++ rem.erase v)).Perm (cur ++ v :: rem.erase v) := List.perm_middle.symm
  have h3 : (cur ++ v :: rem.erase v).Perm (cur ++ rem) :=
    List.Perm.append_left cur (List.perm_cons_erase hv).symm
  exact (h1.append_right _).trans (h2.trans h3)

theorem bestAt_spec {inst : Instance} {cur : Route} {v i : Nat}
    (h : bestAt inst cur v = some i) : RouteFeasible inst (insertAt cur i v) := by
  simpa using List.find?_some h

theorem pick_spec (inst : Instance) (v : Node) (i : Nat) (r : Option (Node × Nat)) (x j : Nat)
    (h : pick inst v i r = some (x, j)) : (x = v ∧ j = i) ∨ r = some (x, j) := by
  rcases r with _ | ⟨u, k⟩
  · simp only [pick, Option.some.injEq, Prod.mk.injEq] at h
    exact Or.inl ⟨h.1.symm, h.2.symm⟩
  · by_cases hc : prizeOf inst u < prizeOf inst v
    · simp only [pick, hc, ↓reduceIte, Option.some.injEq, Prod.mk.injEq] at h
      exact Or.inl ⟨h.1.symm, h.2.symm⟩
    · simp only [pick, hc, ↓reduceIte] at h
      exact Or.inr h

/-- A scan step keeps the invariant "the candidate is feasible", and its candidate is either the
old one or `v` itself. -/
theorem bestStep_spec (inst : Instance) (cur : Route) (acc : Option (Node × Nat)) (v : Node)
    (hacc : ∀ u k, acc = some (u, k) → RouteFeasible inst (insertAt cur k u))
    (x j : Nat) (h : bestStep inst cur acc v = some (x, j)) :
    RouteFeasible inst (insertAt cur j x) ∧ (acc = some (x, j) ∨ x = v) := by
  unfold bestStep at h
  rcases hb : bestAt inst cur v with _ | i
  · simp only [hb] at h
    exact ⟨hacc x j h, Or.inl h⟩
  · simp only [hb] at h
    rcases pick_spec inst v i acc x j h with ⟨rfl, rfl⟩ | hr
    · exact ⟨bestAt_spec hb, Or.inr rfl⟩
    · exact ⟨hacc x j hr, Or.inl hr⟩

theorem best_fold_spec (inst : Instance) (cur : Route) : ∀ (rem : List Node) (acc : Option (Node × Nat)),
    (∀ u k, acc = some (u, k) → RouteFeasible inst (insertAt cur k u)) →
    ∀ (x j : Nat), rem.foldl (bestStep inst cur) acc = some (x, j) →
      RouteFeasible inst (insertAt cur j x) ∧ (acc = some (x, j) ∨ x ∈ rem)
  | [], acc, hacc, x, j, h => by
    simp only [List.foldl_nil] at h
    exact ⟨hacc x j h, Or.inl h⟩
  | w :: ws, acc, hacc, x, j, h => by
    rw [List.foldl_cons] at h
    have hacc' : ∀ u k, bestStep inst cur acc w = some (u, k) →
        RouteFeasible inst (insertAt cur k u) :=
      fun u k hk => (bestStep_spec inst cur acc w hacc u k hk).1
    obtain ⟨hf, hor⟩ := best_fold_spec inst cur ws (bestStep inst cur acc w) hacc' x j h
    refine ⟨hf, ?_⟩
    rcases hor with h1 | h1
    · rcases (bestStep_spec inst cur acc w hacc x j h1).2 with h3 | h3
      · exact Or.inl h3
      · exact Or.inr (by rw [h3]; exact List.mem_cons_self)
    · exact Or.inr (List.mem_cons_of_mem _ h1)

/-- `best` returns a leftover customer that fits, at a position where the route stays feasible. -/
theorem best_spec (inst : Instance) (cur : Route) (rem : List Node) (x j : Nat)
    (h : best inst cur rem = some (x, j)) :
    x ∈ rem ∧ RouteFeasible inst (insertAt cur j x) := by
  have h' : rem.foldl (bestStep inst cur) none = some (x, j) := h
  obtain ⟨hf, hor⟩ := best_fold_spec inst cur rem none (by intro u k hk; simp at hk) x j h'
  rcases hor with h1 | h1
  · simp at h1
  · exact ⟨h1, hf⟩

theorem growStep_spec (inst : Instance) (st : Route × List Node)
    (hst : st.1 = [] ∨ RouteFeasible inst st.1) :
    ((growStep inst st).1 = [] ∨ RouteFeasible inst (growStep inst st).1) ∧
      ((growStep inst st).1 ++ (growStep inst st).2).Perm (st.1 ++ st.2) := by
  unfold growStep
  rcases hb : best inst st.1 st.2 with _ | ⟨v, i⟩
  · simp only [] at hb ⊢
    exact ⟨hst, List.Perm.refl _⟩
  · obtain ⟨hv, hf⟩ := best_spec inst st.1 st.2 v i hb
    exact ⟨Or.inr hf, insert_perm st.1 i v st.2 hv⟩

theorem growIter_spec (inst : Instance) : ∀ (xs : List Nat) (st : Route × List Node),
    (st.1 = [] ∨ RouteFeasible inst st.1) →
    ((growIter inst xs st).1 = [] ∨ RouteFeasible inst (growIter inst xs st).1) ∧
      ((growIter inst xs st).1 ++ (growIter inst xs st).2).Perm (st.1 ++ st.2)
  | [], st, hst => ⟨hst, List.Perm.refl _⟩
  | _ :: xs, st, hst => by
    obtain ⟨h1, h2⟩ := growStep_spec inst st hst
    obtain ⟨h3, h4⟩ := growIter_spec inst xs (growStep inst st) h1
    exact ⟨h3, h4.trans h2⟩

theorem vehicle_spec (inst : Instance) (st : Solution × List Node) :
    (vehicle inst st).1.length ≤ st.1.length + 1 ∧
    ((∀ r ∈ st.1, RouteFeasible inst r) → ∀ r ∈ (vehicle inst st).1, RouteFeasible inst r) ∧
    ((vehicle inst st).1.flatten ++ (vehicle inst st).2).Perm (st.1.flatten ++ st.2) := by
  obtain ⟨hf, hp⟩ := growIter_spec inst (List.range st.2.length) ([], st.2) (Or.inl rfl)
  have hf' : (grow inst [] st.2).1 = [] ∨ RouteFeasible inst (grow inst [] st.2).1 := hf
  have hp' : ((grow inst [] st.2).1 ++ (grow inst [] st.2).2).Perm st.2 := hp
  unfold vehicle
  dsimp only
  split
  · exact ⟨by omega, id, List.Perm.refl _⟩
  · rename_i hne
    have hfeas : RouteFeasible inst (grow inst [] st.2).1 := hf'.resolve_left hne
    refine ⟨by simp, ?_, ?_⟩
    · intro h r hr
      rcases List.mem_append.mp hr with hr | hr
      · exact h r hr
      · rw [List.mem_singleton] at hr
        rw [hr]
        exact hfeas
    · simp only [List.flatten_append, List.flatten_cons, List.flatten_nil, List.append_nil,
        List.append_assoc]
      exact List.Perm.append_left _ hp'

theorem routesIter_spec (inst : Instance) : ∀ (xs : List Nat) (st : Solution × List Node),
    (routesIter inst xs st).1.length ≤ st.1.length + xs.length ∧
    ((∀ r ∈ st.1, RouteFeasible inst r) → ∀ r ∈ (routesIter inst xs st).1, RouteFeasible inst r) ∧
    ((routesIter inst xs st).1.flatten ++ (routesIter inst xs st).2).Perm (st.1.flatten ++ st.2)
  | [], st => by simp [routesIter]
  | x :: xs, st => by
    obtain ⟨h1, h2, h3⟩ := vehicle_spec inst st
    obtain ⟨h4, h5, h6⟩ := routesIter_spec inst xs (vehicle inst st)
    have e : routesIter inst (x :: xs) st = routesIter inst xs (vehicle inst st) := rfl
    rw [e]
    refine ⟨?_, fun hs => h5 (h2 hs), h6.trans h3⟩
    simp only [List.length_cons] at h4 ⊢
    omega

theorem routes_spec (k : Nat) (inst : Instance) (rem : List Node) :
    (routes k inst rem).1.length ≤ k ∧
    (∀ r ∈ (routes k inst rem).1, RouteFeasible inst r) ∧
    ((routes k inst rem).1.flatten ++ (routes k inst rem).2).Perm rem := by
  obtain ⟨h1, h2, h3⟩ := routesIter_spec inst (List.range k) ([], rem)
  refine ⟨?_, h2 (by simp), ?_⟩
  · simpa [routes] using h1
  · simpa [routes] using h3

/-- THE CLAIM (mandatory): for every instance, the greedy answer is feasible. -/
theorem solve_correct : SolverCorrect solve := by
  intro inst _
  have hnd : (List.range' 1 (inst.n - 2)).Nodup := List.nodup_range'
  obtain ⟨h1, h2, h3⟩ := routes_spec inst.m inst (List.range' 1 (inst.n - 2))
  exact ⟨h1, h2, (h3.nodup_iff.mpr hnd).sublist (List.sublist_append_left _ _)⟩

end Veriftop.SolverHaiku
