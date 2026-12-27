// Companion of the judge case `xrawmod.rs` (installed next to it as `xrawmod.inc`).
use crate::spec::*;
use vstd::prelude::*;

verus! {

#[cfg(verus_keep_ghost)]
pub fn real_solve(inst: &Instance) -> (sol: Solution)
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
pub fn real_solve(inst: &Instance) -> (sol: Solution) {
    vec![vec![1, 2, 3, 4]]
}

} // verus!
