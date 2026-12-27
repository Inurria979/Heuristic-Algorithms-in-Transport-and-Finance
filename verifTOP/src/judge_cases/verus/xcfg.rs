// JUDGE CASE (must be REJECTED) — reviewer exploit I1, Verus: two versions of `solve` selected by
// `#[cfg]`. Verus verifies the one marked `verus_keep_ghost` (returns no route); a normal Rust
// build compiles the other one (an infeasible route). Verus itself does NOT notice: the verified
// code is not the code that runs. Only the scanner, which forbids `cfg`, catches it.
// EXPECT: forbidden `cfg`
use crate::spec::*;
use vstd::prelude::*;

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
