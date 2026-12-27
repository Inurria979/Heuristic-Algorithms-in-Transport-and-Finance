// Shared helpers of the demos (not a demo itself): small tools several demos need.
//   * `dist`: the executable read of the flat distance matrix, proved equal to the spec's `dist_of`;
//   * `lemma_path_len_push`: appending a node to a path adds exactly one leg to its length. It
//     turns a loop that adds ONE leg per step (builds at the back) into a proof about the spec's
//     recursive `path_len` (peels legs off the front);
//   * `route_length`: the function proved in 01_route_length.rs, copied here so that 02 can call it;
//   * three bookkeeping lemmas about removing a customer (used by 03): no repeats appear, the
//     score drops by the prize, and replacing a route changes the score by the difference.
// What Verus guarantees: every item is proved for every well-formed instance. Nothing is assumed.
use super::spec::*;
use vstd::prelude::*;

verus! {

/// Distance i -> j read from the flat matrix; equals the spec's `dist_of` and respects MAX_VALUE.
pub fn dist(inst: &Instance, i: usize, j: usize) -> (d: u64)
    requires
        wf(inst@),
        i < inst.n,
        j < inst.n,
    ensures
        d as nat == dist_of(inst@, i as nat, j as nat),
        d <= MAX_VALUE,
{
    // i, j < n <= 1000, so i*n+j stays below n*n (no overflow, and inside the matrix).
    assert(i * inst.n + j < inst.n * inst.n) by (nonlinear_arith)
        requires i < inst.n, j < inst.n;
    assert(inst.n * inst.n <= 1_000_000) by (nonlinear_arith)
        requires inst.n <= 1000;
    assert(inst@.dist[(i * inst.n + j) as int] <= MAX_VALUE);
    inst.dist[i * inst.n + j]
}

/// Adding node x at the end of path p adds the leg (last of p) -> x to its length.
pub proof fn lemma_path_len_push(inst: InstanceView, p: Seq<nat>, x: nat)
    requires
        p.len() >= 1,
    ensures
        path_len(inst, p.push(x)) == path_len(inst, p) + dist_of(inst, p.last(), x),
    decreases p.len(),
{
    reveal_with_fuel(path_len, 3);
    if p.len() == 1 {
        assert(p.push(x).drop_first() =~= seq![x]);
    } else {
        lemma_path_len_push(inst, p.drop_first(), x);
        assert(p.push(x).drop_first() =~= p.drop_first().push(x));
    }
}

// Same function as in 01_route_length.rs (moved here so that 02 can call it).
/// Length of the route depot -> r[0] -> ... -> r[last] -> depot, computed leg by leg.
pub fn route_length(inst: &Instance, r: &Vec<usize>) -> (len: u64)
    requires
        wf(inst@),
        r.len() <= inst.n,
        forall|k: int| 0 <= k < r.len() ==> r[k] < inst.n,
    ensures
        len as nat == route_len(inst@, r@.map_values(|v: usize| v as nat)),
{
    let ghost rv: Seq<nat> = r@.map_values(|v: usize| v as nat);
    let mut total: u64 = 0;
    let mut prev: usize = 0; // the vehicle starts at the start depot
    let mut i: usize = 0;
    while i < r.len()
        invariant
            wf(inst@),
            r.len() <= inst.n,
            forall|k: int| 0 <= k < r.len() ==> r[k] < inst.n,
            rv == r@.map_values(|v: usize| v as nat),
            i <= r.len(),
            prev < inst.n,
            // `prev` is the last node of the path driven so far...
            prev as nat == (seq![0nat] + rv.take(i as int)).last(),
            // ...and `total` is exactly the spec length of that path.
            total as nat == path_len(inst@, seq![0nat] + rv.take(i as int)),
            total <= 1_000_000 * i, // no overflow
        decreases r.len() - i,
    {
        let d = dist(inst, prev, r[i]);
        proof {
            let path = seq![0nat] + rv.take(i as int);
            lemma_path_len_push(inst@, path, r[i as int] as nat);
            assert(seq![0nat] + rv.take(i as int + 1) =~= path.push(r[i as int] as nat));
        }
        total = total + d;
        prev = r[i];
        i = i + 1;
    }
    // Last leg: from the last customer to the end depot (node n-1).
    let d = dist(inst, prev, inst.n - 1);
    proof {
        let path = seq![0nat] + rv.take(i as int);
        lemma_path_len_push(inst@, path, (inst.n - 1) as nat);
        assert(rv.take(i as int) =~= rv);
        assert(tour(inst@, rv) =~= path.push((inst.n - 1) as nat));
    }
    total + d
}

/// Taking one customer out of one route keeps `no_repeats` (every new position is an old one).
pub proof fn lemma_remove_no_repeats(sv: Seq<Seq<nat>>, i: int, p: int)
    requires
        no_repeats(sv),
        0 <= i < sv.len(),
        0 <= p < sv[i].len(),
    ensures
        no_repeats(sv.update(i, sv[i].remove(p))),
{
    let new = sv.update(i, sv[i].remove(p));
    assert forall|j: int, a: int, k: int, b: int|
        0 <= j < new.len() && 0 <= k < new.len() && 0 <= a < new[j].len() && 0 <= b < new[k].len()
        && (j != k || a != b) implies #[trigger] new[j][a] != #[trigger] new[k][b] by {
        let a0 = if j == i && a >= p { a + 1 } else { a }; // where that node sat before the removal
        let b0 = if k == i && b >= p { b + 1 } else { b };
        assert(new[j][a] == sv[j][a0]);
        assert(new[k][b] == sv[k][b0]);
        assert(j != k || a0 != b0);
    }
}

/// Taking position p out of a route lowers its score by exactly that node's prize.
pub proof fn lemma_route_score_remove(inst: InstanceView, r: Seq<nat>, p: int)
    requires
        0 <= p < r.len(),
    ensures
        route_score(inst, r) == route_score(inst, r.remove(p)) + prize_of(inst, r[p]),
    decreases r.len(),
{
    reveal_with_fuel(route_score, 2);
    if p == 0 {
        assert(r.remove(0) =~= r.drop_first());
    } else {
        lemma_route_score_remove(inst, r.drop_first(), p - 1);
        assert(r.remove(p).drop_first() =~= r.drop_first().remove(p - 1));
    }
}

/// Replacing route i by x changes the score by route_score(x) - route_score(old route i).
pub proof fn lemma_score_update(inst: InstanceView, sv: Seq<Seq<nat>>, i: int, x: Seq<nat>)
    requires
        0 <= i < sv.len(),
    ensures
        score(inst, sv.update(i, x)) + route_score(inst, sv[i]) == score(inst, sv) + route_score(inst, x),
    decreases sv.len(),
{
    reveal_with_fuel(score, 2);
    if i > 0 {
        lemma_score_update(inst, sv.drop_first(), i - 1, x);
        assert(sv.update(i, x).drop_first() =~= sv.drop_first().update(i - 1, x));
    } else {
        assert(sv.update(0, x).drop_first() =~= sv.drop_first());
    }
}

} // verus!
