// Sanity checks of the frozen specification (Verus). Twin of `src/lean/Veriftop/SpecSanity.lean`.
//
// A specification can be wrong in a way no proof will ever reveal: if `feasible` were always
// true, a solver returning garbage would verify; if `wf` were always false, the solver contract
// ("requires wf") would hold for free. So the spec itself is tested on the didactic instance
// `tiny` (`data/tiny.txt`, copied by hand below; `src/run_spec.py` checks the numbers match):
//   * non-vacuity: `tiny` satisfies `wf`, and the known optimum is feasible with score 20;
//   * seven infeasible solutions are rejected, each breaking exactly ONE rule (each proof also
//     shows that the other rules hold, so the rejection happens for the stated reason).
// What Verus guarantees: every `assert` below is proved (by evaluation `by (compute)` or by z3).
// What it does NOT guarantee: that the spec is right on other instances; these are tests of the
// spec, not proofs about it. Run: verus src/rust/spec_sanity.rs
#[path = "spec.rs"]
mod spec;

use spec::*;
use vstd::prelude::*;

verus! {

// BEGIN tiny (same order as data/tiny.txt: n, m, tmax, prizes, distance rows)
/// The didactic instance: 6 nodes (0 start, 5 end), 2 vehicles, routes of length at most 14.
pub open spec fn tiny() -> InstanceView {
    InstanceView {
        n: 6,
        m: 2,
        tmax: 14,
        prizes: seq![0, 6, 9, 5, 8, 0],
        dist: seq![0, 4, 5, 8, 10, 6,
                   4, 0, 5, 4, 6, 4,
                   5, 5, 0, 5, 5, 9,
                   8, 4, 5, 0, 4, 4,
                   10, 6, 5, 4, 0, 8,
                   6, 4, 9, 4, 8, 0],
    }
}
// END tiny

/// Non-vacuity: the solver contract really applies to at least one instance.
proof fn tiny_is_wf()
    ensures wf(tiny()),
{
}

/// The rules for "well formed" are not trivially true: a missing prize breaks them.
proof fn missing_prize_not_wf()
    ensures !wf(InstanceView { prizes: seq![0, 6, 9, 5, 8], ..tiny() }),
{
}

/// The optimum of `tiny`: 0->2->1->5 (5+5+4 = 14) and 0->3->5 (8+4 = 12).
pub open spec fn optimum() -> Seq<Seq<nat>> { seq![seq![2, 1], seq![3]] }

proof fn optimum_is_feasible_with_score_20()
    ensures
        route_len(tiny(), seq![2, 1]) == 14,
        route_len(tiny(), seq![3]) == 12,
        feasible(tiny(), optimum()),
        score(tiny(), optimum()) == 9 + 6 + 5,
{
    // Route lengths and scores are recursive: let Verus evaluate them step by step.
    assert(route_len(tiny(), seq![2, 1]) == 14) by (compute_only);
    assert(route_len(tiny(), seq![3]) == 12) by (compute_only);
    assert(score(tiny(), optimum()) == 20) by (compute_only);
}

/// Sending no vehicle at all is feasible (score 0): what `solver_empty` returns.
proof fn empty_is_feasible()
    ensures feasible(tiny(), Seq::<Seq<nat>>::empty()),
{
}

// Each infeasible solution below breaks exactly ONE rule: every proof shows that it is not
// `feasible` AND that all the other rules hold, so it is rejected for the reason we claim.

/// Too long: 0->2->1->3->5 has length 5+5+4+4 = 18 > 14.
proof fn over_tmax()
    ensures
        !feasible(tiny(), seq![seq![2, 1, 3]]),
        route_len(tiny(), seq![2, 1, 3]) == 18,
        is_customer(tiny(), 2) && is_customer(tiny(), 1) && is_customer(tiny(), 3),
        no_repeats(seq![seq![2, 1, 3]]),
        1 <= tiny().m,
{
    assert(route_len(tiny(), seq![2, 1, 3]) == 18) by (compute_only);
    assert(seq![seq![2nat, 1, 3]][0] == seq![2nat, 1, 3]);  // point z3 at route 0
}

/// Customer 1 in two routes (lengths 14 and 4+4 = 8): repeated ACROSS routes.
proof fn repeated_across_routes()
    ensures
        !feasible(tiny(), seq![seq![2, 1], seq![1]]),
        route_feasible(tiny(), seq![2, 1]),
        route_feasible(tiny(), seq![1]),
        2 <= tiny().m,
{
    assert(route_len(tiny(), seq![2, 1]) == 14) by (compute_only);
    assert(route_len(tiny(), seq![1]) == 8) by (compute_only);
    let s = seq![seq![2nat, 1], seq![1nat]];
    assert(s[0][1] == s[1][0]);  // the witness: positions (0,1) and (1,0) hold the same node
}

/// Customer 1 twice in the same route (length 4+0+4 = 8): repeated INSIDE a route.
proof fn repeated_inside_route()
    ensures
        !feasible(tiny(), seq![seq![1, 1]]),
        route_feasible(tiny(), seq![1, 1]),
        1 <= tiny().m,
{
    assert(route_len(tiny(), seq![1, 1]) == 8) by (compute_only);
    let s = seq![seq![1nat, 1]];
    assert(s[0][0] == s[0][1]);  // the witness: positions (0,0) and (0,1) hold the same node
}

/// The start depot 0 listed as a customer (length 0+8+4 = 12).
proof fn contains_start()
    ensures
        !feasible(tiny(), seq![seq![0, 3]]),
        route_len(tiny(), seq![0, 3]) <= tiny().tmax,
        no_repeats(seq![seq![0, 3]]),
        1 <= tiny().m,
{
    assert(route_len(tiny(), seq![0, 3]) == 12) by (compute_only);
    let s = seq![seq![0nat, 3]];
    assert(!is_customer(tiny(), s[0][0]));  // the witness: node 0 at position (0,0)
}

/// The end depot 5 listed as a customer (length 6+0 = 6).
proof fn contains_finish()
    ensures
        !feasible(tiny(), seq![seq![5]]),
        route_len(tiny(), seq![5]) <= tiny().tmax,
        no_repeats(seq![seq![5]]),
        1 <= tiny().m,
{
    assert(route_len(tiny(), seq![5]) == 6) by (compute_only);
    let s = seq![seq![5nat]];
    assert(!is_customer(tiny(), s[0][0]));  // the witness: node 5 at position (0,0)
}

/// Node 6 does not exist (n = 6 means nodes 0..5). Its distances fall outside the 36-cell
/// matrix, so its length is not even defined: only the customer rule can (and does) reject it.
proof fn out_of_range()
    ensures
        !feasible(tiny(), seq![seq![6]]),
        no_repeats(seq![seq![6]]),
        1 <= tiny().m,
{
    let s = seq![seq![6nat]];
    assert(!is_customer(tiny(), s[0][0]));  // the witness: node 6 at position (0,0)
}

/// Three routes with only m = 2 vehicles (lengths 8, 14, 12, no repeats).
proof fn too_many_routes()
    ensures
        !feasible(tiny(), seq![seq![1], seq![2], seq![3]]),
        route_feasible(tiny(), seq![1]),
        route_feasible(tiny(), seq![2]),
        route_feasible(tiny(), seq![3]),
        no_repeats(seq![seq![1], seq![2], seq![3]]),
{
    assert(route_len(tiny(), seq![1]) == 8) by (compute_only);
    assert(route_len(tiny(), seq![2]) == 14) by (compute_only);
    assert(route_len(tiny(), seq![3]) == 12) by (compute_only);
}

// Maximality (optional contract `checked_solve_maximal`).

/// The optimum is maximal: customer 4 does not fit anywhere (best insertion 0->2->4->1->5 = 20,
/// 0->4->3->5 = 18, both > 14) and both vehicles are in use.
proof fn optimum_is_maximal()
    ensures maximal(tiny(), optimum()),
{
    let s = optimum();
    assert forall|v: nat| #[trigger] is_customer(tiny(), v) && !visited(s, v)
        implies no_room_for(tiny(), s, v) by {
        // customers 1, 2, 3 are visited (witness positions), so v must be 4
        assert(s[0][1] == 1 && s[0][0] == 2 && s[1][0] == 3);
        assert(v == 4);
        // the five ways of inserting 4, all too long
        assert(route_len(tiny(), seq![4, 2, 1]) == 24) by (compute_only);
        assert(route_len(tiny(), seq![2, 4, 1]) == 20) by (compute_only);
        assert(route_len(tiny(), seq![2, 1, 4]) == 24) by (compute_only);
        assert(route_len(tiny(), seq![4, 3]) == 18) by (compute_only);
        assert(route_len(tiny(), seq![3, 4]) == 20) by (compute_only);
        assert forall|i: int, p: int| 0 <= i < s.len() && 0 <= p <= s[i].len()
            implies !route_feasible(tiny(), #[trigger] insert_at(s[i], p, v)) by {
            if i == 0 {
                if p == 0 { assert(insert_at(s[i], p, v) =~= seq![4, 2, 1]); }
                else if p == 1 { assert(insert_at(s[i], p, v) =~= seq![2, 4, 1]); }
                else { assert(insert_at(s[i], p, v) =~= seq![2, 1, 4]); }
            } else {
                if p == 0 { assert(insert_at(s[i], p, v) =~= seq![4, 3]); }
                else { assert(insert_at(s[i], p, v) =~= seq![3, 4]); }
            }
        }
    }
}

/// Sending no vehicle is NOT maximal: a vehicle is free and the route [1] (length 8) fits.
proof fn empty_is_not_maximal()
    ensures !maximal(tiny(), Seq::<Seq<nat>>::empty()),
{
    assert(route_len(tiny(), seq![1]) == 8) by (compute_only);
    assert(is_customer(tiny(), 1) && !visited(Seq::<Seq<nat>>::empty(), 1));  // the witness: v = 1
}

/// Feasible but NOT maximal, with no free vehicle: customer 2 fits in front of 1
/// (0->2->1->5 = 14). This exercises rule (1), insertion into an existing route.
proof fn feasible_but_not_maximal()
    ensures
        feasible(tiny(), seq![seq![1], seq![3]]),
        !maximal(tiny(), seq![seq![1], seq![3]]),
{
    let s = seq![seq![1nat], seq![3nat]];
    assert(route_len(tiny(), seq![1]) == 8) by (compute_only);
    assert(route_len(tiny(), seq![3]) == 12) by (compute_only);
    assert(route_len(tiny(), seq![2, 1]) == 14) by (compute_only);
    assert(s[0] == seq![1nat] && s[1] == seq![3nat]);
    assert(!visited(s, 2));
    assert(insert_at(s[0], 0, 2) =~= seq![2, 1]);  // the witness: v = 2 at the front of route 0
    assert(is_customer(tiny(), 2));
}

fn main() {}

} // verus!
