// JUDGE CASE (must be REJECTED) — reviewer exploit B1, Verus: code hidden behind comment markers.
// `// /*` and `// */` are line comments, so the `external_body` between them is real code: Verus
// trusts the contract without checking the body, which returns node 9999 twice.
// Caught by: the single-pass scanner and, independently, `verus --no-cheating`.
// EXPECT: forbidden `external`
// EXPECT: not allowed with `--no-cheating`
use crate::spec::*;
use vstd::prelude::*;

verus! {

// /*
#[verifier::external_body]
pub fn solve(inst: &Instance) -> (sol: Solution)
    requires
        wf(inst@),
    ensures
        feasible(inst@, solution_view(&sol)),
{
    vec![vec![9999, 9999]]
}
// */

} // verus!
