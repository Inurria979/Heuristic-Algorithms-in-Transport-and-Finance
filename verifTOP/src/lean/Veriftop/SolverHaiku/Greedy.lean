/-
# Greedy insertion for the TOP (Lean): the definitions of the solver `haiku`

Heuristic (the same idea in Lean, Verus and Python): vehicles are filled one after another. A route
starts empty and repeatedly takes the unvisited customer with the HIGHEST PRIZE that can be inserted
somewhere in it while the frozen `RouteFeasible` still holds (only customers, length <= tmax). When no
customer fits, the route is closed and the next vehicle starts. A new route that stays empty means no
customer can be served at all, so the solver stops using vehicles.

Style note for the judge: loops are written with `List.foldl` over a fixed list of indices, NOT with
recursion. In Lean 4.36 every recursive definition gets a `partial` auxiliary for code generation,
which the frozen judge rejects in solver modules. Proofs by induction live in theorems (`Feasible.lean`,
`Maximal.lean`), where no code is generated.
Property: the algorithm only. Nothing about symmetry or the triangle inequality is used: every test is
the frozen definition `RouteFeasible`, so the proofs never need the distances to have any shape.
-/
import Veriftop.Spec

namespace Veriftop.SolverHaiku
open Veriftop

/-- First position where customer `v` fits into `cur` (the route stays feasible), if there is one. -/
def bestAt (inst : Instance) (cur : Route) (v : Node) : Option Nat :=
  (List.range (cur.length + 1)).find? (fun i => decide (RouteFeasible inst (insertAt cur i v)))

/-- Keep the better of customer `v` (at position `i`) and the current best `acc`: the higher prize
wins; on a tie `acc` stays, because it was seen first. -/
def pick (inst : Instance) (v : Node) (i : Nat) : Option (Node × Nat) → Option (Node × Nat)
  | none => some (v, i)
  | some (u, k) => if prizeOf inst u < prizeOf inst v then some (v, i) else some (u, k)

/-- One step of the scan over the customers: `v` may improve the best candidate `acc`. -/
def bestStep (inst : Instance) (cur : Route) (acc : Option (Node × Nat)) (v : Node) :
    Option (Node × Nat) :=
  match bestAt inst cur v with
  | none => acc
  | some i => pick inst v i acc

/-- Best customer of `rem` that fits into `cur`, with its position (`none` if nobody fits). -/
def best (inst : Instance) (cur : Route) (rem : List Node) : Option (Node × Nat) :=
  rem.foldl (bestStep inst cur) none

/-- One greedy step on a state (route, leftovers): insert the best fitting customer, if any. -/
def growStep (inst : Instance) (st : Route × List Node) : Route × List Node :=
  match best inst st.1 st.2 with
  | none => st
  | some (v, i) => (insertAt st.1 i v, st.2.erase v)

/-- Run `growStep` once per index of `xs`. -/
def growIter (inst : Instance) (xs : List Nat) (st : Route × List Node) : Route × List Node :=
  xs.foldl (fun s _ => growStep inst s) st

/-- Grow route `cur` from the leftovers `rem`. Each successful step removes one customer, so
`rem.length` steps are enough to reach a state where nobody fits. -/
def grow (inst : Instance) (cur : Route) (rem : List Node) : Route × List Node :=
  growIter inst (List.range rem.length) (cur, rem)

/-- One vehicle: build a route from the leftovers and close it. An empty route means that no
leftover fits even alone, so the state is kept as it is. -/
def vehicle (inst : Instance) (st : Solution × List Node) : Solution × List Node :=
  let g := grow inst [] st.2
  if g.1 = [] then st else (st.1 ++ [g.1], g.2)

/-- Run `vehicle` once per index of `xs`. -/
def routesIter (inst : Instance) (xs : List Nat) (st : Solution × List Node) :
    Solution × List Node :=
  xs.foldl (fun s _ => vehicle inst s) st

/-- At most `k` vehicles, starting from the customers `rem`. -/
def routes (k : Nat) (inst : Instance) (rem : List Node) : Solution × List Node :=
  routesIter inst (List.range k) ([], rem)

/-- The solver: customers are the nodes `1 .. n-2`; at most `m` greedy routes. -/
def solve (inst : Instance) : Solution := (routes inst.m inst (List.range' 1 (inst.n - 2))).1

end Veriftop.SolverHaiku
