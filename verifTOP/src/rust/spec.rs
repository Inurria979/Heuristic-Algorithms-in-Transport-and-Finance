// FROZEN SPECIFICATION of the Team Orienteering Problem (TOP) — Verus version.
//
// Twin of `src/lean/Veriftop/Spec.lean`: the same definitions, written as Verus `spec fn`s.
// A `spec fn` is pure mathematics (it is never compiled or run); executable code (`fn`) is
// proved to agree with it. This file says WHAT a correct answer is, not HOW to find one.
// Property: the definition behind P1–P6 of the plan (feasibility, length, score).
// What Verus guarantees: a solver that passes the frozen harness (`solver_check.rs`) returns a
// feasible solution on EVERY input satisfying `wf`, not only on tested ones (z3 proves it).
// What it does NOT guarantee: that these definitions are the TOP you have in mind (only a human
// review can say that) or solution quality. (Termination is checked: Verus demands a `decreases`
// clause on every loop and recursive function.) Trusted base: Verus, z3, rustc and this file.
// Two layers: the executable `Instance` (machine integers, `Vec`) that solvers read, and its
// mathematical view `InstanceView` (natural numbers, `Seq`) on which every rule is stated.
// This file is hashed (`src/frozen_spec.sha256`): any change is detected by `src/check_spec.py`.
use vstd::prelude::*;

verus! {

/// Largest instance a solver must handle (keeps machine arithmetic far from overflow).
pub const MAX_N: usize = 1000;
/// Largest distance and largest prize (so a route length or a score fits easily in a `u64`).
pub const MAX_VALUE: u64 = 1_000_000;

/// A TOP instance as the solver receives it. Node 0 is the start depot, node n-1 the end depot.
pub struct Instance {
    pub n: usize,          // number of nodes; customers are 1 .. n-2
    pub m: usize,          // number of vehicles (maximum number of routes)
    pub tmax: u64,         // maximum length of each route
    pub prizes: Vec<u64>,  // prizes[v] = prize of node v
    pub dist: Vec<u64>,    // distance matrix stored row by row: dist[i * n + j] = distance i -> j
}

/// A route lists only the CUSTOMERS a vehicle visits, in order (depots are added by `tour`).
pub type Route = Vec<usize>;
/// A solution is a list of routes, one per vehicle used.
pub type Solution = Vec<Route>;

/// The same instance seen as mathematics: every number is a natural number (`nat`, no overflow).
pub struct InstanceView {
    pub n: nat,
    pub m: nat,
    pub tmax: nat,
    pub prizes: Seq<nat>,
    pub dist: Seq<nat>,
}

/// `inst@` is the mathematical view of an executable instance (each field converted to `nat`).
impl View for Instance {
    type V = InstanceView;

    open spec fn view(&self) -> InstanceView {
        InstanceView {
            n: self.n as nat,
            m: self.m as nat,
            tmax: self.tmax as nat,
            prizes: self.prizes@.map_values(|p: u64| p as nat),
            dist: self.dist@.map_values(|d: u64| d as nat),
        }
    }
}

/// Mathematical view of a solution: a sequence of routes, each a sequence of nodes (`nat`).
pub open spec fn solution_view(sol: &Solution) -> Seq<Seq<nat>> {
    sol@.map_values(|r: Route| r@.map_values(|v: usize| v as nat))
}

/// The start depot.
pub open spec fn start(inst: InstanceView) -> nat { 0 }

/// The end depot (last node).
pub open spec fn finish(inst: InstanceView) -> nat { (inst.n - 1) as nat }

/// Distance from i to j (cell i*n+j of the flat matrix; meaningless outside it, ruled out by `wf`).
pub open spec fn dist_of(inst: InstanceView, i: nat, j: nat) -> nat {
    inst.dist[(i * inst.n + j) as int]
}

/// Prize of node v.
pub open spec fn prize_of(inst: InstanceView, v: nat) -> nat { inst.prizes[v as int] }

/// The instance has the right shape: at least the two depots, one prize per node, an n×n matrix.
/// Nothing else is assumed (no symmetry, no triangle inequality). Unlike Lean, Verus also needs
/// size bounds, because the solver computes with machine integers that could overflow.
pub open spec fn wf(inst: InstanceView) -> bool {
    &&& 2 <= inst.n <= MAX_N
    &&& inst.prizes.len() == inst.n
    &&& inst.dist.len() == inst.n * inst.n
    &&& forall|v: int| 0 <= v < inst.prizes.len() ==> inst.prizes[v] <= MAX_VALUE
    &&& forall|k: int| 0 <= k < inst.dist.len() ==> inst.dist[k] <= MAX_VALUE
}

/// v is a customer: a real node that is neither the start nor the end depot.
pub open spec fn is_customer(inst: InstanceView, v: nat) -> bool { 0 < v < inst.n - 1 }

/// The full path driven by a vehicle: start depot, its customers, end depot.
pub open spec fn tour(inst: InstanceView, r: Seq<nat>) -> Seq<nat> {
    seq![start(inst)] + r + seq![finish(inst)]
}

/// Length of a path: the sum of the distances between consecutive nodes.
pub open spec fn path_len(inst: InstanceView, p: Seq<nat>) -> nat
    decreases p.len(),
{
    if p.len() < 2 { 0 } else { dist_of(inst, p[0], p[1]) + path_len(inst, p.drop_first()) }
}

/// Length of a route = length of its tour (so the legs from and to the depots count).
pub open spec fn route_len(inst: InstanceView, r: Seq<nat>) -> nat { path_len(inst, tour(inst, r)) }

/// A route is feasible if it visits only customers and its length does not exceed tmax.
pub open spec fn route_feasible(inst: InstanceView, r: Seq<nat>) -> bool {
    &&& forall|k: int| 0 <= k < r.len() ==> is_customer(inst, #[trigger] r[k])
    &&& route_len(inst, r) <= inst.tmax
}

/// No customer is visited twice: two different positions (route i, place a) and (route j,
/// place b) never hold the same node. This forbids repeats inside a route (i == j) AND across
/// routes (i != j). Lean says the same with `sol.flatten.Nodup`.
pub open spec fn no_repeats(sol: Seq<Seq<nat>>) -> bool {
    forall|i: int, a: int, j: int, b: int|
        0 <= i < sol.len() && 0 <= j < sol.len() && 0 <= a < sol[i].len() && 0 <= b < sol[j].len()
        && (i != j || a != b) ==> #[trigger] sol[i][a] != #[trigger] sol[j][b]
}

/// A solution is feasible if (1) it uses at most m vehicles, (2) every route is feasible and
/// (3) no customer is visited twice.
pub open spec fn feasible(inst: InstanceView, sol: Seq<Seq<nat>>) -> bool {
    &&& sol.len() <= inst.m
    &&& forall|i: int| 0 <= i < sol.len() ==> route_feasible(inst, #[trigger] sol[i])
    &&& no_repeats(sol)
}

/// Prize collected by one route.
pub open spec fn route_score(inst: InstanceView, r: Seq<nat>) -> nat
    decreases r.len(),
{
    if r.len() == 0 { 0 } else { prize_of(inst, r[0]) + route_score(inst, r.drop_first()) }
}

/// Score of a solution = total prize collected (meaningful for feasible solutions).
pub open spec fn score(inst: InstanceView, sol: Seq<Seq<nat>>) -> nat
    decreases sol.len(),
{
    if sol.len() == 0 { 0 } else { route_score(inst, sol[0]) + score(inst, sol.drop_first()) }
}

/// Route r with customer v inserted at position i (0 = first, r.len() = last).
pub open spec fn insert_at(r: Seq<nat>, i: int, v: nat) -> Seq<nat> {
    r.take(i) + seq![v] + r.skip(i)
}

/// Some route of the solution visits v.
pub open spec fn visited(sol: Seq<Seq<nat>>, v: nat) -> bool {
    exists|i: int, a: int| 0 <= i < sol.len() && 0 <= a < sol[i].len() && #[trigger] sol[i][a] == v
}

/// Customer v does not fit into sol: (1) inserting it at any position of any route makes that
/// route infeasible, and (2) if a vehicle is still unused, the route [v] alone is infeasible.
pub open spec fn no_room_for(inst: InstanceView, sol: Seq<Seq<nat>>, v: nat) -> bool {
    &&& forall|i: int, p: int| 0 <= i < sol.len() && 0 <= p <= sol[i].len()
            ==> !route_feasible(inst, #[trigger] insert_at(sol[i], p, v))
    &&& sol.len() < inst.m ==> !route_feasible(inst, seq![v])
}

/// A solution is maximal if no unvisited customer fits.
pub open spec fn maximal(inst: InstanceView, sol: Seq<Seq<nat>>) -> bool {
    forall|v: nat| #[trigger] is_customer(inst, v) && !visited(sol, v) ==> no_room_for(inst, sol, v)
}

// THE FROZEN SOLVER THEOREMS are contracts of functions in the harnesses:
//   mandatory, `checked_solve` in `src/rust/solver_check.rs`:
//     fn solve(inst: &Instance) -> (sol: Solution)
//         requires wf(inst@)
//         ensures  feasible(inst@, solution_view(&sol))
//   optional, `checked_solve_maximal` in `src/rust/solver_check_maximal.rs`: the same plus
//         ensures  maximal(inst@, solution_view(&sol))
// Neither says anything about the score: the solver that returns no route satisfies the first.

} // verus!
