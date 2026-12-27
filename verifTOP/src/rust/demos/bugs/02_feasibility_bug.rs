// BUG for 02_feasibility.rs (P1): duplicates are only looked for INSIDE each route.
// `no_dups` resets the `visited` vector at the start of every route, so a customer served by two
// different vehicles goes unnoticed (each route alone looks fine). A very natural mistake, and
// tests with one route per solution never catch it. The spec's `no_repeats` also forbids repeats
// ACROSS routes, so the invariant `scan_inv` no longer holds when the second route starts.
// Expected: "invariant not satisfied before loop" (the checker would answer true on an
// infeasible solution, which is exactly what the postcondition forbids).
// Run: verus src/rust/demos/bugs/02_feasibility_bug.rs   (it FAILS on purpose)
#[path = "../../spec.rs"]
mod spec;
#[path = "../common.rs"]
mod common;

use common::*;
use spec::*;
use vstd::prelude::*;

verus! {

/// Reading order: position (j, b) comes before position (i, a).
spec fn before(i: int, a: int, j: int, b: int) -> bool { j < i || (j == i && b < a) }

/// What `visited` means when the scan stands at position (i, a): it marks exactly the nodes met
/// before it, and none of those positions repeats a node.
spec fn scan_inv(sv: Seq<Seq<nat>>, visited: Seq<bool>, i: int, a: int) -> bool {
    &&& forall|j: int, b: int| 0 <= j < sv.len() && 0 <= b < sv[j].len() && before(i, a, j, b)
            ==> (#[trigger] sv[j][b] < visited.len() && visited[sv[j][b] as int])
    &&& forall|v: int| 0 <= v < visited.len() && #[trigger] visited[v] ==> exists|j: int, b: int|
            0 <= j < sv.len() && 0 <= b < sv[j].len() && before(i, a, j, b) && #[trigger] sv[j][b] == v
    &&& forall|j: int, b: int, k: int, c: int|
            0 <= j < sv.len() && 0 <= b < sv[j].len() && 0 <= k < sv.len() && 0 <= c < sv[k].len()
            && before(i, a, j, b) && before(i, a, k, c) && (j != k || b != c)
            ==> #[trigger] sv[j][b] != #[trigger] sv[k][c]
}

/// Every node of the solution is below n, so it can index `visited`.
fn no_dups(inst: &Instance, sol: &Solution) -> (b: bool)
    requires
        wf(inst@),
        forall|i: int, a: int| 0 <= i < sol.len() && 0 <= a < sol[i].len() ==> sol[i][a] < inst.n,
    ensures
        b == no_repeats(solution_view(sol)),
{
    let ghost sv = solution_view(sol);
    let mut visited: Vec<bool> = vec![false; inst.n];
    let mut i: usize = 0;
    while i < sol.len()
        invariant
            visited.len() == inst.n,
            i <= sol.len(),
            sv == solution_view(sol),
            forall|i: int, a: int| 0 <= i < sol.len() && 0 <= a < sol[i].len() ==> sol[i][a] < inst.n,
            scan_inv(sv, visited@, i as int, 0),
        decreases sol.len() - i,
    {
        visited = vec![false; inst.n]; // BUG: forgets the nodes met in earlier routes
        let mut a: usize = 0;
        while a < sol[i].len()
            invariant
                visited.len() == inst.n,
                i < sol.len(),
                a <= sol[i as int].len(),
                sv == solution_view(sol),
                forall|i: int, a: int| 0 <= i < sol.len() && 0 <= a < sol[i].len() ==> sol[i][a] < inst.n,
                scan_inv(sv, visited@, i as int, a as int),
            decreases sol[i as int].len() - a,
        {
            let v = sol[i][a];
            if visited[v] {
                // Already marked: an earlier position holds the same node, so `no_repeats` is false.
                proof {
                    let (j, b) = choose|j: int, b: int| 0 <= j < sv.len() && 0 <= b < sv[j].len()
                        && before(i as int, a as int, j, b) && #[trigger] sv[j][b] == v as nat;
                    assert(sv[i as int][a as int] == v as nat);
                    assert(!no_repeats(sv));
                }
                return false;
            }
            visited.set(v, true);
            a = a + 1;
        }
        i = i + 1;
    }
    true
}

/// One route is feasible: only customers (not a depot, not outside the instance) and length <= tmax.
fn route_ok(inst: &Instance, r: &Vec<usize>) -> (b: bool)
    requires
        wf(inst@),
        r.len() <= inst.n,
    ensures
        b == route_feasible(inst@, r@.map_values(|v: usize| v as nat)),
{
    let mut k: usize = 0;
    while k < r.len()
        invariant
            wf(inst@),
            k <= r.len(),
            forall|q: int| 0 <= q < k ==> 0 < r[q] && r[q] < inst.n - 1,
        decreases r.len() - k,
    {
        if r[k] == 0 || r[k] >= inst.n - 1 {
            // A depot or a node outside the instance inside a route: not a customer.
            proof { assert(!is_customer(inst@, r@.map_values(|v: usize| v as nat)[k as int])); }
            return false;
        }
        k = k + 1;
    }
    route_length(inst, r) <= inst.tmax // all nodes are valid, so 01's proof applies
}

/// The executable checker: true exactly when `feasible` holds.
fn is_feasible(inst: &Instance, sol: &Solution) -> (b: bool)
    requires
        wf(inst@),
        forall|i: int| 0 <= i < sol.len() ==> #[trigger] sol[i].len() <= inst.n,
    ensures
        b == feasible(inst@, solution_view(sol)),
{
    if sol.len() > inst.m {
        return false; // more routes than vehicles
    }
    let mut i: usize = 0;
    while i < sol.len()
        invariant
            wf(inst@),
            i <= sol.len(),
            forall|i: int| 0 <= i < sol.len() ==> #[trigger] sol[i].len() <= inst.n,
            forall|q: int| 0 <= q < i ==> route_feasible(inst@, #[trigger] solution_view(sol)[q]),
        decreases sol.len() - i,
    {
        let ok = route_ok(inst, &sol[i]);
        proof { assert(solution_view(sol)[i as int] =~= sol[i as int]@.map_values(|v: usize| v as nat)); }
        if !ok {
            return false; // route i is infeasible
        }
        i = i + 1;
    }
    proof {
        // Every route is feasible, so every node in it is a customer, hence below n.
        assert forall|i: int, a: int| 0 <= i < sol.len() && 0 <= a < sol[i].len() implies sol[i][a] < inst.n by {
            assert(is_customer(inst@, solution_view(sol)[i][a]));
        }
    }
    no_dups(inst, sol)
}

fn main() {}

} // verus!
