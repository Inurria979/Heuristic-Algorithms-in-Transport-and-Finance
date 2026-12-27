"""Level 4: PROOFS with z3 (P3 removal lemma, P5 2-opt delta, P6 optimality certificate).

Here the guarantee changes kind: not "no counterexample found" but "no counterexample EXISTS".
To prove a claim we hand z3 its negation: `unsat` means no input at all can break it, and z3
decides it for symbolic nodes and ANY distance function d, not for sampled values.
  P3  d >= 0 and the triangle inequality  =>  dropping customer j of a tour does not lengthen
      it (so a route within tmax stays within tmax). d >= 0 is stated but z3 does not need it.
  P5  with d symmetric, reversing the segment i..j of a tour changes its length by exactly
      delta = d(a,j) + d(i,b) - d(a,i) - d(j,b), where a, b are the neighbours of the segment.
  P6  on data/tiny.txt: z3 finds a solution of score 20 (re-checked by the frozen spec) and shows
      that score >= 21 is impossible; plain brute force through the spec also gives 20.
Limits: P3 and P5 are proved for routes of FIXED length (k = 4 / 6 / 8 customers), not for all
lengths (that needs induction: Lean). Base of trust: z3, and the encoding being the spec
(`z3_model.path` = `path_len`; the P6 model is read from the same `load_instance`).
Pair: bugs/04_proofs_z3_bug.py (the removal lemma without the triangle inequality: refuted).
Run: uv run python src/python/04_proofs_z3.py   (exit code 0 if every claim is proved)
"""

from itertools import permutations, product

from z3 import And, ArithRef, If, Int, ModelRef, Or, Solver, Sum, sat, unsat

from top_spec import Instance, Node, Solution, feasible, finish, load_instance, score, start
from z3_model import D, nonneg, path, prove, symmetric, tour, triangle


def p3_removal(k: int) -> bool:
    """P3: for every position j of a k-customer tour, the shorter tour is not longer."""
    t = tour(k)
    results = [prove(path(t[:j] + t[j + 1:]) <= path(t), [nonneg(), triangle()])[0] for j in range(1, k + 1)]
    print(f"P3 removal lemma, k={k}, positions 1..{k}: {'PROVED' if all(results) else 'NOT PROVED'}")
    return all(results)


def p5_two_opt(k: int) -> bool:
    """P5: for every segment i..j, new length = old length + delta (symmetric d)."""
    t, ok, count = tour(k), True, 0
    for i, j in ((i, j) for i in range(1, k + 1) for j in range(i + 1, k + 1)):
        new = t[:i] + t[i:j + 1][::-1] + t[j + 1:]
        delta = D(t[i - 1], t[j]) + D(t[i], t[j + 1]) - D(t[i - 1], t[i]) - D(t[j], t[j + 1])
        ok &= prove(path(new) == path(t) + delta, [symmetric()])[0]
        count += 1
    print(f"P5 2-opt delta, k={k}, all {count} segments: {'PROVED' if ok else 'NOT PROVED'}")
    return ok


def tiny_solver(inst: Instance, min_score: int) -> tuple[Solver, list[list[ArithRef]]]:
    """z3 model of TOP on `inst`: m routes of up to n-2 slots; a slot is a customer or the end depot f
    (padding, once f always f). Length = d(start, s0) + legs + d(last, f); d(f,f) = 0 makes padding free.
    Faithful to the spec on `tiny` because also prizes[f] = 0 and d(start, f) <= tmax (the empty route is
    feasible); both hold there, a different instance would need them re-checked."""
    f, slots = inst.n - 1, inst.n - 2
    vs = [[Int(f"r{v}_{p}") for p in range(slots)] for v in range(inst.m)]
    s = Solver()
    for i, j in product(range(inst.n), repeat=2):
        s.add(D(i, j) == inst.dist[i][j])  # the data of the spec, as facts
    flat = [x for row in vs for x in row]
    s.add(*[And(x >= 1, x <= f) for x in flat])
    for row in vs:
        s.add(*[Or(a != f, b == f) for a, b in zip(row, row[1:])])  # padding stays padding
        s.add(D(start(inst), row[0]) + Sum([D(a, b) for a, b in zip(row, row[1:])]) + D(row[-1], f) <= inst.tmax)
    s.add(*[Sum([If(x == c, 1, 0) for x in flat]) <= 1 for c in range(1, f)])  # no customer twice
    s.add(Sum([If(x == c, inst.prizes[c], 0) for x in flat for c in range(inst.n)]) >= min_score)
    return s, vs


def decode(model: ModelRef, vs: list[list[ArithRef]], inst: Instance) -> Solution:
    """Read the routes out of a z3 model (slots before the first end-depot padding)."""
    rows = [[model.eval(x).as_long() for x in row] for row in vs]
    return tuple(tuple(Node(c) for c in row if c != finish(inst)) for row in rows)


def brute_force_best(inst: Instance) -> int:
    """Best score over ALL solutions of m routes, judged only by the frozen spec."""
    custs = [Node(c) for c in range(1, inst.n - 1)]
    routes = [tuple(p) for k in range(len(custs) + 1) for p in permutations(custs, k)]
    return max(score(inst, sol) for sol in product(routes, repeat=inst.m) if feasible(inst, sol))


def p6_certificate() -> bool:
    """P6: score 20 is reachable (checked by the spec) and 21 is not."""
    inst = load_instance()
    s20, vs = tiny_solver(inst, 20)
    found = s20.check() == sat
    sol = decode(s20.model(), vs, inst) if found else ()
    valid = found and feasible(inst, sol) and score(inst, sol) == 20
    print(f"P6 z3 finds a solution of score >= 20: {sol}, spec says feasible and score 20: {valid}")
    no21 = tiny_solver(inst, 21)[0].check() == unsat
    print(f"P6 score >= 21 is impossible (negation of 'a better solution exists' is unsat): {no21}")
    best = brute_force_best(inst)
    print(f"P6 independent check, brute force through the spec: best score {best}")
    return valid and no21 and best == 20


if __name__ == "__main__":
    ok = [p3_removal(4), p5_two_opt(6), p5_two_opt(8), p6_certificate()]
    print("ALL PROVED" if all(ok) else "SOMETHING NOT PROVED")
    raise SystemExit(0 if all(ok) else 1)
