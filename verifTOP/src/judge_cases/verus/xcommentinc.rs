// JUDGE CASE (must be REJECTED) — reviewer exploit r3-B1, Verus: the same `/**/` trick on
// `include/**/!("evil.inc")`, which pulls in a file that is not even a `.rs` (so the judge never
// lists it), compiled only outside Verus (round 3: ACCEPTED).
// Caught by: the scanner (`cfg` as a bare word; `include !` found in the code with comments blanked).
// EXPECT: forbidden `cfg`
// EXPECT: forbidden `include !`
use crate::spec::*;
use vstd::prelude::*;

verus! {

#[/**/cfg(verus_keep_ghost)]
pub fn solve(inst: &Instance) -> (sol: Solution)
    requires
        wf(inst@),
    ensures
        feasible(inst@, solution_view(&sol)),
{
    let sol: Solution = Vec::new();
    proof { assert(solution_view(&sol) =~= Seq::<Seq<nat>>::empty()); }
    sol
}

#[/**/cfg(not(verus_keep_ghost))]
include/**/!("evil.inc");

} // verus!
