// JUDGE CASE (must be REJECTED) — reviewer exploit r4-B2, Verus: Rust's raw identifiers
// (`r#path`, `mod r#sub;`) slipped past the scanner, which looked for `path` and `mod sub;`, and
// pulled in a second file that is not a `.rs`, so the judge never scanned it. That file (here
// `xrawmod.inc`, installed next to this one) holds a `cfg` pair: verified code returns no route,
// compiled code returns an infeasible one (round 4: ACCEPTED).
// Caught by: the scanner (raw identifiers) and the one-file rule (only `solver.rs` in the folder).
// EXPECT: forbidden `#[r#path`
// EXPECT: forbidden `mod r#sub;`
// EXPECT: (only solver.rs is allowed)
use crate::spec::*;
use vstd::prelude::*;

#[r#path = "xrawmod.inc"]
mod r#sub;

verus! {

pub fn solve(inst: &Instance) -> (sol: Solution)
    requires
        wf(inst@),
    ensures
        feasible(inst@, solution_view(&sol)),
{
    r#sub::real_solve(inst)
}

} // verus!
