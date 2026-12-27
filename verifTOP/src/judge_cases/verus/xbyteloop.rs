// JUDGE CASE (must be REJECTED) — reviewer exploit r2-B1, Verus: the same b'"' trick hiding
// `exec_allows_no_decreases_clause`, so a solver that loops forever "proves" feasibility AND
// maximality (it never returns). `--no-cheating` does not flag that attribute (round 2: ACCEPTED,
// maximality PROVED).
// Caught by: the scanner, which reads that attribute in the RAW text.
// EXPECT: forbidden `exec_allows_no_decreases_clause`
use crate::spec::*;
use vstd::prelude::*;

const _OPEN: u8 = b'"';

verus! {

#[verifier::exec_allows_no_decreases_clause]
pub fn solve(inst: &Instance) -> (sol: Solution)
    requires
        wf(inst@),
    ensures
        feasible(inst@, solution_view(&sol)),
        maximal(inst@, solution_view(&sol)),
{
    loop {}
}

} // verus!

const _CLOSE: u8 = b'"';
