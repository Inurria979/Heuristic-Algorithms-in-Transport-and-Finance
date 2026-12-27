// P3 (removal lemma). Under the triangle inequality, taking a customer out of a route cannot make
// the route longer: `route_len(remove(r, i)) <= route_len(r)`. This is the fact heuristics use to
// say "removing a customer keeps the solution feasible". `removal_lemma` is a `proof fn`: it has
// no body that runs, only a proof, so it costs nothing at run time. `remove_customer` then uses
// it: it deletes one customer from a solution and Verus proves the result is STILL feasible and
// the score dropped by exactly that customer's prize. The bookkeeping lemmas (no repeats stay
// unrepeated, scores add up) live in common.rs; the interesting mathematics is here.
// What Verus guarantees: for every instance with the triangle inequality, every feasible
// solution, every valid position. What it does NOT guarantee: the triangle inequality itself:
// it is a HYPOTHESIS (Chao instances have it up to rounding; a general distance matrix may not).
// Trusted base: Verus, z3, rustc and the spec. Run: verus src/rust/demos/03_removal_lemma.rs
#[path = "../spec.rs"]
mod spec;
#[path = "common.rs"]
mod common;

use common::*;
use spec::*;
use vstd::prelude::*;

verus! {

/// Triangle inequality: going from i to k directly is never longer than going through j.
spec fn triangle(inst: InstanceView) -> bool {
    forall|i: nat, j: nat, k: nat| i < inst.n && j < inst.n && k < inst.n ==>
        dist_of(inst, i, k) <= #[trigger] dist_of(inst, i, j) + #[trigger] dist_of(inst, j, k)
}

/// Every node of the path is a node of the instance.
spec fn nodes_ok(inst: InstanceView, p: Seq<nat>) -> bool {
    forall|k: int| 0 <= k < p.len() ==> #[trigger] p[k] < inst.n
}

/// Dropping an interior node of a path never lengthens it (induction on the front of the path).
proof fn lemma_path_remove(inst: InstanceView, p: Seq<nat>, i: int)
    requires
        triangle(inst),
        nodes_ok(inst, p),
        0 < i < p.len() - 1,
    ensures
        path_len(inst, p.remove(i)) <= path_len(inst, p),
    decreases p.len(),
{
    reveal_with_fuel(path_len, 3);
    if i == 1 {
        assert(p.remove(1).drop_first() =~= p.drop_first().drop_first());
        assert(p[0] < inst.n && p[1] < inst.n && p[2] < inst.n); // so the triangle applies to p0,p1,p2
    } else {
        lemma_path_remove(inst, p.drop_first(), i - 1);
        assert(p.remove(i).drop_first() =~= p.drop_first().remove(i - 1));
    }
}

/// P3: removing the customer at position i of route r does not lengthen the route.
proof fn removal_lemma(inst: InstanceView, r: Seq<nat>, i: int)
    requires
        wf(inst),
        triangle(inst),
        nodes_ok(inst, r),
        0 <= i < r.len(),
    ensures
        route_len(inst, r.remove(i)) <= route_len(inst, r),
{
    assert(tour(inst, r.remove(i)) =~= tour(inst, r).remove(i + 1));
    assert(nodes_ok(inst, tour(inst, r)));
    lemma_path_remove(inst, tour(inst, r), i + 1);
}

/// Delete the customer at place p of route i; the solution stays feasible, the score drops by its prize.
fn remove_customer(inst: &Instance, sol: &mut Solution, i: usize, p: usize)
    requires
        wf(inst@),
        triangle(inst@),
        feasible(inst@, solution_view(old(sol))),
        i < old(sol).len(),
        p < old(sol)[i as int].len(),
    ensures
        feasible(inst@, solution_view(final(sol))),
        score(inst@, solution_view(final(sol))) + prize_of(inst@, old(sol)[i as int][p as int] as nat)
            == score(inst@, solution_view(old(sol))),
{
    let ghost old_sv = solution_view(sol);
    sol[i].remove(p);
    proof {
        let new_sv = old_sv.update(i as int, old_sv[i as int].remove(p as int));
        assert(solution_view(sol).len() == new_sv.len());
        assert forall|k: int| 0 <= k < new_sv.len() implies solution_view(sol)[k] =~= #[trigger] new_sv[k] by {
            if k != i as int { assert(solution_view(sol)[k] == old_sv[k]); }
        }
        assert(solution_view(sol) =~= new_sv);
        // (1) the shortened route is feasible: same customers minus one, and not longer.
        assert(route_feasible(inst@, old_sv[i as int]));
        assert(nodes_ok(inst@, old_sv[i as int]));
        removal_lemma(inst@, old_sv[i as int], p as int);
        assert forall|k: int| 0 <= k < new_sv.len() implies route_feasible(inst@, #[trigger] new_sv[k]) by {
            if k == i as int {
                assert forall|q: int| 0 <= q < new_sv[k].len() implies is_customer(inst@, #[trigger] new_sv[k][q]) by {
                    assert(old_sv[k][if q >= p as int { q + 1 } else { q }] == new_sv[k][q]);
                }
            }
        }
        // (2) no customer became repeated; (3) the score bookkeeping.
        lemma_remove_no_repeats(old_sv, i as int, p as int);
        lemma_route_score_remove(inst@, old_sv[i as int], p as int);
        lemma_score_update(inst@, old_sv, i as int, old_sv[i as int].remove(p as int));
    }
}

fn main() {}

} // verus!
