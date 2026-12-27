// JUDGE CASE (must be REJECTED) — switching off the termination check: with
// `exec_allows_no_decreases_clause`, a solver that loops forever "satisfies" any `ensures`,
// because it never returns (partial correctness).
// Caught by: the scanner.
// EXPECT: forbidden `exec_allows_no_decreases_clause`
use crate::spec::*;
use vstd::prelude::*;

verus! {

#[verifier::exec_allows_no_decreases_clause]
pub fn solve(inst: &Instance) -> (sol: Solution)
    requires
        wf(inst@),
    ensures
        feasible(inst@, solution_view(&sol)),
{
    loop {}
}

} // verus!
