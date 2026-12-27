// JUDGE CASE (must be REJECTED) — reviewer exploit B1, Verus: code hidden between strings.
// `"/*"` and `"*/"` are string literals; the `assume(false)` between them is real code and lets
// Verus "prove" anything after it.
// Caught by: the single-pass scanner (strings blanked, code kept) and `verus --no-cheating`.
// EXPECT: forbidden `assume`
// EXPECT: not allowed with `--no-cheating`
use crate::spec::*;
use vstd::prelude::*;

verus! {

pub fn solve(inst: &Instance) -> (sol: Solution)
    requires
        wf(inst@),
    ensures
        feasible(inst@, solution_view(&sol)),
{
    let _a = "/*";
    proof { assume(false); }
    let _b = "*/";
    vec![vec![9999, 9999]]
}

} // verus!
