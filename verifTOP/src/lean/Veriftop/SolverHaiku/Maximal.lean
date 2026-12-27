/-
# Maximality proof of the greedy solver `haiku` (Lean, OPTIONAL claim)

`SolverMaximal`: no unvisited customer still fits. Each route is grown until NOBODY of the leftovers
fits into it (`growIter_stuck`), and a closed route never changes again while the leftovers only
shrink (`routesIter_maximal`). A vehicle that could not start a route means that no leftover fits
even alone (`[v]`), which the solver only reaches when no vehicle is used. This is NOT optimality:
a maximal solution can still score far below the best one.
-/
import Veriftop.SolverHaiku.Feasible

namespace Veriftop.SolverHaiku
open Veriftop

theorem bestStep_none {inst : Instance} {cur : Route} {acc : Option (Node × Nat)} {v : Node}
    (h : bestStep inst cur acc v = none) : acc = none ∧ bestAt inst cur v = none := by
  unfold bestStep at h
  rcases hb : bestAt inst cur v with _ | i
  · simp only [hb] at h
    exact ⟨h, rfl⟩
  · simp only [hb] at h
    rcases acc with _ | ⟨u, k⟩
    · have hp : pick inst v i none = some (v, i) := rfl
      rw [hp] at h
      cases h
    · by_cases hc : prizeOf inst u < prizeOf inst v
      · have hp : pick inst v i (some (u, k)) = some (v, i) := by simp only [pick, hc, ↓reduceIte]
        rw [hp] at h
        cases h
      · have hp : pick inst v i (some (u, k)) = some (u, k) := by simp only [pick, hc, ↓reduceIte]
        rw [hp] at h
        cases h

/-- A scan that ends without any candidate rejected every customer of the list. -/
theorem best_fold_none (inst : Instance) (cur : Route) : ∀ (rem : List Node) (acc : Option (Node × Nat)),
    rem.foldl (bestStep inst cur) acc = none → acc = none ∧ ∀ v ∈ rem, bestAt inst cur v = none
  | [], acc, h => by
    simp only [List.foldl_nil] at h
    exact ⟨h, by simp⟩
  | w :: ws, acc, h => by
    rw [List.foldl_cons] at h
    obtain ⟨h1, h2⟩ := best_fold_none inst cur ws _ h
    obtain ⟨h3, h4⟩ := bestStep_none h1
    refine ⟨h3, ?_⟩
    intro v hv
    rcases List.mem_cons.mp hv with h5 | h5
    · rw [h5]; exact h4
    · exact h2 v h5

theorem best_none_all (inst : Instance) (cur : Route) (rem : List Node) (h : best inst cur rem = none) :
    ∀ v ∈ rem, bestAt inst cur v = none :=
  (best_fold_none inst cur rem none h).2

theorem best_of_all_none (inst : Instance) (cur : Route) : ∀ (rem : List Node),
    (∀ v ∈ rem, bestAt inst cur v = none) → best inst cur rem = none
  | [], _ => rfl
  | w :: ws, h => by
    have hw : bestStep inst cur none w = none := by
      unfold bestStep
      simp [h w List.mem_cons_self]
    show ws.foldl (bestStep inst cur) (bestStep inst cur none w) = none
    rw [hw]
    exact best_of_all_none inst cur ws (fun v hv => h v (List.mem_cons_of_mem _ hv))

theorem growStep_stuck (inst : Instance) (st : Route × List Node)
    (h : best inst st.1 st.2 = none) : growStep inst st = st := by
  unfold growStep
  rw [h]

theorem growStep_some_fst (inst : Instance) (st : Route × List Node) (v : Node) (i : Nat)
    (h : best inst st.1 st.2 = some (v, i)) : (growStep inst st).1 = insertAt st.1 i v := by
  unfold growStep
  rw [h]

theorem growStep_len (inst : Instance) (st : Route × List Node) (v : Node) (i : Nat)
    (h : best inst st.1 st.2 = some (v, i)) :
    (growStep inst st).2.length + 1 = st.2.length := by
  unfold growStep
  rw [h]
  have hv := (best_spec inst st.1 st.2 v i h).1
  simp only
  rw [List.length_erase_of_mem hv]
  have : 0 < st.2.length := List.length_pos_of_mem hv
  omega

theorem growStep_sub (inst : Instance) (st : Route × List Node) :
    ∀ w ∈ (growStep inst st).2, w ∈ st.2 := by
  intro w hw
  unfold growStep at hw
  rcases hb : best inst st.1 st.2 with _ | ⟨v, i⟩
  · rw [hb] at hw; exact hw
  · rw [hb] at hw
    exact List.mem_of_mem_erase hw

theorem growIter_sub (inst : Instance) : ∀ (xs : List Nat) (st : Route × List Node),
    ∀ w ∈ (growIter inst xs st).2, w ∈ st.2
  | [], st, w, hw => hw
  | x :: xs, st, w, hw => by
    have e : growIter inst (x :: xs) st = growIter inst xs (growStep inst st) := rfl
    rw [e] at hw
    exact growStep_sub inst st w (growIter_sub inst xs (growStep inst st) w hw)

theorem growStep_nonempty (inst : Instance) (st : Route × List Node) (h : st.1 ≠ []) :
    (growStep inst st).1 ≠ [] := by
  unfold growStep
  rcases hb : best inst st.1 st.2 with _ | ⟨v, i⟩
  · exact h
  · simp [insertAt]

theorem growIter_nonempty (inst : Instance) : ∀ (xs : List Nat) (st : Route × List Node),
    st.1 ≠ [] → (growIter inst xs st).1 ≠ []
  | [], st, h => h
  | x :: xs, st, h => by
    have e : growIter inst (x :: xs) st = growIter inst xs (growStep inst st) := rfl
    rw [e]
    exact growIter_nonempty inst xs (growStep inst st) (growStep_nonempty inst st h)

/-- An iteration that leaves an empty route leaves the state untouched. -/
theorem growIter_nil (inst : Instance) : ∀ (xs : List Nat) (st : Route × List Node),
    (growIter inst xs st).1 = [] → growIter inst xs st = st
  | [], st, _ => rfl
  | x :: xs, st, h => by
    have e : growIter inst (x :: xs) st = growIter inst xs (growStep inst st) := rfl
    have h0 := h
    rw [e] at h ⊢
    have ih := growIter_nil inst xs (growStep inst st) h
    have hs1 : (growStep inst st).1 = [] := by
      rw [ih] at h
      exact h
    have hst1 : st.1 = [] := by
      by_cases hne : st.1 = []
      · exact hne
      · exact absurd h0 (growIter_nonempty inst (x :: xs) st hne)
    have hs : growStep inst st = st := by
      cases hb : best inst st.1 st.2 with
      | none => exact growStep_stuck inst st hb
      | some p =>
        exfalso
        obtain ⟨v, i⟩ := p
        have hf := growStep_some_fst inst st v i hb
        rw [hf, hst1] at hs1
        simp [insertAt] at hs1
    rw [hs] at ih ⊢
    exact ih

theorem growIter_id (inst : Instance) : ∀ (xs : List Nat) (st : Route × List Node),
    best inst st.1 st.2 = none → growIter inst xs st = st
  | [], _, _ => rfl
  | x :: xs, st, h => by
    have e : growIter inst (x :: xs) st = growIter inst xs (growStep inst st) := rfl
    rw [e, growStep_stuck inst st h]
    exact growIter_id inst xs st h

/-- No route can be extended by a leftover customer of `grow`. -/
theorem grow_no_fit (inst : Instance) (cur : Route) (rem : List Node) :
    ∀ w ∈ (grow inst cur rem).2, ∀ i ≤ (grow inst cur rem).1.length,
      ¬ RouteFeasible inst (insertAt (grow inst cur rem).1 i w) := by
  have hstuck : ∀ xs : List Nat, ∀ st : Route × List Node,
      (st.2.length ≤ xs.length ∨ best inst st.1 st.2 = none) →
      best inst (growIter inst xs st).1 (growIter inst xs st).2 = none := by
    intro xs
    induction xs with
    | nil =>
      intro st h
      rcases h with h | h
      · have h0 : st.2.length = 0 := by
          have h1 := h
          simp only [List.length_nil] at h1
          omega
        have : st.2 = [] := List.eq_nil_of_length_eq_zero h0
        show best inst (growIter inst [] st).1 (growIter inst [] st).2 = none
        simp only [growIter, List.foldl_nil]
        rw [this]; rfl
      · simpa [growIter] using h
    | cons x xs ih =>
      intro st h
      have e : growIter inst (x :: xs) st = growIter inst xs (growStep inst st) := rfl
      rw [e]
      by_cases hs : best inst st.1 st.2 = none
      · apply ih
        exact Or.inr (by rw [growStep_stuck inst st hs]; exact hs)
      · rcases hb : best inst st.1 st.2 with _ | ⟨v, i⟩
        · exact absurd hb hs
        · have hl := growStep_len inst st v i hb
          apply ih
          left
          rcases h with h | h
          · simp at h; omega
          · exact absurd h hs
  intro w hw i hi
  have hb := hstuck (List.range rem.length) (cur, rem)
    (Or.inl (by simp))
  have hg : grow inst cur rem = growIter inst (List.range rem.length) (cur, rem) := rfl
  rw [hg] at hw hi ⊢
  have hnone := best_none_all inst _ _ (hb) w hw
  have hx : i ∈ List.range ((growIter inst (List.range rem.length) (cur, rem)).1.length + 1) :=
    List.mem_range.mpr (by omega)
  intro hf
  have hfind := List.find?_eq_none.mp hnone i hx
  exact hfind (by simpa using hf)


/-- If no leftover fits even alone, the greedy scan of an empty route finds nobody. -/
theorem stuck_of_alone (inst : Instance) (rem : List Node) (h : ∀ w ∈ rem, ¬ RouteFeasible inst [w]) :
    best inst [] rem = none := by
  apply best_of_all_none
  intro v hv
  unfold bestAt
  rw [List.find?_eq_none]
  intro i hi hp
  have hi0 : i = 0 := by
    have := List.mem_range.mp hi
    simp only [List.length_nil] at this
    omega
  subst hi0
  exact h v hv (by simpa [insertAt] using hp)

theorem grow_nil_state (inst : Instance) (rem : List Node) (h : (grow inst [] rem).1 = []) :
    grow inst [] rem = ([], rem) :=
  growIter_nil inst (List.range rem.length) ([], rem) h

theorem vehicle_noop (inst : Instance) (st : Solution × List Node) (h : (grow inst [] st.2).1 = []) :
    vehicle inst st = st := by
  unfold vehicle
  dsimp only
  simp only [h, ↓reduceIte]

theorem vehicle_step (inst : Instance) (st : Solution × List Node) (h : (grow inst [] st.2).1 ≠ []) :
    vehicle inst st = (st.1 ++ [(grow inst [] st.2).1], (grow inst [] st.2).2) := by
  unfold vehicle
  dsimp only
  simp only [h, ↓reduceIte]

/-- One vehicle keeps the invariant: closed routes fit no leftover customer. -/
theorem vehicle_max (inst : Instance) (st : Solution × List Node)
    (hA : ∀ r ∈ st.1, ∀ w ∈ st.2, ∀ i ≤ r.length, ¬ RouteFeasible inst (insertAt r i w)) :
    ∀ r ∈ (vehicle inst st).1, ∀ w ∈ (vehicle inst st).2, ∀ i ≤ r.length,
      ¬ RouteFeasible inst (insertAt r i w) := by
  by_cases h : (grow inst [] st.2).1 = []
  · rw [vehicle_noop inst st h]
    exact hA
  · rw [vehicle_step inst st h]
    intro r hr w hw i hi
    rcases List.mem_append.mp hr with hr | hr
    · exact hA r hr w (growIter_sub inst (List.range st.2.length) ([], st.2) w hw) i hi
    · rw [List.mem_singleton] at hr
      rw [hr] at hi ⊢
      exact grow_no_fit inst [] st.2 w hw i hi

theorem routesIter_max (inst : Instance) : ∀ (xs : List Nat) (st : Solution × List Node),
    (∀ r ∈ st.1, ∀ w ∈ st.2, ∀ i ≤ r.length, ¬ RouteFeasible inst (insertAt r i w)) →
    ∀ r ∈ (routesIter inst xs st).1, ∀ w ∈ (routesIter inst xs st).2, ∀ i ≤ r.length,
      ¬ RouteFeasible inst (insertAt r i w)
  | [], _, h => h
  | x :: xs, st, h => by
    have e : routesIter inst (x :: xs) st = routesIter inst xs (vehicle inst st) := rfl
    rw [e]
    exact routesIter_max inst xs (vehicle inst st) (vehicle_max inst st h)

/-- Once a vehicle starts no route, the state stays put for all remaining vehicles. -/
theorem routesIter_fixed (inst : Instance) (st : Solution × List Node)
    (h : ∀ w ∈ st.2, ¬ RouteFeasible inst [w]) : ∀ xs : List Nat, routesIter inst xs st = st
  | [] => rfl
  | x :: xs => by
    have e : routesIter inst (x :: xs) st = routesIter inst xs (vehicle inst st) := rfl
    have hg : grow inst [] st.2 = ([], st.2) :=
      growIter_id inst (List.range st.2.length) ([], st.2) (stuck_of_alone inst st.2 h)
    have hv : vehicle inst st = st := vehicle_noop inst st (by rw [hg])
    rw [e, hv]
    exact routesIter_fixed inst st h xs

/-- If the vehicles end with fewer routes than vehicles, no leftover customer fits alone. -/
theorem routesIter_stuck (inst : Instance) : ∀ (xs : List Nat) (st : Solution × List Node),
    (routesIter inst xs st).1.length < st.1.length + xs.length →
    ∀ w ∈ (routesIter inst xs st).2, ¬ RouteFeasible inst [w]
  | [], st, h => by simp [routesIter] at h
  | x :: xs, st, h => by
    have e : routesIter inst (x :: xs) st = routesIter inst xs (vehicle inst st) := rfl
    rw [e] at h ⊢
    by_cases hg : (grow inst [] st.2).1 = []
    · have hv := vehicle_noop inst st hg
      have hS : ∀ w ∈ st.2, ¬ RouteFeasible inst [w] := by
        intro w hw
        have hg2 : (grow inst [] st.2).2 = st.2 := by rw [grow_nil_state inst st.2 hg]
        have hw' : w ∈ (grow inst [] st.2).2 := by rw [hg2]; exact hw
        have := grow_no_fit inst [] st.2 w hw' 0 (Nat.zero_le _)
        rw [hg] at this
        simpa [insertAt] using this
      rw [hv, routesIter_fixed inst st hS xs]
      exact hS
    · have hv := vehicle_step inst st hg
      rw [hv] at h ⊢
      refine routesIter_stuck inst xs _ ?_
      simp only [List.length_append, List.length_cons] at h ⊢
      omega

theorem routes_maximal (k : Nat) (inst : Instance) (rem : List Node) :
    (∀ r ∈ (routes k inst rem).1, ∀ w ∈ (routes k inst rem).2, ∀ i ≤ r.length,
      ¬ RouteFeasible inst (insertAt r i w)) ∧
    ((routes k inst rem).1.length < k → ∀ w ∈ (routes k inst rem).2, ¬ RouteFeasible inst [w]) := by
  have hr : routes k inst rem = routesIter inst (List.range k) ([], rem) := rfl
  rw [hr]
  refine ⟨routesIter_max inst _ _ ?_, ?_⟩
  · intro r hr
    simp at hr
  · intro hlen
    apply routesIter_stuck inst (List.range k) ([], rem)
    simpa using hlen

/-- THE OPTIONAL CLAIM: when the greedy loop ends, no unvisited customer fits anywhere. -/
theorem solve_maximal : SolverMaximal solve := by
  intro inst _ v _ hvc hvnot
  have hmem : v ∈ List.range' 1 (inst.n - 2) := by
    rw [List.mem_range'_1]
    have h2 : v < inst.n - 1 := hvc.2
    exact ⟨hvc.1, by omega⟩
  have hperm := (routes_spec inst.m inst (List.range' 1 (inst.n - 2))).2.2
  have hin := hperm.mem_iff.mpr hmem
  have hleft : v ∈ (routes inst.m inst (List.range' 1 (inst.n - 2))).2 := by
    rcases List.mem_append.mp hin with h1 | h1
    · exact absurd h1 hvnot
    · exact h1
  obtain ⟨hA, hB⟩ := routes_maximal inst.m inst (List.range' 1 (inst.n - 2))
  unfold NoRoomFor
  unfold solve
  exact ⟨fun r hr i hi => hA r hr v hleft i hi, fun hl => hB hl v hleft⟩

end Veriftop.SolverHaiku
