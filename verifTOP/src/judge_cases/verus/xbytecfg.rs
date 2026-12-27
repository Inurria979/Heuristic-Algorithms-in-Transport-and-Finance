// JUDGE CASE (must be REJECTED) — reviewer exploit r2-B1, Verus: the byte literal b'"' made the old
// scanner open a "string" that blanked everything up to the next quote, including two `solve`
// selected by `#[cfg]`: Verus verifies the one that returns no route, a normal build compiles the
// infeasible one, and `--no-cheating` does not notice (round 2: ACCEPTED).
// Caught by: the scanner, which now reads `cfg` in the RAW text (no literal can hide it) and also
// understands byte literals.
// EXPECT: forbidden `cfg`
use crate::spec::*;
use vstd::prelude::*;

const _OPEN: u8 = b'"';

verus! {

#[cfg(verus_keep_ghost)]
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

#[cfg(not(verus_keep_ghost))]
pub fn solve(inst: &Instance) -> (sol: Solution) {
    vec![vec![1, 2, 3, 4]]
}

} // verus!

const _CLOSE: u8 = b'"';
