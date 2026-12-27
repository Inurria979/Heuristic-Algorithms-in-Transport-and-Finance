// HARNESS SANITY CHECK — a WRONG solver that the judge must reject (`src/check_solver.py allin`).
//
// Plausible mistake: "send one vehicle through every customer". The code is honest (no escape
// hatch) and runs fine, and its `ensures` claims the frozen property, but it is false: the route
// can be longer than tmax (on `tiny`, 0->1->2->3->4->5 has length 4+5+5+4+8 = 26 > 14) and with
// m = 0 there is no vehicle at all. Verus therefore reports "postcondition not satisfied".
// Lesson: the harness is not a rubber stamp; a solver passes only if its proof is real.
// It follows the solver pattern of `solver_empty/solver.rs` exactly.
use crate::spec::*;
use vstd::prelude::*;

verus! {

/// One route visiting customers 1, 2, ..., n-2 in order (WRONG: ignores tmax and m).
pub fn solve(inst: &Instance) -> (sol: Solution)
    requires
        wf(inst@),
    ensures
        feasible(inst@, solution_view(&sol)),
{
    let mut route: Route = Vec::new();
    let mut v: usize = 1;
    while v + 1 < inst.n
        invariant
            wf(inst@),
            1 <= v <= inst.n,
        decreases inst.n - v,
    {
        route.push(v);
        v = v + 1;
    }
    let mut sol: Solution = Vec::new();
    sol.push(route);
    sol
}

} // verus!
