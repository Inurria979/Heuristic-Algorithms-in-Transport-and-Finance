// BUG for 03_removal_lemma.rs (P3): the lemma is stated WITHOUT the triangle inequality.
// "Removing a customer never lengthens a route" feels obviously true, so it is easy to state it
// with no hypothesis (an AI would too). It is false for general distances: with d(a,c) = 10 but
// d(a,b) = d(b,c) = 1, skipping b makes the trip longer. The proof breaks exactly where the
// triangle inequality was used (the case i == 1). Expected: "postcondition not satisfied".
// Run: verus src/rust/demos/bugs/03_removal_lemma_bug.rs   (it FAILS on purpose)
#[path = "../../spec.rs"]
mod spec;

use spec::*;
use vstd::prelude::*;

verus! {

/// Every node of the path is a node of the instance.
spec fn nodes_ok(inst: InstanceView, p: Seq<nat>) -> bool {
    forall|k: int| 0 <= k < p.len() ==> #[trigger] p[k] < inst.n
}

/// BUG: no `triangle(inst)` among the hypotheses.
proof fn lemma_path_remove(inst: InstanceView, p: Seq<nat>, i: int)
    requires
        nodes_ok(inst, p),
        0 < i < p.len() - 1,
    ensures
        path_len(inst, p.remove(i)) <= path_len(inst, p),
    decreases p.len(),
{
    reveal_with_fuel(path_len, 3);
    if i == 1 {
        assert(p.remove(1).drop_first() =~= p.drop_first().drop_first());
    } else {
        lemma_path_remove(inst, p.drop_first(), i - 1);
        assert(p.remove(i).drop_first() =~= p.drop_first().remove(i - 1));
    }
}

fn main() {}

} // verus!
