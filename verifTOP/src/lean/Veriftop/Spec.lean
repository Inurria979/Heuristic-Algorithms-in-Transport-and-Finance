/-!
# FROZEN SPECIFICATION of the Team Orienteering Problem (TOP) — Lean 4 version

This file is the ONLY thing a person has to read and trust. It says WHAT a correct
answer is; it does not say HOW to find one. Solvers written later (by AIs) must prove
that their output satisfies `Feasible`; the Lean kernel checks those proofs. If this file
is wrong (too weak, too strong, or vacuous), every proof against it is worthless, so it
is kept short and tested on a concrete instance in `SpecSanity.lean`.

Property: this is the definition behind P1–P6 of the plan (feasibility, length, score).
What Lean guarantees: any theorem proved against these definitions holds for EVERY
instance, not only the ones tested. What it does NOT guarantee: that these definitions
are the TOP you have in mind (only a human review can say that) or optimality:
`SolverCorrect` (mandatory) asks for feasibility only, and `SolverMaximal` (optional) only asks
that no unvisited customer still fits.
The file is hashed (`src/frozen_spec.sha256`): any change is detected by `src/check_spec.py`.
Lean core only (no Mathlib). The twin of this file in Verus is `src/rust/spec.rs`.
-/

namespace Veriftop

/-- A node is a natural number `0 .. n-1`: node `0` is the start depot, node `n-1` the end depot. -/
abbrev Node := Nat

/-- A route lists only the CUSTOMERS a vehicle visits, in order (the depots are added by `tour`). -/
abbrev Route := List Node

/-- A solution is a list of routes, one per vehicle used (unused vehicles are simply absent). -/
abbrev Solution := List Route

/-- A TOP instance, with integer distances so that everything is exact (no floating point). -/
structure Instance where
  /-- number of nodes; customers are `1 .. n-2` -/
  n : Nat
  /-- number of vehicles (maximum number of routes) -/
  m : Nat
  /-- maximum length of each route -/
  tmax : Nat
  /-- `prizes[v]` is the prize collected when customer `v` is visited -/
  prizes : List Nat
  /-- distance matrix, one row per node: `dist[i][j]` is the distance from `i` to `j` -/
  dist : List (List Nat)
  deriving Repr

/-- The start depot. -/
def start (_inst : Instance) : Node := 0

/-- The end depot (last node). -/
def finish (inst : Instance) : Node := inst.n - 1

/-- Distance from `i` to `j` (read from the matrix; `0` outside it, which `WellFormed` rules out). -/
def distOf (inst : Instance) (i j : Node) : Nat := (inst.dist.getD i []).getD j 0

/-- Prize of node `v` (`0` outside the list, which `WellFormed` rules out). -/
def prizeOf (inst : Instance) (v : Node) : Nat := inst.prizes.getD v 0

/-- The instance has the right shape: at least the two depots, one prize per node, an n×n matrix.
    Nothing else is assumed (no symmetry, no triangle inequality): a solver must work without them. -/
def WellFormed (inst : Instance) : Prop :=
  2 ≤ inst.n ∧ inst.prizes.length = inst.n ∧ inst.dist.length = inst.n ∧
    ∀ row ∈ inst.dist, row.length = inst.n

/-- `v` is a customer: a real node that is neither the start nor the end depot. -/
def IsCustomer (inst : Instance) (v : Node) : Prop := 0 < v ∧ v < inst.n - 1

/-- The full path driven by a vehicle: start depot, its customers, end depot. -/
def tour (inst : Instance) (r : Route) : List Node := start inst :: r ++ [finish inst]

/-- Length of a path: the sum of the distances between consecutive nodes. -/
def pathLen (inst : Instance) : List Node → Nat
  | a :: b :: rest => distOf inst a b + pathLen inst (b :: rest)
  | _ => 0

/-- Length of a route = length of its tour (so the legs from and to the depots count). -/
def routeLen (inst : Instance) (r : Route) : Nat := pathLen inst (tour inst r)

/-- A route is feasible if it visits only customers and its length does not exceed `tmax`. -/
def RouteFeasible (inst : Instance) (r : Route) : Prop :=
  (∀ v ∈ r, IsCustomer inst v) ∧ routeLen inst r ≤ inst.tmax

/-- A solution is feasible if
    (1) it uses at most `m` vehicles,
    (2) every route is feasible, and
    (3) no customer is visited twice: putting all routes one after another (`flatten`) gives a
        list without duplicates, which forbids repeats inside a route AND across routes. -/
def Feasible (inst : Instance) (sol : Solution) : Prop :=
  sol.length ≤ inst.m ∧ (∀ r ∈ sol, RouteFeasible inst r) ∧ sol.flatten.Nodup

/-- Prize collected by one route. -/
def routeScore (inst : Instance) : Route → Nat
  | [] => 0
  | v :: rest => prizeOf inst v + routeScore inst rest

/-- Score of a solution = total prize collected (meaningful for feasible solutions, where no
    customer is counted twice). The TOP asks to maximise it; the frozen theorem does not. -/
def score (inst : Instance) : Solution → Nat
  | [] => 0
  | r :: rest => routeScore inst r + score inst rest

/-- THE FROZEN SOLVER THEOREM. A solver is a function from instances to solutions; it is
    correct if, for every well-formed instance, its answer is feasible. It says nothing about
    the score: the solver that always returns `[]` satisfies it (see `SolverEmpty.lean`). -/
def SolverCorrect (solve : Instance → Solution) : Prop :=
  ∀ inst : Instance, WellFormed inst → Feasible inst (solve inst)

/-- Route `r` with customer `v` inserted at position `i` (0 = first, `r.length` = last). -/
def insertAt (r : Route) (i : Nat) (v : Node) : Route := r.take i ++ v :: r.drop i

/-- Customer `v` does not fit into `sol`: (1) inserting it at any position of any route makes that
    route infeasible, and (2) if a vehicle is still unused, the route `[v]` alone is infeasible. -/
def NoRoomFor (inst : Instance) (sol : Solution) (v : Node) : Prop :=
  (∀ r ∈ sol, ∀ i ≤ r.length, ¬ RouteFeasible inst (insertAt r i v)) ∧
    (sol.length < inst.m → ¬ RouteFeasible inst [v])

/-- A solution is maximal if no unvisited customer fits. (Customers are below `n`, so "every
    customer" is written `∀ v < inst.n, IsCustomer inst v`.) -/
def Maximal (inst : Instance) (sol : Solution) : Prop :=
  ∀ v < inst.n, IsCustomer inst v → v ∉ sol.flatten → NoRoomFor inst sol v

/-- OPTIONAL FROZEN THEOREM: the solver never stops while a customer still fits. A greedy
    insertion heuristic should satisfy it; the empty solver does not. Still not optimality. -/
def SolverMaximal (solve : Instance → Solution) : Prop :=
  ∀ inst : Instance, WellFormed inst → Maximal inst (solve inst)

/-! ## Decision procedures
These instances only let Lean *compute* the answer on a concrete instance (`by decide` in
`SpecSanity.lean`); they add no meaning. `inferInstanceAs` just says "decide the formula that
the definition unfolds to", so the computation is checked by the kernel like any proof. -/

instance (inst : Instance) : Decidable (WellFormed inst) :=
  inferInstanceAs (Decidable (2 ≤ inst.n ∧ inst.prizes.length = inst.n ∧
    inst.dist.length = inst.n ∧ ∀ row ∈ inst.dist, row.length = inst.n))

instance (inst : Instance) (v : Node) : Decidable (IsCustomer inst v) :=
  inferInstanceAs (Decidable (0 < v ∧ v < inst.n - 1))

instance (inst : Instance) (r : Route) : Decidable (RouteFeasible inst r) :=
  inferInstanceAs (Decidable ((∀ v ∈ r, IsCustomer inst v) ∧ routeLen inst r ≤ inst.tmax))

instance (inst : Instance) (sol : Solution) : Decidable (Feasible inst sol) :=
  inferInstanceAs (Decidable (sol.length ≤ inst.m ∧ (∀ r ∈ sol, RouteFeasible inst r) ∧
    sol.flatten.Nodup))

instance (inst : Instance) (sol : Solution) (v : Node) : Decidable (NoRoomFor inst sol v) :=
  inferInstanceAs (Decidable ((∀ r ∈ sol, ∀ i ≤ r.length, ¬ RouteFeasible inst (insertAt r i v)) ∧
    (sol.length < inst.m → ¬ RouteFeasible inst [v])))

instance (inst : Instance) (sol : Solution) : Decidable (Maximal inst sol) :=
  inferInstanceAs (Decidable (∀ v < inst.n, IsCustomer inst v → v ∉ sol.flatten →
    NoRoomFor inst sol v))

end Veriftop
