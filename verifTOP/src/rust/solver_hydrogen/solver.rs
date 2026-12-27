// Greedy insertion heuristic for the TOP (Verus).
//
// Algorithm: repeatedly inserts an unvisited customer either into an existing route or as a new
// single-customer route (when fewer than `m` vehicles are used), picking the feasible insertion
// that maximises `(prize, -delta_length)` until no unvisited customer fits anywhere.
//
// What Verus guarantees: for EVERY instance satisfying `wf`, the returned solution is both
// `feasible` (mandatory contract) and `maximal` (optional contract), and every loop terminates.
// What it does NOT guarantee: optimality (a maximal greedy solution can be below the optimum).
use crate::spec::*;
use vstd::prelude::*;

verus! {

/// Count how many entries in `s[lo..hi]` are `false`.
pub open spec fn count_false(s: Seq<bool>, lo: int, hi: int) -> nat
    decreases hi - lo,
{
    if lo >= hi || lo < 0 || hi > s.len() {
        0
    } else {
        (if !s[lo] { 1nat } else { 0nat }) + count_false(s, lo + 1, hi)
    }
}

/// Initially, when all entries in `s[lo..hi]` are `false`, `count_false` equals `hi - lo`.
proof fn lemma_count_false_all(s: Seq<bool>, lo: int, hi: int)
    requires
        0 <= lo <= hi <= s.len(),
        forall|k: int| lo <= k < hi ==> !s[k],
    ensures
        count_false(s, lo, hi) == (hi - lo) as nat,
    decreases hi - lo,
{
    if lo < hi {
        lemma_count_false_all(s, lo + 1, hi);
    }
}

/// Flipping `s[idx]` from `false` to `true` decreases `count_false` by 1.
proof fn lemma_count_false_set(s1: Seq<bool>, s2: Seq<bool>, lo: int, hi: int, idx: int)
    requires
        0 <= lo <= idx < hi <= s1.len(),
        s2.len() == s1.len(),
        !s1[idx],
        s2[idx],
        forall|k: int| 0 <= k < s1.len() && k != idx ==> s2[k] == s1[k],
    ensures
        count_false(s1, lo, hi) == count_false(s2, lo, hi) + 1,
    decreases hi - lo,
{
    if lo < idx {
        lemma_count_false_set(s1, s2, lo + 1, hi, idx);
    } else {
        assert(s1.len() == s2.len());
        lemma_count_false_eq(s1, s2, lo + 1, hi, idx);
    }
}

/// If `s1` and `s2` agree on `[lo, hi)`, their `count_false` values are equal.
proof fn lemma_count_false_eq(s1: Seq<bool>, s2: Seq<bool>, lo: int, hi: int, skip: int)
    requires
        0 <= lo <= hi <= s1.len(),
        s2.len() == s1.len(),
        skip < lo,
        forall|k: int| 0 <= k < s1.len() && k != skip ==> s2[k] == s1[k],
    ensures
        count_false(s1, lo, hi) == count_false(s2, lo, hi),
    decreases hi - lo,
{
    if lo < hi {
        lemma_count_false_eq(s1, s2, lo + 1, hi, skip);
    }
}

/// If `count_false(s, lo, hi) == 0`, every entry in `s[lo..hi]` is `true`.
proof fn lemma_count_false_zero(s: Seq<bool>, lo: int, hi: int)
    requires
        0 <= lo <= hi <= s.len(),
        count_false(s, lo, hi) == 0,
    ensures
        forall|k: int| lo <= k < hi ==> s[k],
    decreases hi - lo,
{
    if lo < hi {
        lemma_count_false_zero(s, lo + 1, hi);
    }
}

/// Convert a single `Route` to its `Seq<nat>` view.
pub open spec fn route_view(r: &Route) -> Seq<nat> {
    r@.map_values(|v: usize| v as nat)
}

/// Read distance `inst.dist[i][j]` with verified bounds and `MAX_VALUE` cap.
fn calc_dist(inst: &Instance, i: usize, j: usize) -> (d: u64)
    requires
        wf(inst@),
        i < inst.n,
        j < inst.n,
    ensures
        d as nat == dist_of(inst@, i as nat, j as nat),
        d <= MAX_VALUE,
{
    let n = inst.n;
    proof {
        assert(i * n + j < n * n) by (nonlinear_arith)
            requires
                0 <= i < n,
                0 <= j < n,
        ;
        assert(i * n <= i * n + j);
        assert(n * n == inst.dist.len());
    }
    inst.dist[i * n + j]
}

/// Compute `route_len(inst@, route_view(r))` iteratively without overflow.
fn calc_route_len(inst: &Instance, r: &Route) -> (len: u64)
    requires
        wf(inst@),
        r.len() <= inst.n,
        forall|k: int| 0 <= k < r.len() ==> is_customer(inst@, r[k] as nat),
    ensures
        len as nat == route_len(inst@, route_view(r)),
        len <= (r.len() + 1) * MAX_VALUE,
{
    let ghost r_nat = route_view(r);
    let ghost p = tour(inst@, r_nat);
    assert(p.len() == r.len() + 2);

    if r.len() == 0 {
        let d = calc_dist(inst, 0, inst.n - 1);
        proof {
            assert(p =~= seq![0nat, (inst.n - 1) as nat]);
            assert(p.drop_first() =~= seq![(inst.n - 1) as nat]);
            assert(path_len(inst@, p.drop_first()) == 0);
        }
        return d;
    }

    let mut acc: u64 = calc_dist(inst, 0, r[0]);
    proof {
        assert(p[0] == 0nat);
        assert(p[1] == r_nat[0]);
        assert(p.drop_first() =~= p.skip(1));
        assert(path_len(inst@, p) == acc as nat + path_len(inst@, p.skip(1)));
    }

    let mut i: usize = 0;
    while i + 1 < r.len()
        invariant
            wf(inst@),
            r.len() <= inst.n,
            0 <= i < r.len(),
            forall|k: int| 0 <= k < r.len() ==> is_customer(inst@, r[k] as nat),
            r_nat == route_view(r),
            p == tour(inst@, r_nat),
            p.len() == r.len() + 2,
            acc <= (i + 1) * MAX_VALUE,
            path_len(inst@, p) == acc as nat + path_len(inst@, p.skip((i + 1) as int)),
        decreases r.len() - 1 - i,
    {
        let d = calc_dist(inst, r[i], r[i + 1]);
        proof {
            let s = p.skip((i + 1) as int);
            assert(s.len() >= 2);
            assert(s[0] == r_nat[i as int]);
            assert(s[1] == r_nat[(i + 1) as int]);
            assert(s.drop_first() =~= p.skip((i + 2) as int));
            assert((i + 2) * MAX_VALUE <= (inst.n + 1) * MAX_VALUE);
        }
        acc = acc + d;
        i = i + 1;
    }

    let d_end = calc_dist(inst, r[r.len() - 1], inst.n - 1);
    proof {
        let s = p.skip(r.len() as int);
        assert(s.len() == 2);
        assert(s[0] == r_nat[(r.len() - 1) as int]);
        assert(s[1] == (inst.n - 1) as nat);
        assert(s.drop_first() =~= seq![(inst.n - 1) as nat]);
        assert(path_len(inst@, s.drop_first()) == 0);
    }
    acc + d_end
}

/// Build a new `Route` equal to `insert_at(r, pos, v)`.
fn build_insert(r: &Route, pos: usize, v: usize) -> (out: Route)
    requires
        pos <= r.len(),
    ensures
        route_view(&out) =~= insert_at(route_view(r), pos as int, v as nat),
        out.len() == r.len() + 1,
{
    let mut out: Route = Vec::new();
    let mut k: usize = 0;
    while k < pos
        invariant
            0 <= k <= pos <= r.len(),
            out.len() == k,
            forall|j: int| 0 <= j < k ==> out[j] == r[j],
        decreases pos - k,
    {
        out.push(r[k]);
        k = k + 1;
    }
    out.push(v);
    while k < r.len()
        invariant
            pos <= k <= r.len(),
            out.len() == k + 1,
            forall|j: int| 0 <= j < pos ==> out[j] == r[j],
            out[pos as int] == v,
            forall|j: int| pos <= j < k ==> out[j + 1] == r[j],
        decreases r.len() - k,
    {
        out.push(r[k]);
        k = k + 1;
    }
    proof {
        let r_nat = route_view(r);
        let ins = insert_at(r_nat, pos as int, v as nat);
        assert(route_view(&out).len() == ins.len());
        assert forall|j: int| 0 <= j < ins.len() implies route_view(&out)[j] == ins[j] by {
            if j < pos as int {
                assert(ins[j] == r_nat.take(pos as int)[j]);
            } else if j == pos as int {
                assert(ins[j] == v as nat);
            } else {
                assert(ins[j] == r_nat.skip(pos as int)[j - pos as int - 1]);
            }
        }
    }
    out
}

/// Compare candidate `(p1, new1, old1)` against best `(p2, new2, old2)`.
fn is_better(p1: u64, new1: u64, old1: u64, p2: u64, new2: u64, old2: u64) -> (better: bool)
    requires
        new1 <= MAX_N * MAX_VALUE + MAX_VALUE,
        old1 <= MAX_N * MAX_VALUE + MAX_VALUE,
        new2 <= MAX_N * MAX_VALUE + MAX_VALUE,
        old2 <= MAX_N * MAX_VALUE + MAX_VALUE,
{
    if p1 != p2 {
        p1 > p2
    } else {
        new1 + old2 < new2 + old1
    }
}

/// Inserting `v` at `(r_idx, pos)` preserves `route_feasible` for every route.
proof fn lemma_insert_route_feasible(
    inst: InstanceView,
    sol_old: Seq<Seq<nat>>,
    sol_new: Seq<Seq<nat>>,
    r_idx: int,
    pos: int,
    v: nat,
)
    requires
        0 <= r_idx < sol_old.len(),
        0 <= pos <= sol_old[r_idx].len(),
        sol_new == sol_old.update(r_idx, insert_at(sol_old[r_idx], pos, v)),
        forall|i: int| 0 <= i < sol_old.len() ==> route_feasible(inst, sol_old[i]),
        route_feasible(inst, insert_at(sol_old[r_idx], pos, v)),
    ensures
        forall|i: int| 0 <= i < sol_new.len() ==> route_feasible(inst, sol_new[i]),
{
}

/// Preserve `no_repeats` and `visited` when inserting an unvisited customer `v` at `(r_idx, pos)`.
proof fn lemma_insert_preserves(
    inst: InstanceView,
    sol_old: Seq<Seq<nat>>,
    sol_new: Seq<Seq<nat>>,
    used_old: Seq<bool>,
    used_new: Seq<bool>,
    r_idx: int,
    pos: int,
    v: nat,
)
    requires
        0 <= r_idx < sol_old.len(),
        0 <= pos <= sol_old[r_idx].len(),
        sol_new == sol_old.update(r_idx, insert_at(sol_old[r_idx], pos, v)),
        is_customer(inst, v),
        no_repeats(sol_old),
        used_old.len() == inst.n,
        used_new.len() == inst.n,
        !used_old[v as int],
        used_new[v as int],
        forall|k: int| 0 <= k < inst.n && k != v ==> used_new[k] == used_old[k],
        forall|w: nat| is_customer(inst, w) ==> (used_old[w as int] <==> visited(sol_old, w)),
    ensures
        no_repeats(sol_new),
        forall|w: nat| is_customer(inst, w) ==> (used_new[w as int] <==> visited(sol_new, w)),
{
    assert(!visited(sol_old, v));
    let ins = insert_at(sol_old[r_idx], pos, v);
    assert(ins.len() == sol_old[r_idx].len() + 1);
    assert forall|k: int| 0 <= k < ins.len() implies
        ins[k] == (if k < pos { sol_old[r_idx][k] } else if k == pos { v } else { sol_old[r_idx][k - 1] })
    by {
        if k < pos {
            assert(ins[k] == sol_old[r_idx].take(pos)[k]);
        } else if k > pos {
            assert(ins[k] == sol_old[r_idx].skip(pos)[k - pos - 1]);
        }
    }

    assert forall|i: int, a: int, j: int, b: int|
        0 <= i < sol_new.len() && 0 <= j < sol_new.len()
        && 0 <= a < sol_new[i].len() && 0 <= b < sol_new[j].len()
        && (i != j || a != b) implies sol_new[i][a] != sol_new[j][b]
    by {
        let a_orig: int = if i == r_idx && a > pos { a - 1 } else { a };
        let b_orig: int = if j == r_idx && b > pos { b - 1 } else { b };
        let i_is_v = i == r_idx && a == pos;
        let j_is_v = j == r_idx && b == pos;
        if i_is_v && !j_is_v {
            assert(sol_new[j][b] == sol_old[j][b_orig]);
            if sol_old[j][b_orig] == v {
                assert(visited(sol_old, v));
            }
        } else if !i_is_v && j_is_v {
            assert(sol_new[i][a] == sol_old[i][a_orig]);
            if sol_old[i][a_orig] == v {
                assert(visited(sol_old, v));
            }
        } else if !i_is_v && !j_is_v {
            assert(sol_new[i][a] == sol_old[i][a_orig]);
            assert(sol_new[j][b] == sol_old[j][b_orig]);
            assert(i != j || a_orig != b_orig);
        }
    }

    assert forall|w: nat| is_customer(inst, w) implies (used_new[w as int] <==> visited(sol_new, w)) by {
        if w == v {
            assert(sol_new[r_idx][pos] == v);
            assert(visited(sol_new, v));
        } else {
            if visited(sol_old, w) {
                let (oi, oa) = choose|oi: int, oa: int|
                    0 <= oi < sol_old.len() && 0 <= oa < sol_old[oi].len() && sol_old[oi][oa] == w;
                let na: int = if oi == r_idx && oa >= pos { oa + 1 } else { oa };
                assert(sol_new[oi][na] == w);
                assert(visited(sol_new, w));
            }
            if visited(sol_new, w) {
                let (ni, na) = choose|ni: int, na: int|
                    0 <= ni < sol_new.len() && 0 <= na < sol_new[ni].len() && sol_new[ni][na] == w;
                assert(!(ni == r_idx && na == pos));
                let oa: int = if ni == r_idx && na > pos { na - 1 } else { na };
                assert(sol_old[ni][oa] == w);
                assert(visited(sol_old, w));
            }
        }
    }
}

/// Preserve `no_repeats` and `visited` when appending a new single-customer route `[v]`.
proof fn lemma_append_preserves(
    inst: InstanceView,
    sol_old: Seq<Seq<nat>>,
    sol_new: Seq<Seq<nat>>,
    used_old: Seq<bool>,
    used_new: Seq<bool>,
    v: nat,
)
    requires
        sol_new == sol_old.push(seq![v]),
        is_customer(inst, v),
        no_repeats(sol_old),
        used_old.len() == inst.n,
        used_new.len() == inst.n,
        !used_old[v as int],
        used_new[v as int],
        forall|k: int| 0 <= k < inst.n && k != v ==> used_new[k] == used_old[k],
        forall|w: nat| is_customer(inst, w) ==> (used_old[w as int] <==> visited(sol_old, w)),
        forall|i: int| 0 <= i < sol_old.len() ==> route_feasible(inst, sol_old[i]),
        route_feasible(inst, seq![v]),
    ensures
        no_repeats(sol_new),
        forall|w: nat| is_customer(inst, w) ==> (used_new[w as int] <==> visited(sol_new, w)),
        forall|i: int| 0 <= i < sol_new.len() ==> route_feasible(inst, sol_new[i]),
{
    assert(!visited(sol_old, v));
    let n_routes = sol_old.len();
    assert forall|i: int, a: int, j: int, b: int|
        0 <= i < sol_new.len() && 0 <= j < sol_new.len()
        && 0 <= a < sol_new[i].len() && 0 <= b < sol_new[j].len()
        && (i != j || a != b) implies sol_new[i][a] != sol_new[j][b]
    by {
        if i == n_routes && j < n_routes {
            if sol_old[j][b] == v {
                assert(visited(sol_old, v));
            }
        } else if j == n_routes && i < n_routes {
            if sol_old[i][a] == v {
                assert(visited(sol_old, v));
            }
        }
    }

    assert forall|w: nat| is_customer(inst, w) implies (used_new[w as int] <==> visited(sol_new, w)) by {
        if w == v {
            assert(sol_new[n_routes as int][0] == v);
            assert(visited(sol_new, v));
        } else {
            if visited(sol_old, w) {
                let (oi, oa) = choose|oi: int, oa: int|
                    0 <= oi < sol_old.len() && 0 <= oa < sol_old[oi].len() && sol_old[oi][oa] == w;
                assert(sol_new[oi][oa] == w);
                assert(visited(sol_new, w));
            }
            if visited(sol_new, w) {
                let (ni, na) = choose|ni: int, na: int|
                    0 <= ni < sol_new.len() && 0 <= na < sol_new[ni].len() && sol_new[ni][na] == w;
                assert(ni < n_routes);
                assert(sol_old[ni][na] == w);
                assert(visited(sol_old, w));
            }
        }
    }
}

/// Candidate insertion chosen by one greedy step.
struct Cand {
    found: bool,
    is_new: bool,
    r_idx: usize,
    pos: usize,
    v: usize,
    prize: u64,
    new_len: u64,
    old_len: u64,
}

/// Search all unvisited customers and all insertions / new-route placements.
fn find_best_insertion(
    inst: &Instance,
    sol: &Solution,
    used: &Vec<bool>,
) -> (cand: Cand)
    requires
        wf(inst@),
        used.len() == inst.n,
        sol.len() <= inst.m,
        forall|i: int| 0 <= i < sol.len() ==> route_feasible(inst@, solution_view(sol)[i]),
        forall|i: int| 0 <= i < sol.len() ==> sol[i].len() < inst.n,
    ensures
        cand.found ==> (
            is_customer(inst@, cand.v as nat)
            && !used[cand.v as int]
            && (if cand.is_new {
                sol.len() < inst.m
                && route_feasible(inst@, seq![cand.v as nat])
            } else {
                cand.r_idx < sol.len()
                && cand.pos <= sol[cand.r_idx as int].len()
                && route_feasible(inst@, insert_at(solution_view(sol)[cand.r_idx as int], cand.pos as int, cand.v as nat))
            })
        ),
        !cand.found ==> (
            forall|v: nat| is_customer(inst@, v) && !used[v as int] ==> (
                (forall|i: int, p: int| 0 <= i < sol.len() && 0 <= p <= sol[i].len()
                    ==> !route_feasible(inst@, insert_at(solution_view(sol)[i], p, v)))
                && (sol.len() < inst.m ==> !route_feasible(inst@, seq![v]))
            )
        ),
{
    let mut best = Cand {
        found: false,
        is_new: false,
        r_idx: 0,
        pos: 0,
        v: 0,
        prize: 0,
        new_len: 0,
        old_len: 0,
    };

    let mut v: usize = 1;
    while v + 1 < inst.n
        invariant
            wf(inst@),
            used.len() == inst.n,
            sol.len() <= inst.m,
            1 <= v <= inst.n - 1,
            forall|i: int| 0 <= i < sol.len() ==> route_feasible(inst@, solution_view(sol)[i]),
            forall|i: int| 0 <= i < sol.len() ==> sol[i].len() < inst.n,
            best.new_len <= MAX_N * MAX_VALUE + MAX_VALUE,
            best.old_len <= MAX_N * MAX_VALUE + MAX_VALUE,
            best.found ==> (
                is_customer(inst@, best.v as nat)
                && !used[best.v as int]
                && (if best.is_new {
                    sol.len() < inst.m
                    && route_feasible(inst@, seq![best.v as nat])
                } else {
                    best.r_idx < sol.len()
                    && best.pos <= sol[best.r_idx as int].len()
                    && route_feasible(inst@, insert_at(solution_view(sol)[best.r_idx as int], best.pos as int, best.v as nat))
                })
            ),
            !best.found ==> (
                forall|w: nat| 1 <= w < v && !used[w as int] ==> (
                    (forall|i: int, p: int| 0 <= i < sol.len() && 0 <= p <= sol[i].len()
                        ==> !route_feasible(inst@, insert_at(solution_view(sol)[i], p, w)))
                    && (sol.len() < inst.m ==> !route_feasible(inst@, seq![w]))
                )
            ),
        decreases inst.n - 1 - v,
    {
        if !used[v] {
            let p = inst.prizes[v];
            let mut r_idx: usize = 0;
            while r_idx < sol.len()
                invariant
                    wf(inst@),
                    used.len() == inst.n,
                    sol.len() <= inst.m,
                    1 <= v < inst.n - 1,
                    !used[v as int],
                    0 <= r_idx <= sol.len(),
                    forall|i: int| 0 <= i < sol.len() ==> route_feasible(inst@, solution_view(sol)[i]),
                    forall|i: int| 0 <= i < sol.len() ==> sol[i].len() < inst.n,
                    best.new_len <= MAX_N * MAX_VALUE + MAX_VALUE,
                    best.old_len <= MAX_N * MAX_VALUE + MAX_VALUE,
                    best.found ==> (
                        is_customer(inst@, best.v as nat)
                        && !used[best.v as int]
                        && (if best.is_new {
                            sol.len() < inst.m
                            && route_feasible(inst@, seq![best.v as nat])
                        } else {
                            best.r_idx < sol.len()
                            && best.pos <= sol[best.r_idx as int].len()
                            && route_feasible(inst@, insert_at(solution_view(sol)[best.r_idx as int], best.pos as int, best.v as nat))
                        })
                    ),
                    !best.found ==> (
                        (forall|w: nat| 1 <= w < v && !used[w as int] ==> (
                            (forall|i: int, p0: int| 0 <= i < sol.len() && 0 <= p0 <= sol[i].len()
                                ==> !route_feasible(inst@, insert_at(solution_view(sol)[i], p0, w)))
                            && (sol.len() < inst.m ==> !route_feasible(inst@, seq![w]))
                        ))
                        && (forall|i: int, p0: int| 0 <= i < r_idx && 0 <= p0 <= sol[i].len()
                            ==> !route_feasible(inst@, insert_at(solution_view(sol)[i], p0, v as nat)))
                    ),
                decreases sol.len() - r_idx,
            {
                proof {
                    let r_nat = solution_view(sol)[r_idx as int];
                    assert(route_feasible(inst@, r_nat));
                    assert forall|k: int| 0 <= k < sol[r_idx as int].len()
                        implies is_customer(inst@, sol[r_idx as int][k] as nat)
                    by {
                        assert(r_nat[k] == sol[r_idx as int][k] as nat);
                    }
                }
                let old_len = calc_route_len(inst, &sol[r_idx]);
                let rlen = sol[r_idx].len();
                let mut pos: usize = 0;
                while pos <= rlen
                    invariant
                        wf(inst@),
                        used.len() == inst.n,
                        sol.len() <= inst.m,
                        1 <= v < inst.n - 1,
                        !used[v as int],
                        0 <= r_idx < sol.len(),
                        rlen == sol[r_idx as int].len(),
                        rlen < inst.n,
                        0 <= pos <= rlen + 1,
                        old_len <= (rlen + 1) * MAX_VALUE,
                        forall|i: int| 0 <= i < sol.len() ==> route_feasible(inst@, solution_view(sol)[i]),
                        forall|i: int| 0 <= i < sol.len() ==> sol[i].len() < inst.n,
                        best.new_len <= MAX_N * MAX_VALUE + MAX_VALUE,
                        best.old_len <= MAX_N * MAX_VALUE + MAX_VALUE,
                        best.found ==> (
                            is_customer(inst@, best.v as nat)
                            && !used[best.v as int]
                            && (if best.is_new {
                                sol.len() < inst.m
                                && route_feasible(inst@, seq![best.v as nat])
                            } else {
                                best.r_idx < sol.len()
                                && best.pos <= sol[best.r_idx as int].len()
                                && route_feasible(inst@, insert_at(solution_view(sol)[best.r_idx as int], best.pos as int, best.v as nat))
                            })
                        ),
                        !best.found ==> (
                            (forall|w: nat| 1 <= w < v && !used[w as int] ==> (
                                (forall|i: int, p0: int| 0 <= i < sol.len() && 0 <= p0 <= sol[i].len()
                                    ==> !route_feasible(inst@, insert_at(solution_view(sol)[i], p0, w)))
                                && (sol.len() < inst.m ==> !route_feasible(inst@, seq![w]))
                            ))
                            && (forall|i: int, p0: int| 0 <= i < r_idx && 0 <= p0 <= sol[i].len()
                                ==> !route_feasible(inst@, insert_at(solution_view(sol)[i], p0, v as nat)))
                            && (forall|p0: int| 0 <= p0 < pos
                                ==> !route_feasible(inst@, insert_at(solution_view(sol)[r_idx as int], p0, v as nat)))
                        ),
                    decreases rlen + 1 - pos,
                {
                    let cand_route = build_insert(&sol[r_idx], pos, v);
                    proof {
                        let r_nat = route_view(&sol[r_idx as int]);
                        assert(r_nat =~= solution_view(sol)[r_idx as int]);
                        assert forall|k: int| 0 <= k < cand_route.len() implies is_customer(inst@, cand_route[k] as nat) by {
                            let cr = route_view(&cand_route);
                            if k < pos as int {
                                assert(cr[k] == r_nat[k]);
                            } else if k == pos as int {
                                assert(cr[k] == v as nat);
                            } else {
                                assert(cr[k] == r_nat[k - 1]);
                            }
                        }
                    }
                    let new_len = calc_route_len(inst, &cand_route);
                    if new_len <= inst.tmax {
                        if !best.found || is_better(p, new_len, old_len, best.prize, best.new_len, best.old_len) {
                            best = Cand {
                                found: true,
                                is_new: false,
                                r_idx,
                                pos,
                                v,
                                prize: p,
                                new_len,
                                old_len,
                            };
                        }
                    } else {
                        proof {
                            assert(route_view(&cand_route) =~= insert_at(solution_view(sol)[r_idx as int], pos as int, v as nat));
                        }
                    }
                    pos = pos + 1;
                }
                r_idx = r_idx + 1;
            }

            if sol.len() < inst.m {
                let mut singleton: Route = Vec::with_capacity(1);
                singleton.push(v);
                proof {
                    assert(route_view(&singleton) =~= seq![v as nat]);
                }
                let new_len = calc_route_len(inst, &singleton);
                if new_len <= inst.tmax {
                    if !best.found || is_better(p, new_len, 0, best.prize, best.new_len, best.old_len) {
                        best = Cand {
                            found: true,
                            is_new: true,
                            r_idx: 0,
                            pos: 0,
                            v,
                            prize: p,
                            new_len,
                            old_len: 0,
                        };
                    }
                }
            }
        }
        v = v + 1;
    }
    best
}

/// Greedy insertion heuristic for the TOP, proved both `feasible` and `maximal`.
pub fn solve(inst: &Instance) -> (sol: Solution)
    requires
        wf(inst@),
    ensures
        feasible(inst@, solution_view(&sol)),
        maximal(inst@, solution_view(&sol)),
{
    let mut sol: Solution = Vec::new();
    let mut used: Vec<bool> = Vec::with_capacity(inst.n);
    let mut idx: usize = 0;
    while idx < inst.n
        invariant
            0 <= idx <= inst.n,
            used.len() == idx,
            forall|k: int| 0 <= k < idx ==> !used[k],
        decreases inst.n - idx,
    {
        used.push(false);
        idx = idx + 1;
    }

    let mut remaining: usize = inst.n - 2;
    proof {
        lemma_count_false_all(used@, 1, (inst.n - 1) as int);
        assert(solution_view(&sol) =~= Seq::<Seq<nat>>::empty());
    }

    while remaining > 0
        invariant
            wf(inst@),
            used.len() == inst.n,
            sol.len() <= inst.m,
            remaining <= inst.n - 2,
            remaining as nat == count_false(used@, 1, (inst.n - 1) as int),
            forall|i: int| 0 <= i < sol.len() ==> route_feasible(inst@, solution_view(&sol)[i]),
            forall|i: int| 0 <= i < sol.len() ==> sol[i].len() <= inst.n - 2 - remaining,
            no_repeats(solution_view(&sol)),
            forall|w: nat| is_customer(inst@, w) ==> (used[w as int] <==> visited(solution_view(&sol), w)),
        decreases remaining,
    {
        let cand = find_best_insertion(inst, &sol, &used);
        if !cand.found {
            proof {
                assert forall|v: nat| is_customer(inst@, v) && !visited(solution_view(&sol), v)
                    implies no_room_for(inst@, solution_view(&sol), v)
                by {
                    assert(!used[v as int]);
                    assert forall|i: int, p: int| 0 <= i < solution_view(&sol).len()
                        && 0 <= p <= solution_view(&sol)[i].len()
                        implies !route_feasible(inst@, insert_at(solution_view(&sol)[i], p, v))
                    by {
                        assert(solution_view(&sol)[i] =~= route_view(&sol[i]));
                    }
                }
            }
            return sol;
        }

        let ghost sol_old_view = solution_view(&sol);
        let ghost used_old = used@;
        used.set(cand.v, true);

        if cand.is_new {
            let mut nr: Route = Vec::with_capacity(1);
            nr.push(cand.v);
            sol.push(nr);
            proof {
                let v_seq = seq![cand.v as nat];
                assert(route_view(&nr) =~= v_seq);
                assert forall|i: int| 0 <= i < solution_view(&sol).len()
                    implies solution_view(&sol)[i] == sol_old_view.push(v_seq)[i]
                by {
                    if i < sol_old_view.len() {
                        assert(solution_view(&sol)[i] =~= sol_old_view[i]);
                    } else {
                        assert(solution_view(&sol)[i] =~= route_view(&nr));
                    }
                }
                assert(solution_view(&sol) =~= sol_old_view.push(v_seq));
                lemma_append_preserves(
                    inst@,
                    sol_old_view,
                    solution_view(&sol),
                    used_old,
                    used@,
                    cand.v as nat,
                );
            }
        } else {
            let updated = build_insert(&sol[cand.r_idx], cand.pos, cand.v);
            proof {
                assert(route_view(&sol[cand.r_idx as int]) =~= sol_old_view[cand.r_idx as int]);
            }
            sol.set(cand.r_idx, updated);
            proof {
                let upd_seq = insert_at(sol_old_view[cand.r_idx as int], cand.pos as int, cand.v as nat);
                assert(route_view(&updated) =~= upd_seq);
                assert forall|i: int| 0 <= i < solution_view(&sol).len()
                    implies solution_view(&sol)[i] == sol_old_view.update(cand.r_idx as int, upd_seq)[i]
                by {
                    if i == cand.r_idx as int {
                        assert(solution_view(&sol)[i] =~= route_view(&updated));
                    } else {
                        assert(solution_view(&sol)[i] =~= sol_old_view[i]);
                    }
                }
                assert(solution_view(&sol) =~= sol_old_view.update(cand.r_idx as int, upd_seq));
                lemma_insert_route_feasible(
                    inst@,
                    sol_old_view,
                    solution_view(&sol),
                    cand.r_idx as int,
                    cand.pos as int,
                    cand.v as nat,
                );
                lemma_insert_preserves(
                    inst@,
                    sol_old_view,
                    solution_view(&sol),
                    used_old,
                    used@,
                    cand.r_idx as int,
                    cand.pos as int,
                    cand.v as nat,
                );
            }
        }

        proof {
            lemma_count_false_set(used_old, used@, 1, (inst.n - 1) as int, cand.v as int);
        }
        remaining = remaining - 1;
    }

    proof {
        lemma_count_false_zero(used@, 1, (inst.n - 1) as int);
    }
    sol
}

} // verus!
