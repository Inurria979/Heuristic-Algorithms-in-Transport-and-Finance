// Greedy insertion heuristic for the TOP, verified with Verus (solver `haiku`).
//
// Same algorithm as the Lean and Python versions: vehicles are filled one after another. A route
// starts empty and repeatedly takes the unvisited customer with the highest prize that fits somewhere
// in it (`route_feasible` of the frozen spec). When nobody fits, the route is closed; an empty route
// stops the solver. Property P1: `feasible` on every well-formed instance (the contract of `solve`).
// What Verus guarantees: the contract for EVERY input with `wf`, checked by z3. What it does NOT
// guarantee: solution quality (the greedy can be far from the optimum). The optional maximality claim
// (`checked_solve_maximal`) is NOT proved here: the judge reports it as "not proved" and does not fail.
use crate::spec::*;
use vstd::prelude::*;

verus! {

/// A route seen as a sequence of naturals (the view used by the frozen spec).
pub open spec fn cview(r: &Vec<usize>) -> Seq<nat> {
    r@.map_values(|v: usize| v as nat)
}

/// Node w appears in the route r.
pub open spec fn in_route(r: Seq<nat>, w: nat) -> bool {
    exists|a: int| 0 <= a < r.len() && #[trigger] r[a] == w
}

/// Length of the path a -> r[0] -> ... -> r[last] -> finish, edge by edge.
pub open spec fn chain_len(inst: InstanceView, a: nat, r: Seq<nat>) -> nat
    decreases r.len(),
{
    if r.len() == 0 {
        dist_of(inst, a, finish(inst))
    } else {
        dist_of(inst, a, r[0]) + chain_len(inst, r[0], r.drop_first())
    }
}

/// The path length of the tour is the chain length from the start depot.
proof fn path_chain(inst: InstanceView, a: nat, r: Seq<nat>)
    ensures
        path_len(inst, seq![a] + r + seq![finish(inst)]) == chain_len(inst, a, r),
    decreases r.len(),
{
    reveal_with_fuel(path_len, 3);
    reveal_with_fuel(chain_len, 2);
    let p = seq![a] + r + seq![finish(inst)];
    if r.len() == 0 {
        assert(p =~= seq![a, finish(inst)]);
    } else {
        let x = r[0];
        let rest = r.drop_first();
        path_chain(inst, x, rest);
        assert(p.drop_first() =~= seq![x] + rest + seq![finish(inst)]);
    }
}

proof fn route_chain(inst: InstanceView, r: Seq<nat>)
    ensures
        route_len(inst, r) == chain_len(inst, start(inst), r),
{
    path_chain(inst, start(inst), r);
    assert(tour(inst, r) =~= seq![start(inst)] + r + seq![finish(inst)]);
}

/// Index facts of an insertion: the new route is the old one with `v` at position `p`.
proof fn insert_index(c: Seq<nat>, p: int, v: nat, a: int)
    requires
        0 <= p <= c.len(),
        0 <= a <= c.len(),
    ensures
        insert_at(c, p, v).len() == c.len() + 1,
        a < p ==> insert_at(c, p, v)[a] == c[a],
        a == p ==> insert_at(c, p, v)[a] == v,
        p < a ==> insert_at(c, p, v)[a] == c[a - 1],
{
    assert(insert_at(c, p, v).len() == c.len() + 1);
    if a < p {
        assert(insert_at(c, p, v)[a] == c.take(p)[a]);
    } else if p < a {
        assert(insert_at(c, p, v)[a] == c.skip(p)[a - p - 1]);
    }
}

/// Visited by some route of s.push(r) iff visited by s or appears in r.
proof fn visited_push(s: Seq<Seq<nat>>, r: Seq<nat>, w: nat)
    ensures
        visited(s.push(r), w) <==> (visited(s, w) || in_route(r, w)),
{
    if visited(s.push(r), w) {
        let (i, a) = choose|i: int, a: int|
            0 <= i < s.push(r).len() && 0 <= a < s.push(r)[i].len() && #[trigger] s.push(r)[i][a] == w;
        if i < s.len() {
            assert(s.push(r)[i] == s[i]);
            assert(visited(s, w));
        } else {
            assert(i == s.len());
            assert(s.push(r)[i] == r);
            assert(in_route(r, w));
        }
    }
    if visited(s, w) {
        let (i, a) = choose|i: int, a: int|
            0 <= i < s.len() && 0 <= a < s[i].len() && #[trigger] s[i][a] == w;
        assert(s.push(r)[i] == s[i]);
        assert(visited(s.push(r), w));
    }
    if in_route(r, w) {
        let a = choose|a: int| 0 <= a < r.len() && #[trigger] r[a] == w;
        assert(s.push(r)[s.len() as int] == r);
        assert(visited(s.push(r), w));
    }
}

/// Inserting v into a route keeps the set of visited nodes plus v.
proof fn in_route_insert(c: Seq<nat>, p: int, v: nat, w: nat)
    requires
        0 <= p <= c.len(),
    ensures
        in_route(insert_at(c, p, v), w) <==> (in_route(c, w) || w == v),
{
    if in_route(insert_at(c, p, v), w) {
        let a = choose|a: int| 0 <= a < insert_at(c, p, v).len() && #[trigger] insert_at(c, p, v)[a] == w;
        insert_index(c, p, v, a);
        if a == p {
            assert(w == v);
        } else if a < p {
            assert(in_route(c, w));
        } else {
            assert(in_route(c, w));
        }
    }
    if in_route(c, w) {
        let a = choose|a: int| 0 <= a < c.len() && #[trigger] c[a] == w;
        if a < p {
            insert_index(c, p, v, a);
        } else {
            insert_index(c, p, v, a + 1);
        }
        assert(in_route(insert_at(c, p, v), w));
    }
    if w == v {
        insert_index(c, p, v, p);
        assert(insert_at(c, p, v)[p] == v);
        assert(in_route(insert_at(c, p, v), w));
    }
}

/// Inserting a customer that no route visits keeps the routes without repeats.
proof fn insert_no_repeats(s: Seq<Seq<nat>>, c: Seq<nat>, p: int, v: nat)
    requires
        no_repeats(s.push(c)),
        0 <= p <= c.len(),
        !visited(s, v),
        !in_route(c, v),
    ensures
        no_repeats(s.push(insert_at(c, p, v))),
{
    let c2 = insert_at(c, p, v);
    let sc = s.push(c);
    let s2 = s.push(c2);
    assert forall|i: int, a: int, j: int, b: int|
        0 <= i < s2.len() && 0 <= j < s2.len() && 0 <= a < s2[i].len() && 0 <= b < s2[j].len()
            && (i != j || a != b) implies #[trigger] s2[i][a] != #[trigger] s2[j][b] by {
        let k = s.len() as int;
        assert(s2[k] == c2);
        assert(sc[k] == c);
        if i < k {
            assert(s2[i] == s[i]);
            assert(sc[i] == s[i]);
        }
        if j < k {
            assert(s2[j] == s[j]);
            assert(sc[j] == s[j]);
        }
        if i < k && j < k {
            assert(sc[i][a] != sc[j][b]);
        } else if i < k && j == k {
            assert(s[i][a] != v) by {
                assert(!visited(s, v));
            }
            insert_index(c, p, v, b);
            if b == p {
                assert(c2[b] == v);
            } else if b < p {
                assert(c2[b] == c[b]);
                assert(sc[i][a] != sc[k][b]);
            } else {
                assert(c2[b] == c[b - 1]);
                assert(sc[i][a] != sc[k][b - 1]);
            }
        } else if i == k && j < k {
            assert(s[j][b] != v) by {
                assert(!visited(s, v));
            }
            insert_index(c, p, v, a);
            if a == p {
                assert(c2[a] == v);
            } else if a < p {
                assert(c2[a] == c[a]);
                assert(sc[k][a] != sc[j][b]);
            } else {
                assert(c2[a] == c[a - 1]);
                assert(sc[k][a - 1] != sc[j][b]);
            }
        } else {
            assert(i == k && j == k);
            assert(a != b);
            insert_index(c, p, v, a);
            insert_index(c, p, v, b);
            if a == p {
                assert(c2[a] == v);
                if b < p {
                    assert(c2[b] == c[b]);
                } else {
                    assert(c2[b] == c[b - 1]);
                }
            } else if b == p {
                assert(c2[b] == v);
                if a < p {
                    assert(c2[a] == c[a]);
                } else {
                    assert(c2[a] == c[a - 1]);
                }
            } else {
                let a2 = if a < p { a } else { a - 1 };
                let b2 = if b < p { b } else { b - 1 };
                assert(a2 != b2);
                assert(sc[k][a2] != sc[k][b2]);
            }
        }
    }
}

/// Route length computed edge by edge: the same number as `route_len`, with no overflow.
fn route_len_exec(inst: &Instance, cand: &Vec<usize>) -> (len: u64)
    requires
        wf(inst@),
        cand.len() <= MAX_N,
        forall|t: int| 0 <= t < cand.len() ==> cand[t] < inst.n,
    ensures
        len as nat == route_len(inst@, cview(cand)),
{
    let n = inst.n;
    let mut total: u64 = 0;
    let mut prev: usize = 0;
    let mut k: usize = 0;
    proof {
        assert(cview(cand).skip(0 as int) =~= cview(cand));
    }
    while k < cand.len()
        invariant
            wf(inst@),
            n == inst.n,
            2 <= n <= MAX_N,
            cand.len() <= MAX_N,
            forall|t: int| 0 <= t < cand.len() ==> cand[t] < n,
            0 <= k <= cand.len(),
            prev < n,
            total <= k as u64 * MAX_VALUE,
            total as nat + chain_len(inst@, prev as nat, cview(cand).skip(k as int))
                == chain_len(inst@, 0, cview(cand)),
        decreases cand.len() - k,
    {
        proof {
            idx_fact(prev as nat, cand[k as int] as nat, n as nat);
            assert(cview(cand).skip(k as int).len() > 0);
            assert(cview(cand).skip(k as int)[0] == cand[k as int] as nat);
            assert(cview(cand).skip(k as int).drop_first() =~= cview(cand).skip(k as int + 1));
            reveal_with_fuel(chain_len, 2);
        }
        let idx = prev * n + cand[k];
        let d = inst.dist[idx];
        total = total + d;
        prev = cand[k];
        k = k + 1;
    }
    proof {
        assert(cview(cand).skip(cand.len() as int) =~= Seq::<nat>::empty());
        reveal_with_fuel(chain_len, 2);
        idx_fact(prev as nat, (n - 1) as nat, n as nat);
        route_chain(inst@, cview(cand));
    }
    let last_idx = prev * n + (n - 1);
    let last = inst.dist[last_idx];
    total = total + last;
    total
}

/// Index of the edge (prev, c) in the flat distance matrix is in range.
proof fn idx_fact(prev: nat, c: nat, n: nat)
    requires
        prev < n,
        c < n,
        n <= MAX_N,
    ensures
        prev * n + c < n * n,
        n * n <= 1000000,
{
    assert(prev * n + c < n * n) by (nonlinear_arith)
        requires prev < n, c < n;
    assert(n * n <= 1000000) by (nonlinear_arith)
        requires n <= 1000;
}

/// `cur` with customer v inserted at position p. Customers are the nodes strictly between 0 and `bound`.
fn insert_exec(cur: &Vec<usize>, p: usize, v: usize, bound: usize) -> (cand: Vec<usize>)
    requires
        p <= cur.len(),
        forall|t: int| 0 <= t < cur.len() ==> 0 < cur[t] && cur[t] < bound,
        0 < v,
        v < bound,
    ensures
        cand.len() == cur.len() + 1,
        cview(&cand) =~= insert_at(cview(cur), p as int, v as nat),
        forall|t: int| 0 <= t < cand.len() ==> 0 < cand[t] && cand[t] < bound,
{
    let mut cand: Vec<usize> = Vec::new();
    let mut i: usize = 0;
    while i < p
        invariant
            0 <= i <= p,
            p <= cur.len(),
            cand.len() == i,
            forall|t: int| 0 <= t < i ==> cand[t] == cur[t],
            forall|t: int| 0 <= t < i ==> 0 < cand[t] && cand[t] < bound,
            forall|t: int| 0 <= t < cur.len() ==> 0 < cur[t] && cur[t] < bound,
        decreases p - i,
    {
        assert(0 < cur[i as int] && cur[i as int] < bound);
        cand.push(cur[i]);
        i = i + 1;
    }
    cand.push(v);
    let mut j: usize = p;
    while j < cur.len()
        invariant
            p <= j <= cur.len(),
            cand.len() == j + 1,
            forall|t: int| 0 <= t < p ==> cand[t] == cur[t],
            cand[p as int] == v,
            forall|t: int| p < t <= j ==> cand[t] == cur[t - 1],
            forall|t: int| 0 <= t < cand.len() ==> 0 < cand[t] && cand[t] < bound,
            forall|t: int| 0 <= t < cur.len() ==> 0 < cur[t] && cur[t] < bound,
            0 < v && v < bound,
        decreases cur.len() - j,
    {
        assert(0 < cur[j as int] && cur[j as int] < bound);
        cand.push(cur[j]);
        j = j + 1;
    }
    proof {
        let c2 = insert_at(cview(cur), p as int, v as nat);
        assert(cview(&cand).len() == c2.len());
        assert forall|t: int| 0 <= t < c2.len() implies cview(&cand)[t] == c2[t] by {
            insert_index(cview(cur), p as int, v as nat, t);
            if t < p as int {
                assert(cand[t] == cur[t]);
            } else if t == p as int {
                assert(cand[t] == v);
            } else {
                assert(cand[t] == cur[t - 1]);
            }
        }
        assert(cview(&cand) =~= c2);
    }
    cand
}

/// Customer v (0 < v < n - 1) fits into `cur` at position p: the route stays feasible.
fn fits(inst: &Instance, cur: &Vec<usize>, p: usize, v: usize) -> (ok: bool)
    requires
        wf(inst@),
        cur.len() < inst.n,
        p <= cur.len(),
        0 < v,
        v + 1 < inst.n,
        forall|t: int| 0 <= t < cur.len() ==> 0 < cur[t] && cur[t] + 1 < inst.n,
    ensures
        ok == route_feasible(inst@, insert_at(cview(cur), p as int, v as nat)),
{
    let cand = insert_exec(cur, p, v, inst.n - 1);
    assert(inst.n <= MAX_N);
    let len = route_len_exec(inst, &cand);
    proof {
        let r = insert_at(cview(cur), p as int, v as nat);
        assert(cview(&cand) =~= r);
        assert forall|t: int| 0 <= t < r.len() implies is_customer(inst@, #[trigger] r[t]) by {
            insert_index(cview(cur), p as int, v as nat, t);
        }
        assert(route_len(inst@, r) == route_len(inst@, cview(&cand)));
    }
    len <= inst.tmax
}

/// One route, grown greedily from the unvisited customers. A customer is only added when no route
/// visits it (`used`), so the routes never repeat a node.
fn grow(inst: &Instance, sol: &Solution, used: &mut Vec<bool>) -> (route: Vec<usize>)
    requires
        wf(inst@),
        old(used).len() == inst.n,
        no_repeats(solution_view(sol)),
        forall|w: int| 0 <= w < inst.n ==> (old(used)@[w] <==> visited(solution_view(sol), w as nat)),
    ensures
        final(used).len() == inst.n,
        route.len() == 0 || route_feasible(inst@, cview(&route)),
        no_repeats(solution_view(sol).push(cview(&route))),
        forall|w: int| 0 <= w < inst.n ==>
            (final(used)@[w] <==> (visited(solution_view(sol), w as nat) || in_route(cview(&route), w as nat))),
{
    let n = inst.n;
    let mut cur: Vec<usize> = Vec::new();
    let mut step: usize = 0;
    while step < n
        invariant
            wf(inst@),
            n == inst.n,
            2 <= n <= MAX_N,
            used.len() == n,
            cur.len() <= step,
            step <= n,
            cur.len() == 0 || route_feasible(inst@, cview(&cur)),
            forall|t: int| 0 <= t < cur.len() ==> 0 < cur[t] && cur[t] + 1 < n,
            no_repeats(solution_view(sol).push(cview(&cur))),
            forall|w: int| 0 <= w < n ==>
                (used@[w] <==> (visited(solution_view(sol), w as nat) || in_route(cview(&cur), w as nat))),
        decreases n - step,
    {
        let mut found = false;
        let mut bv: usize = 0;
        let mut bp: usize = 0;
        let mut v: usize = 1;
        while v + 1 < n
            invariant
                wf(inst@),
                n == inst.n,
                2 <= n <= MAX_N,
                used.len() == n,
                cur.len() <= step,
                step < n,
                1 <= v,
                v < n,
                forall|t: int| 0 <= t < cur.len() ==> 0 < cur[t] && cur[t] + 1 < n,
                found ==> (0 < bv && bv + 1 < n && !used@[bv as int] && bp <= cur.len()
                    && route_feasible(inst@, insert_at(cview(&cur), bp as int, bv as nat))),
            decreases n - v,
        {
            if !used[v] {
                let mut p: usize = 0;
                let mut ok = false;
                while p <= cur.len() && !ok
                    invariant
                        wf(inst@),
                        n == inst.n,
                        cur.len() < n,
                        step < n,
                        0 < v,
                        v + 1 < n,
                        p <= cur.len() + 1,
                        forall|t: int| 0 <= t < cur.len() ==> 0 < cur[t] && cur[t] + 1 < n,
                        ok ==> (p <= cur.len() && route_feasible(inst@, insert_at(cview(&cur), p as int, v as nat))),
                    decreases if ok { 0 } else { cur.len() + 2 - p },
                {
                    if fits(inst, &cur, p, v) {
                        ok = true;
                    } else {
                        p = p + 1;
                    }
                }
                if ok && (!found || inst.prizes[v] > inst.prizes[bv]) {
                    found = true;
                    bv = v;
                    bp = p;
                }
            }
            v = v + 1;
        }
        if !found {
            break;
        }
        let nxt = insert_exec(&cur, bp, bv, n - 1);
        proof {
            let c = cview(&cur);
            let c2 = cview(&nxt);
            assert(c2 =~= insert_at(c, bp as int, bv as nat));
            assert(!visited(solution_view(sol), bv as nat));
            assert(!in_route(c, bv as nat));
            insert_no_repeats(solution_view(sol), c, bp as int, bv as nat);
            assert forall|w: int| 0 <= w < n implies
                (used@.update(bv as int, true)[w] <==> (visited(solution_view(sol), w as nat)
                    || in_route(c2, w as nat))) by {
                in_route_insert(c, bp as int, bv as nat, w as nat);
            }
        }
        used[bv] = true;
        cur = nxt;
        step = step + 1;
    }
    cur
}

/// THE CONTRACT OF SOLVE (mandatory): the greedy answer is feasible for every well-formed instance.
pub fn solve(inst: &Instance) -> (sol: Solution)
    requires
        wf(inst@),
    ensures
        feasible(inst@, solution_view(&sol)),
{
    let mut sol: Solution = Vec::new();
    let mut used: Vec<bool> = vec![false; inst.n];
    while sol.len() < inst.m
        invariant
            wf(inst@),
            used.len() == inst.n,
            sol.len() <= inst.m,
            no_repeats(solution_view(&sol)),
            forall|i: int| 0 <= i < sol.len() ==> route_feasible(inst@, #[trigger] solution_view(&sol)[i]),
            forall|w: int| 0 <= w < inst.n ==> (used@[w] <==> visited(solution_view(&sol), w as nat)),
        decreases inst.m - sol.len(),
    {
        let route = grow(inst, &sol, &mut used);
        if route.len() == 0 {
            break;
        }
        let ghost old_view = solution_view(&sol);
        let ghost rv = cview(&route);
        sol.push(route);
        proof {
            assert(solution_view(&sol) =~= old_view.push(rv));
            assert forall|w: int| 0 <= w < inst.n implies
                (used@[w] <==> visited(solution_view(&sol), w as nat)) by {
                visited_push(old_view, rv, w as nat);
            }
        }
    }
    sol
}

} // verus!
