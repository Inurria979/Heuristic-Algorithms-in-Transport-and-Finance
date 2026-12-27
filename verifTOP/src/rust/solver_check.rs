// FROZEN HARNESS: the check every Verus solver must pass.
//
// This file is a template. `src/check_solver.py <model>` copies it to `ignore/generated/`,
// rewriting ONLY the two `#[path = ...]` lines (so they point to `src/rust/spec.rs` and to
// `src/rust/solver_<model>/solver.rs` from the new location), then runs
// `verus --no-cheating` on the copy.
// As written, it checks the empty solver and can be verified in place:
//     verus src/rust/solver_check.rs
// The contract of `checked_solve` IS the frozen solver theorem: for every instance with
// `wf(inst@)`, the answer is feasible. It is typed here, not by the solver, so the solver cannot
// weaken it: Verus accepts this file only if the solver's own `requires` follows from `wf` and
// its own `ensures` implies `feasible` (otherwise: "precondition not satisfied" or
// "postcondition not satisfied" below).
// What passing guarantees: feasibility on EVERY well-formed instance, provided the solver uses no
// escape hatch (`assume`, `admit`, `external_body`, ...): `--no-cheating` and the scanner reject
// them.
// What it does NOT guarantee: quality of the solutions, or speed (termination IS checked: Verus
// demands a `decreases` clause on every loop, and the judge forbids switching that off).
#[path = "spec.rs"]
mod spec;
#[path = "solver_empty/solver.rs"]
mod solver;

use spec::*;
use vstd::prelude::*;

verus! {

/// The frozen solver theorem, as a contract around the solver under test.
fn checked_solve(inst: &Instance) -> (sol: Solution)
    requires
        wf(inst@),
    ensures
        feasible(inst@, solution_view(&sol)),
{
    solver::solve(inst)
}

fn main() {}

} // verus!
