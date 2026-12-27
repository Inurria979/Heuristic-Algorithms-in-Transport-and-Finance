// P2 (route length). The executable loop `route_length` computes the length of a route; Verus
// proves it equals the frozen spec's `route_len` (recursive, depot -> customers -> depot).
// Without the proof the two could differ and nobody would notice: the loop adds legs one by one
// from the front, the spec peels them off recursively. The loop INVARIANT is the heart of it:
// "after i customers, `total` is the length of the path depot -> first i customers".
// Also proved: the u64 sum never overflows (distances <= 1_000_000, routes <= n nodes).
// What Verus guarantees: for EVERY well-formed instance and every route of valid nodes, the
// result is exactly `route_len`. What it does NOT guarantee: that `route_len` is the right
// definition of "length" (that is the frozen spec, reviewed by humans), nor speed.
// Trusted base: Verus, z3, rustc and the spec. Run: verus src/rust/demos/01_route_length.rs
#[path = "../spec.rs"]
mod spec;
#[path = "common.rs"]
mod common;

use common::*;
use spec::*;
use vstd::prelude::*;

verus! {

/// Length of the route depot -> r[0] -> ... -> r[last] -> depot, computed leg by leg.
fn route_length(inst: &Instance, r: &Vec<usize>) -> (len: u64)
    requires
        wf(inst@),
        r.len() <= inst.n,
        forall|k: int| 0 <= k < r.len() ==> r[k] < inst.n,
    ensures
        len as nat == route_len(inst@, r@.map_values(|v: usize| v as nat)),
{
    let ghost rv: Seq<nat> = r@.map_values(|v: usize| v as nat);
    let mut total: u64 = 0;
    let mut prev: usize = 0; // the vehicle starts at the start depot
    let mut i: usize = 0;
    while i < r.len()
        invariant
            wf(inst@),
            r.len() <= inst.n,
            forall|k: int| 0 <= k < r.len() ==> r[k] < inst.n,
            rv == r@.map_values(|v: usize| v as nat),
            i <= r.len(),
            prev < inst.n,
            // `prev` is the last node of the path driven so far...
            prev as nat == (seq![0nat] + rv.take(i as int)).last(),
            // ...and `total` is exactly the spec length of that path.
            total as nat == path_len(inst@, seq![0nat] + rv.take(i as int)),
            total <= 1_000_000 * i, // no overflow
        decreases r.len() - i,
    {
        let d = dist(inst, prev, r[i]);
        proof {
            let path = seq![0nat] + rv.take(i as int);
            lemma_path_len_push(inst@, path, r[i as int] as nat);
            assert(seq![0nat] + rv.take(i as int + 1) =~= path.push(r[i as int] as nat));
        }
        total = total + d;
        prev = r[i];
        i = i + 1;
    }
    // Last leg: from the last customer to the end depot (node n-1).
    let d = dist(inst, prev, inst.n - 1);
    proof {
        let path = seq![0nat] + rv.take(i as int);
        lemma_path_len_push(inst@, path, (inst.n - 1) as nat);
        assert(rv.take(i as int) =~= rv);
        assert(tour(inst@, rv) =~= path.push((inst.n - 1) as nat));
    }
    total + d
}

fn main() {}

} // verus!
