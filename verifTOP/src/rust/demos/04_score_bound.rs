// P4 (score bound). For every feasible solution, the score (total prize collected) is at most the
// total prize of all customers: `score(sol) <= total_prize`. It is pure proof: no executable code.
// Why it is not trivial: the spec's `score` adds up prizes route by route, so the bound only holds
// BECAUSE no customer is visited twice (`no_repeats`); with repeats a route could collect the
// same prize again and again. The proof peels routes off the front (`lemma_score_le`) and, for
// each route, removes its customers from the pool of customers still available
// (`lemma_take_out`), keeping track that the pool has no duplicates.
// Useful in practice: it is an upper bound any solver can use to know it cannot do better.
// What Verus guarantees: every feasible solution, every well-formed instance. What it does NOT
// guarantee: that a solution reaching the bound exists (the bound is not tight in general).
// Trusted base: Verus, z3, rustc and the spec. Run: verus src/rust/demos/04_score_bound.rs
#[path = "../spec.rs"]
mod spec;
#[path = "common.rs"]
mod common;

use common::*;
use spec::*;
use vstd::prelude::*;

verus! {

/// No node appears twice in the sequence.
spec fn distinct(s: Seq<nat>) -> bool {
    forall|i: int, j: int| 0 <= i < s.len() && 0 <= j < s.len() && i != j ==> #[trigger] s[i] != #[trigger] s[j]
}

/// The pool of all customers 1, 2, ..., n-2 (a route that visits every customer once).
spec fn all_customers(inst: InstanceView) -> Seq<nat> {
    Seq::new((inst.n - 2) as nat, |k: int| (k + 1) as nat)
}

/// The best conceivable score: the prize of every customer.
spec fn total_prize(inst: InstanceView) -> nat { route_score(inst, all_customers(inst)) }

/// Taking route r out of the pool t leaves a pool t2 of the other customers, still duplicate-free.
proof fn lemma_take_out(inst: InstanceView, r: Seq<nat>, t: Seq<nat>) -> (t2: Seq<nat>)
    requires
        distinct(r),
        distinct(t),
        forall|v: nat| r.contains(v) ==> t.contains(v),
    ensures
        route_score(inst, t) == route_score(inst, r) + route_score(inst, t2),
        distinct(t2),
        forall|v: nat| t2.contains(v) <==> (t.contains(v) && !r.contains(v)),
    decreases r.len(),
{
    if r.len() == 0 {
        t
    } else {
        // Remove the first customer x of r from the pool, then continue with the rest of r.
        let x = r[0];
        assert(r.contains(x)); // witness: position 0
        let idx = choose|k: int| 0 <= k < t.len() && t[k] == x;
        let t1 = t.remove(idx);
        lemma_route_score_remove(inst, t, idx);
        assert forall|k: int, l: int| 0 <= k < t1.len() && 0 <= l < t1.len() && k != l
            implies #[trigger] t1[k] != #[trigger] t1[l] by {
            assert(t1[k] == t[if k >= idx { k + 1 } else { k }]);
            assert(t1[l] == t[if l >= idx { l + 1 } else { l }]);
        }
        // t1 holds exactly the nodes of t other than x.
        assert forall|v: nat| t1.contains(v) <==> (t.contains(v) && v != x) by {
            if t1.contains(v) {
                let k = choose|k: int| 0 <= k < t1.len() && t1[k] == v;
                assert(t[if k >= idx { k + 1 } else { k }] == v);
            }
            if t.contains(v) && v != x {
                let k = choose|k: int| 0 <= k < t.len() && t[k] == v;
                assert(t1[if k > idx { k - 1 } else { k }] == v);
            }
        }
        // r = x followed by r.drop_first(), and x is not in the second part (r is duplicate-free).
        assert forall|v: nat| #[trigger] r.contains(v) <==> (v == x || r.drop_first().contains(v)) by {
            if r.contains(v) && v != x {
                let q = choose|q: int| 0 <= q < r.len() && r[q] == v;
                assert(r.drop_first()[q - 1] == v);
            }
            if r.drop_first().contains(v) {
                let q = choose|q: int| 0 <= q < r.drop_first().len() && r.drop_first()[q] == v;
                assert(r[q + 1] == v);
            }
        }
        assert(!r.drop_first().contains(x)) by {
            if r.drop_first().contains(x) {
                let q = choose|q: int| 0 <= q < r.drop_first().len() && r.drop_first()[q] == x;
                assert(r[q + 1] == x);
            }
        }
        let t2 = lemma_take_out(inst, r.drop_first(), t1);
        reveal_with_fuel(route_score, 2);
        t2
    }
}

/// Peel routes off the front: score(sv) <= prize of any duplicate-free pool t holding all its nodes.
proof fn lemma_score_le(inst: InstanceView, sv: Seq<Seq<nat>>, t: Seq<nat>)
    requires
        no_repeats(sv),
        distinct(t),
        forall|i: int, a: int| 0 <= i < sv.len() && 0 <= a < sv[i].len() ==> t.contains(#[trigger] sv[i][a]),
    ensures
        score(inst, sv) <= route_score(inst, t),
    decreases sv.len(),
{
    reveal_with_fuel(score, 2);
    if sv.len() > 0 {
        let r = sv[0];
        assert forall|v: nat| r.contains(v) implies t.contains(v) by {
            let b = choose|b: int| 0 <= b < r.len() && r[b] == v;
            assert(sv[0][b] == v);
        }
        let t2 = lemma_take_out(inst, r, t);
        // The other routes use no node of r, so all their nodes are still in the pool t2.
        assert forall|i: int, a: int| 0 <= i < sv.drop_first().len() && 0 <= a < sv.drop_first()[i].len()
            implies t2.contains(#[trigger] sv.drop_first()[i][a]) by {
            let v = sv[i + 1][a];
            assert(t.contains(v));
            if r.contains(v) {
                let b = choose|b: int| 0 <= b < r.len() && r[b] == v;
                assert(sv[0][b] == sv[i + 1][a]); // a customer visited twice: excluded by no_repeats
            }
        }
        assert forall|i: int, a: int, j: int, b: int|
            0 <= i < sv.drop_first().len() && 0 <= j < sv.drop_first().len()
            && 0 <= a < sv.drop_first()[i].len() && 0 <= b < sv.drop_first()[j].len() && (i != j || a != b)
            implies #[trigger] sv.drop_first()[i][a] != #[trigger] sv.drop_first()[j][b] by {
            assert(sv[i + 1][a] != sv[j + 1][b]);
        }
        lemma_score_le(inst, sv.drop_first(), t2);
    }
}

/// P4: a feasible solution never collects more than the total prize.
proof fn score_bound(inst: InstanceView, sv: Seq<Seq<nat>>)
    requires
        wf(inst),
        feasible(inst, sv),
    ensures
        score(inst, sv) <= total_prize(inst),
{
    let t = all_customers(inst);
    assert(distinct(t));
    assert forall|i: int, a: int| 0 <= i < sv.len() && 0 <= a < sv[i].len() implies t.contains(#[trigger] sv[i][a]) by {
        assert(is_customer(inst, sv[i][a])); // route_feasible: only customers 1 .. n-2
        assert(t[sv[i][a] - 1] == sv[i][a]);
    }
    lemma_score_le(inst, sv, t);
}

fn main() {}

} // verus!
