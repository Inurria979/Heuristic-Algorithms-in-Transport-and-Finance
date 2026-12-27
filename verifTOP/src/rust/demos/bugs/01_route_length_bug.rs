// BUG for 01_route_length.rs (P2): the final leg to the end depot is forgotten.
// The loop adds the legs depot -> c1 -> ... -> ck but never ck -> end depot, a classic slip:
// the code looks natural and, on routes whose last customer is close to the end depot, tests
// would barely notice. The spec's `route_len` includes that leg, so Verus must reject the
// postcondition `len == route_len(...)`. Expected: "postcondition not satisfied".
// Run: verus src/rust/demos/bugs/01_route_length_bug.rs   (it FAILS on purpose)
#[path = "../../spec.rs"]
mod spec;
#[path = "../common.rs"]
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
    // (BUG: no last leg from `prev` to the end depot)
    total
}

fn main() {}

} // verus!
