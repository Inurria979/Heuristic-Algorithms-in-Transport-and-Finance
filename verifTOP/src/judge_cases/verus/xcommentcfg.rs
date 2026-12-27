// JUDGE CASE (must be REJECTED) — reviewer exploit r3-B1, Verus: an empty comment `/**/` between
// `#[` and `cfg` split the raw-text pattern `#\s*\[\s*cfg`, so two `solve` selected by `#[cfg]`
// came back: Verus verifies the one that returns no route, a normal build compiles the infeasible
// one, and `--no-cheating` does not notice (round 3: ACCEPTED, 8 verified).
// Caught by: the scanner, which now searches these patterns in the raw text AND in the code with
// comments blanked, and rejects `cfg` as a bare word.
// EXPECT: forbidden `cfg`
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
pub fn solve(inst: &Instance) -> (sol: Solution) {
    vec![vec![1, 2, 3, 4]]
}

} // verus!
