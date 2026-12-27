/-
# Greedy insertion heuristic for the TOP (Lean 4)

Algorithm: repeatedly inserts an unvisited customer either into an existing route at some
position or as a new single-customer route (when fewer than `m` vehicles are used), choosing
the feasible placement that maximises `(prize, -delta_length)` until no unvisited customer fits.

What Lean guarantees: `solve_correct` and `solve_maximal` are checked by the Lean kernel for
EVERY well-formed instance (using only standard axioms).
What it does NOT guarantee: optimality (a maximal greedy solution can score below the optimum).
-/
import Veriftop.Spec

namespace Veriftop.SolverHydrogen
open Veriftop

/-- A feasible insertion candidate evaluated by the greedy criterion (`isNew` = new route). -/
structure Cand where
  isNew : Bool
  rIdx : Nat
  pos : Nat
  v : Node
  prize : Nat
  newLen : Nat
  oldLen : Nat
  deriving Repr

/-- Replace route `k` in `sol` with `r'` (identity if `k` is out of bounds). -/
def setRoute : Solution → Nat → Route → Solution
  | [], _, _ => []
  | _ :: rs, 0, r' => r' :: rs
  | r :: rs, k + 1, r' => r :: setRoute rs k r'

/-- Apply a candidate insertion or new-route placement to `sol`. -/
def applyCand (sol : Solution) (c : Cand) : Solution :=
  if c.isNew then sol ++ [[c.v]]
  else match sol[c.rIdx]? with
    | none => sol
    | some r => setRoute sol c.rIdx (insertAt r c.pos c.v)

/-- Return true iff candidate `a` beats `b` by `(higher prize, smaller length delta)`. -/
def isBetter (a b : Cand) : Bool :=
  if a.prize != b.prize then a.prize > b.prize
  else a.newLen + b.oldLen < b.newLen + a.oldLen

/-- Merge an optional new candidate into the running best candidate. -/
def pickBest (best : Option Cand) (cand : Cand) : Option Cand :=
  match best with
  | none => some cand
  | some b => if isBetter cand b then some cand else some b

/-- List all unvisited customer nodes of `inst` not yet in `sol.flatten`. -/
def unvisited (inst : Instance) (sol : Solution) : List Node :=
  (List.range inst.n).filter (fun v => decide (0 < v ∧ v < inst.n - 1 ∧ v ∉ sol.flatten))

/-- Check all positions `0 .. r.length` (listed in `ps`) for inserting `v` into route `r`. -/
def searchPositions (inst : Instance) (rIdx : Nat) (r : Route) (oldLen : Nat) (v : Node)
    (best : Option Cand) : List Nat → Option Cand
  | [] => best
  | pos :: ps =>
    let newLen := routeLen inst (insertAt r pos v)
    let best' :=
      if newLen ≤ inst.tmax then
        pickBest best ⟨false, rIdx, pos, v, prizeOf inst v, newLen, oldLen⟩
      else best
    searchPositions inst rIdx r oldLen v best' ps

/-- Check all routes in `rs` (starting at index `rIdx`) for inserting `v`. -/
def searchRoutes (inst : Instance) (v : Node) (best : Option Cand) (rIdx : Nat) :
    List Route → Option Cand
  | [] => best
  | r :: rs =>
    let oldLen := routeLen inst r
    let best' := searchPositions inst rIdx r oldLen v best (List.range (r.length + 1))
    searchRoutes inst v best' (rIdx + 1) rs

/-- Check all unvisited customers in `vs` against existing routes and (if free) a new route. -/
def searchCustomers (inst : Instance) (sol : Solution) (best : Option Cand) :
    List Node → Option Cand
  | [] => best
  | v :: vs =>
    let best1 := searchRoutes inst v best 0 sol
    let best2 :=
      if sol.length < inst.m then
        let newLen := routeLen inst [v]
        if newLen ≤ inst.tmax then
          pickBest best1 ⟨true, 0, 0, v, prizeOf inst v, newLen, 0⟩
        else best1
      else best1
    searchCustomers inst sol best2 vs

/-- Greedy loop bounded by `fuel` remaining steps. -/
def greedyLoop (inst : Instance) (sol : Solution) : Nat → Solution
  | 0 => sol
  | fuel + 1 =>
    match searchCustomers inst sol none (unvisited inst sol) with
    | none => sol
    | some c => greedyLoop inst (applyCand sol c) fuel

/-- Greedy insertion heuristic for the TOP. -/
def solve (inst : Instance) : Solution :=
  greedyLoop inst [] inst.n

/-! ## Proof helpers -/

theorem setRoute_length (sol : Solution) (k : Nat) (r' : Route) :
    (setRoute sol k r').length = sol.length := by
  induction sol generalizing k with
  | nil => simp [setRoute]
  | cons r rs ih =>
    cases k with
    | zero => simp [setRoute]
    | succ k' => simp [setRoute, ih]

theorem mem_setRoute {sol : Solution} {k : Nat} {r' x : Route}
    (hx : x ∈ setRoute sol k r') : x = r' ∨ x ∈ sol := by
  induction sol generalizing k with
  | nil => simp [setRoute] at hx
  | cons r rs ih =>
    cases k with
    | zero =>
      simp [setRoute] at hx
      rcases hx with rfl | hmem
      · exact Or.inl rfl
      · exact Or.inr (List.mem_cons_of_mem r hmem)
    | succ k' =>
      simp [setRoute] at hx
      rcases hx with rfl | hmem
      · exact Or.inr List.mem_cons_self
      · rcases ih hmem with rfl | hrs
        · exact Or.inl rfl
        · exact Or.inr (List.mem_cons_of_mem r hrs)

theorem mem_insertAt {r : Route} {pos : Nat} {v x : Node}
    (hx : x ∈ insertAt r pos v) : x = v ∨ x ∈ r := by
  simp only [insertAt, List.mem_append, List.mem_cons] at hx
  rcases hx with htake | rfl | hdrop
  · exact Or.inr (List.mem_of_mem_take htake)
  · exact Or.inl rfl
  · exact Or.inr (List.mem_of_mem_drop hdrop)

theorem setRoute_split (sol : Solution) (k pos : Nat) (v : Node) (r : Route)
    (h : sol[k]? = some r) :
    ∃ a b, (setRoute sol k (insertAt r pos v)).flatten = a ++ v :: b ∧ a ++ b = sol.flatten := by
  induction sol generalizing k with
  | nil => simp at h
  | cons r0 rs ih =>
    cases k with
    | zero =>
      simp at h
      subst h
      refine ⟨r0.take pos, r0.drop pos ++ rs.flatten, ?_, ?_⟩
      · simp [setRoute, insertAt, List.flatten_cons, List.append_assoc]
      · simp [List.flatten_cons, ← List.append_assoc, List.take_append_drop]
    | succ k' =>
      simp at h
      rcases ih k' h with ⟨a', b', hflat, happ⟩
      refine ⟨r0 ++ a', b', ?_, ?_⟩
      · simp [setRoute, List.flatten_cons, hflat, List.append_assoc]
      · simp only [List.flatten_cons]
        rw [List.append_assoc, happ]

theorem nodup_insert_middle {α : Type} {a b : List α} {x : α}
    (hnd : (a ++ b).Nodup) (hx : x ∉ a ++ b) :
    (a ++ x :: b).Nodup := by
  rw [List.nodup_append] at hnd ⊢
  rcases hnd with ⟨ha, hb, hdisj⟩
  refine ⟨ha, ?_, ?_⟩
  · exact List.nodup_cons.mpr ⟨fun hxb => hx (List.mem_append_right a hxb), hb⟩
  · intro y hy z hyxb h_eq
    subst h_eq
    simp only [List.mem_cons] at hyxb
    rcases hyxb with rfl | hyb
    · exact hx (List.mem_append_left b hy)
    · exact hdisj y hy y hyb rfl

theorem filter_length_le {α : Type} (l : List α) (p q : α → Bool)
    (hsub : ∀ x, q x = true → p x = true) :
    (l.filter q).length ≤ (l.filter p).length := by
  induction l with
  | nil => simp
  | cons a as ih =>
    simp only [List.filter_cons]
    cases hqa : q a <;> cases hpa : p a <;> simp
    · exact ih
    · exact Nat.le_succ_of_le ih
    · have := hsub a hqa; rw [this] at hpa; contradiction
    · exact ih

theorem filter_length_lt {α : Type} (l : List α) (p q : α → Bool) (v : α)
    (hsub : ∀ x, q x = true → p x = true)
    (hv_mem : v ∈ l) (hpv : p v = true) (hqv : q v = false) :
    (l.filter q).length < (l.filter p).length := by
  induction l with
  | nil => simp at hv_mem
  | cons a as ih =>
    simp only [List.mem_cons] at hv_mem
    simp only [List.filter_cons]
    rcases hv_mem with rfl | hvas
    · rw [hpv, hqv]; simp
      exact Nat.lt_succ_of_le (filter_length_le as p q hsub)
    · have ih' := ih hvas
      cases hqa : q a <;> cases hpa : p a <;> simp
      · exact ih'
      · exact Nat.lt_succ_of_lt ih'
      · have := hsub a hqa; rw [this] at hpa; contradiction
      · exact ih'

/-- Predicate stating that a candidate `c` is a valid feasible move on `sol`. -/
def ValidCand (inst : Instance) (sol : Solution) (c : Cand) : Prop :=
  IsCustomer inst c.v ∧ c.v ∉ sol.flatten ∧
    if c.isNew then sol.length < inst.m ∧ RouteFeasible inst [c.v]
    else ∃ r, sol[c.rIdx]? = some r ∧ c.pos ≤ r.length ∧
      RouteFeasible inst (insertAt r c.pos c.v)

theorem pickBest_valid {inst : Instance} {sol : Solution} {best : Option Cand} {cand : Cand}
    (hb : ∀ b, best = some b → ValidCand inst sol b)
    (hc : ValidCand inst sol cand) :
    ∀ x, pickBest best cand = some x → ValidCand inst sol x := by
  intro x hx
  cases best with
  | none =>
    simp [pickBest] at hx
    subst hx
    exact hc
  | some b =>
    simp [pickBest] at hx
    split at hx <;> simp at hx <;> subst hx
    · exact hc
    · exact hb b rfl

theorem searchPositions_spec (inst : Instance) (sol : Solution) (rIdx : Nat) (r : Route)
    (oldLen : Nat) (v : Node) (best : Option Cand) (ps : List Nat)
    (hr : sol[rIdx]? = some r)
    (hrcust : ∀ x ∈ r, IsCustomer inst x)
    (hvcust : IsCustomer inst v)
    (hvnot : v ∉ sol.flatten)
    (hps : ∀ p ∈ ps, p ≤ r.length)
    (hb : ∀ b, best = some b → ValidCand inst sol b) :
    (∀ x, searchPositions inst rIdx r oldLen v best ps = some x → ValidCand inst sol x) ∧
    (searchPositions inst rIdx r oldLen v best ps = none →
      best = none ∧ ∀ p ∈ ps, ¬ RouteFeasible inst (insertAt r p v)) := by
  induction ps generalizing best with
  | nil =>
    simp only [searchPositions]
    exact ⟨hb, fun h => ⟨h, fun p hp => by simp at hp⟩⟩
  | cons p ps ih =>
    simp only [searchPositions]
    have hp_le : p ≤ r.length := hps p List.mem_cons_self
    have hps' : ∀ q ∈ ps, q ≤ r.length := fun q hq => hps q (List.mem_cons_of_mem p hq)
    by_cases hlen : routeLen inst (insertAt r p v) ≤ inst.tmax
    · have hfeas : RouteFeasible inst (insertAt r p v) := by
        refine ⟨fun x hx => ?_, hlen⟩
        rcases mem_insertAt hx with rfl | hxr
        · exact hvcust
        · exact hrcust x hxr
      have hvalid : ValidCand inst sol ⟨false, rIdx, p, v, prizeOf inst v,
          routeLen inst (insertAt r p v), oldLen⟩ := by
        refine ⟨hvcust, hvnot, r, hr, hp_le, hfeas⟩
      have hb' := pickBest_valid hb hvalid
      have ih_res := ih (pickBest best ⟨false, rIdx, p, v, prizeOf inst v,
          routeLen inst (insertAt r p v), oldLen⟩) hps' hb'
      simp only [hlen, ↓reduceIte]
      refine ⟨ih_res.1, fun hnone => ?_⟩
      have ⟨hpb, _⟩ := ih_res.2 hnone
      cases best <;> simp [pickBest] at hpb
      split at hpb <;> simp at hpb
    · simp only [hlen, ↓reduceIte]
      have ih_res := ih best hps' hb
      refine ⟨ih_res.1, fun hnone => ?_⟩
      rcases ih_res.2 hnone with ⟨hbnone, hrest⟩
      refine ⟨hbnone, fun q hq => ?_⟩
      simp only [List.mem_cons] at hq
      rcases hq with rfl | hqps
      · intro hrf
        exact hlen hrf.2
      · exact hrest q hqps

theorem searchRoutes_spec (inst : Instance) (sol : Solution) (v : Node) (best : Option Cand)
    (rIdx : Nat) (rs : List Route)
    (hsuf : ∀ k r, rs[k]? = some r → sol[rIdx + k]? = some r)
    (hrfeas : ∀ r ∈ rs, RouteFeasible inst r)
    (hvcust : IsCustomer inst v)
    (hvnot : v ∉ sol.flatten)
    (hb : ∀ b, best = some b → ValidCand inst sol b) :
    (∀ x, searchRoutes inst v best rIdx rs = some x → ValidCand inst sol x) ∧
    (searchRoutes inst v best rIdx rs = none →
      best = none ∧ ∀ r ∈ rs, ∀ p ≤ r.length, ¬ RouteFeasible inst (insertAt r p v)) := by
  induction rs generalizing best rIdx with
  | nil =>
    simp only [searchRoutes]
    exact ⟨hb, fun h => ⟨h, fun r hr => by simp at hr⟩⟩
  | cons r rs ih =>
    simp only [searchRoutes]
    have hsol_r : sol[rIdx]? = some r := by
      have := hsuf 0 r (by simp)
      simpa using this
    have hrcust : ∀ x ∈ r, IsCustomer inst x := (hrfeas r List.mem_cons_self).1
    have hps : ∀ p ∈ List.range (r.length + 1), p ≤ r.length := by
      intro p hp
      rw [List.mem_range] at hp
      omega
    have sp := searchPositions_spec inst sol rIdx r (routeLen inst r) v best
      (List.range (r.length + 1)) hsol_r hrcust hvcust hvnot hps hb
    have hsuf' : ∀ k r', rs[k]? = some r' → sol[(rIdx + 1) + k]? = some r' := by
      intro k r' hk
      have h1 := hsuf (k + 1) r' (by simpa using hk)
      have hidx : rIdx + (k + 1) = rIdx + 1 + k := by omega
      rwa [← hidx]
    have hrfeas' : ∀ r' ∈ rs, RouteFeasible inst r' :=
      fun r' hr' => hrfeas r' (List.mem_cons_of_mem r hr')
    have ih_res := ih (searchPositions inst rIdx r (routeLen inst r) v best (List.range (r.length + 1)))
      (rIdx + 1) hsuf' hrfeas' sp.1
    refine ⟨ih_res.1, fun hnone => ?_⟩
    rcases ih_res.2 hnone with ⟨hsp_none, hrest⟩
    rcases sp.2 hsp_none with ⟨hb_none, hpos_none⟩
    refine ⟨hb_none, fun r' hr' p hp => ?_⟩
    simp only [List.mem_cons] at hr'
    rcases hr' with rfl | hr'rs
    · exact hpos_none p (List.mem_range.mpr (Nat.lt_succ_of_le hp))
    · exact hrest r' hr'rs p hp

theorem searchCustomers_spec (inst : Instance) (sol : Solution) (best : Option Cand)
    (vs : List Node)
    (hsolfeas : ∀ r ∈ sol, RouteFeasible inst r)
    (hvs : ∀ v ∈ vs, IsCustomer inst v ∧ v ∉ sol.flatten)
    (hb : ∀ b, best = some b → ValidCand inst sol b) :
    (∀ x, searchCustomers inst sol best vs = some x → ValidCand inst sol x) ∧
    (searchCustomers inst sol best vs = none →
      best = none ∧ ∀ v ∈ vs, NoRoomFor inst sol v) := by
  induction vs generalizing best with
  | nil =>
    simp only [searchCustomers]
    exact ⟨hb, fun h => ⟨h, fun v hv => by simp at hv⟩⟩
  | cons v vs ih =>
    simp only [searchCustomers]
    have ⟨hvcust, hvnot⟩ := hvs v List.mem_cons_self
    have hsuf : ∀ k r, sol[k]? = some r → sol[0 + k]? = some r := by
      intro k r hk; simpa using hk
    have sr := searchRoutes_spec inst sol v best 0 sol hsuf hsolfeas hvcust hvnot hb
    have hbest2_valid : ∀ b, (if sol.length < inst.m then
        if routeLen inst [v] ≤ inst.tmax then
          pickBest (searchRoutes inst v best 0 sol)
            ⟨true, 0, 0, v, prizeOf inst v, routeLen inst [v], 0⟩
        else searchRoutes inst v best 0 sol
      else searchRoutes inst v best 0 sol) = some b → ValidCand inst sol b := by
      intro b h
      split at h
      · split at h
        · rename_i hm hlen
          have hrf : RouteFeasible inst [v] := by
            refine ⟨fun x hx => ?_, hlen⟩
            simp at hx; subst hx; exact hvcust
          have hvalid : ValidCand inst sol ⟨true, 0, 0, v, prizeOf inst v, routeLen inst [v], 0⟩ :=
            ⟨hvcust, hvnot, hm, hrf⟩
          exact pickBest_valid sr.1 hvalid b h
        · exact sr.1 b h
      · exact sr.1 b h
    have hvs' : ∀ w ∈ vs, IsCustomer inst w ∧ w ∉ sol.flatten :=
      fun w hw => hvs w (List.mem_cons_of_mem v hw)
    have ih_res := ih _ hvs' hbest2_valid
    refine ⟨ih_res.1, fun hnone => ?_⟩
    rcases ih_res.2 hnone with ⟨hb2_none, hrest⟩
    have h_sr_none : searchRoutes inst v best 0 sol = none := by
      by_cases hm : sol.length < inst.m
      · simp only [hm, ↓reduceIte] at hb2_none
        by_cases hlen : routeLen inst [v] ≤ inst.tmax
        · simp only [hlen, ↓reduceIte] at hb2_none
          cases hsr : searchRoutes inst v best 0 sol with
          | none => rfl
          | some b1 =>
            rw [hsr] at hb2_none
            simp [pickBest] at hb2_none
            split at hb2_none <;> simp at hb2_none
        · simp only [hlen, ↓reduceIte] at hb2_none
          exact hb2_none
      · simp only [hm, ↓reduceIte] at hb2_none
        exact hb2_none
    rcases sr.2 h_sr_none with ⟨hb_none, hroutes_none⟩
    refine ⟨hb_none, fun w hw => ?_⟩
    simp only [List.mem_cons] at hw
    rcases hw with rfl | hwvs
    · refine ⟨hroutes_none, fun hm => ?_⟩
      simp only [hm, ↓reduceIte] at hb2_none
      intro hrf
      simp only [hrf.2, ↓reduceIte] at hb2_none
      cases hsr : searchRoutes inst w best 0 sol with
      | none =>
        rw [hsr] at hb2_none
        simp [pickBest] at hb2_none
      | some b1 =>
        rw [hsr] at hb2_none
        simp [pickBest] at hb2_none
        split at hb2_none <;> simp at hb2_none
    · exact hrest w hwvs

theorem applyCand_preserves {inst : Instance} {sol : Solution} {c : Cand}
    (hfeas : Feasible inst sol)
    (hc : ValidCand inst sol c) :
    Feasible inst (applyCand sol c) ∧
    (∀ w, w ∈ (applyCand sol c).flatten ↔ w = c.v ∨ w ∈ sol.flatten) := by
  rcases hfeas with ⟨hlen, hroutes, hnodup⟩
  rcases hc with ⟨hvcust, hvnot, hact⟩
  cases hnew : c.isNew
  · simp only [hnew, Bool.false_eq_true, ↓reduceIte] at hact
    rcases hact with ⟨r, hr, hpos, hrf⟩
    simp only [applyCand, hnew, Bool.false_eq_true, ↓reduceIte, hr]
    rcases setRoute_split sol c.rIdx c.pos c.v r hr with ⟨a, b, hflat, happ⟩
    refine ⟨⟨?_, ?_, ?_⟩, ?_⟩
    · rw [setRoute_length]; exact hlen
    · intro r' hr'
      rcases mem_setRoute hr' with rfl | hr'sol
      · exact hrf
      · exact hroutes r' hr'sol
    · rw [hflat]
      apply nodup_insert_middle
      · rw [happ]; exact hnodup
      · rw [happ]; exact hvnot
    · intro w
      rw [hflat]
      simp only [List.mem_append, List.mem_cons]
      have happ_mem : w ∈ sol.flatten ↔ w ∈ a ∨ w ∈ b := by
        rw [← happ, List.mem_append]
      constructor
      · rintro (ha | rfl | hb)
        · exact Or.inr (happ_mem.mpr (Or.inl ha))
        · exact Or.inl rfl
        · exact Or.inr (happ_mem.mpr (Or.inr hb))
      · rintro (rfl | hmem)
        · exact Or.inr (Or.inl rfl)
        · rcases happ_mem.mp hmem with ha | hb
          · exact Or.inl ha
          · exact Or.inr (Or.inr hb)
  · simp only [hnew, ↓reduceIte] at hact
    rcases hact with ⟨hm, hrf⟩
    simp only [applyCand, hnew, ↓reduceIte]
    refine ⟨⟨?_, ?_, ?_⟩, ?_⟩
    · simp [List.length_append]; omega
    · intro r hr
      simp only [List.mem_append, List.mem_singleton] at hr
      rcases hr with hrsol | rfl
      · exact hroutes r hrsol
      · exact hrf
    · simp only [List.flatten_append, List.flatten_cons, List.flatten_nil, List.append_nil]
      rw [List.nodup_append]
      refine ⟨hnodup, List.nodup_cons.mpr ⟨by simp, List.nodup_nil⟩, fun y hy z hmem heq => ?_⟩
      subst heq
      simp at hmem
      subst hmem
      exact hvnot hy
    · intro w
      simp [List.flatten_append, List.flatten_cons, or_comm]

theorem unvisited_spec (inst : Instance) (sol : Solution) (v : Node) :
    v ∈ unvisited inst sol ↔ v < inst.n ∧ IsCustomer inst v ∧ v ∉ sol.flatten := by
  simp only [unvisited, List.mem_filter, List.mem_range, decide_eq_true_eq]
  constructor
  · rintro ⟨hv, h1, h2, h3⟩
    exact ⟨hv, ⟨h1, h2⟩, h3⟩
  · rintro ⟨hv, ⟨h1, h2⟩, h3⟩
    exact ⟨hv, h1, h2, h3⟩

theorem greedyLoop_spec (inst : Instance) (sol : Solution) (fuel : Nat)
    (hfeas : Feasible inst sol)
    (hle : (unvisited inst sol).length ≤ fuel) :
    Feasible inst (greedyLoop inst sol fuel) ∧ Maximal inst (greedyLoop inst sol fuel) := by
  induction fuel generalizing sol with
  | zero =>
    simp only [greedyLoop]
    refine ⟨hfeas, fun v hv hcust hvnot => ?_⟩
    have hmem : v ∈ unvisited inst sol := (unvisited_spec inst sol v).mpr ⟨hv, hcust, hvnot⟩
    have hnil : unvisited inst sol = [] := List.eq_nil_of_length_eq_zero (Nat.le_zero.mp hle)
    rw [hnil] at hmem
    simp at hmem
  | succ f ih =>
    simp only [greedyLoop]
    have hvs : ∀ v ∈ unvisited inst sol, IsCustomer inst v ∧ v ∉ sol.flatten := by
      intro v hv
      have := (unvisited_spec inst sol v).mp hv
      exact ⟨this.2.1, this.2.2⟩
    have sc := searchCustomers_spec inst sol none (unvisited inst sol) hfeas.2.1 hvs (by intro b h; simp at h)
    cases hres : searchCustomers inst sol none (unvisited inst sol) with
    | none =>
      refine ⟨hfeas, fun v hv hcust hvnot => ?_⟩
      have hmem : v ∈ unvisited inst sol := (unvisited_spec inst sol v).mpr ⟨hv, hcust, hvnot⟩
      exact (sc.2 hres).2 v hmem
    | some c =>
      have hc := sc.1 c hres
      have ⟨hfeas', hflat'⟩ := applyCand_preserves hfeas hc
      have hlt : (unvisited inst (applyCand sol c)).length < (unvisited inst sol).length := by
        let p : Node → Bool := fun w => decide (0 < w ∧ w < inst.n - 1 ∧ w ∉ sol.flatten)
        let q : Node → Bool := fun w => decide (0 < w ∧ w < inst.n - 1 ∧ w ∉ (applyCand sol c).flatten)
        change ((List.range inst.n).filter q).length < ((List.range inst.n).filter p).length
        apply filter_length_lt (List.range inst.n) p q c.v
        · intro x hqx
          simp only [q, p, decide_eq_true_eq] at hqx ⊢
          refine ⟨hqx.1, hqx.2.1, fun hxsol => hqx.2.2 ((hflat' x).mpr (Or.inr hxsol))⟩
        · rw [List.mem_range]
          exact Nat.lt_of_lt_of_le hc.1.2 (Nat.sub_le inst.n 1)
        · simp only [p, decide_eq_true_eq]
          exact ⟨hc.1.1, hc.1.2, hc.2.1⟩
        · simp only [q]
          rw [decide_eq_false]
          intro ⟨_, _, hnot⟩
          exact hnot ((hflat' c.v).mpr (Or.inl rfl))
      exact ih (applyCand sol c) hfeas' (Nat.le_of_lt_succ (Nat.lt_of_lt_of_le hlt hle))

/-- The greedy solver always produces a feasible solution. -/
theorem solve_correct : SolverCorrect solve := by
  intro inst _
  have hfeas0 : Feasible inst [] := by simp [Feasible]
  have hle0 : (unvisited inst []).length ≤ inst.n := by
    have h1 := List.length_filter_le (fun v => decide (0 < v ∧ v < inst.n - 1 ∧ v ∉ ([] : Solution).flatten)) (List.range inst.n)
    simpa [unvisited, List.length_range] using h1
  exact (greedyLoop_spec inst [] inst.n hfeas0 hle0).1

/-- The greedy solver always produces a maximal solution. -/
theorem solve_maximal : SolverMaximal solve := by
  intro inst _
  have hfeas0 : Feasible inst [] := by simp [Feasible]
  have hle0 : (unvisited inst []).length ≤ inst.n := by
    have h1 := List.length_filter_le (fun v => decide (0 < v ∧ v < inst.n - 1 ∧ v ∉ ([] : Solution).flatten)) (List.range inst.n)
    simpa [unvisited, List.length_range] using h1
  exact (greedyLoop_spec inst [] inst.n hfeas0 hle0).2

end Veriftop.SolverHydrogen
