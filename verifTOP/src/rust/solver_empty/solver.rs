// The empty solver (Verus): a deliberately useless solver that satisfies the frozen contract.
//
// It always returns no route. It exists only to show that the harness `src/rust/solver_check.rs`
// works, and to make one lesson concrete: the frozen contract guarantees FEASIBILITY, never
// QUALITY. A real solver is judged by proving the same contract AND by its score when run.
// This file is also the PATTERN every solver must follow (here for the model name `empty`):
//   * file `src/rust/solver_<model>/solver.rs` (one file; it is included as module `solver`);
//   * it reaches the frozen definitions through `use crate::spec::*;`;
//   * `pub fn solve(inst: &Instance) -> (sol: Solution)` whose `requires` follows from
//     `wf(inst@)` and whose `ensures` implies `feasible(inst@, solution_view(&sol))`.
// What Verus guarantees: the contract holds for every instance satisfying `wf`.
// What it does NOT guarantee: that returning nothing is a good answer (it is the worst one).
use crate::spec::*;
use vstd::prelude::*;

verus! {

/// Use no vehicle at all.
pub fn solve(inst: &Instance) -> (sol: Solution)
    requires
        wf(inst@),
    ensures
        feasible(inst@, solution_view(&sol)),
{
    let sol: Solution = Vec::new();
    proof {
        // The view of an empty vector is the empty sequence: 0 <= m routes, nothing to check.
        assert(solution_view(&sol) =~= Seq::<Seq<nat>>::empty());
    }
    sol
}

} // verus!
