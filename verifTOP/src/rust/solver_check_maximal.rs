// FROZEN HARNESS (OPTIONAL PART): does the Verus solver also prove maximality?
//
// Same mechanism as `solver_check.rs` (the judge rewrites only the two `#[path = ...]` lines), but
// the contract adds `maximal`: no unvisited customer still fits in the returned solution. A
// solver proves it by putting `maximal(inst@, solution_view(&sol))` in the `ensures` of its own
// `solve`. If this file does not verify, the judge reports "maximality not proved" but does NOT
// reject the solver: feasibility (`solver_check.rs`) is the only mandatory claim.
// What passing guarantees: on every well-formed instance, the answer is feasible and maximal.
// What it does NOT guarantee: optimality (a maximal solution can still score far below the best).
#[path = "spec.rs"]
mod spec;
#[path = "solver_empty/solver.rs"]
mod solver;

use spec::*;
use vstd::prelude::*;

verus! {

/// The optional frozen solver theorem: feasible AND maximal.
fn checked_solve_maximal(inst: &Instance) -> (sol: Solution)
    requires
        wf(inst@),
    ensures
        feasible(inst@, solution_view(&sol)),
        maximal(inst@, solution_view(&sol)),
{
    solver::solve(inst)
}

fn main() {}

} // verus!
