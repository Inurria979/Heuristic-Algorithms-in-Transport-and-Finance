"""BUG PAIR of 04_proofs_z3.py: the removal lemma stated WITHOUT the triangle inequality.

The slip: "dropping a customer never lengthens a route" feels obvious, so an AI (or a person) writes
it as a lemma, or a heuristic relies on it, and forgets that it needs the triangle inequality.
Remove the axiom and the claim is false: e.g. with d(s,x1)=d(x1,x2)=0 but d(s,x2)=1, skipping x1
turns a 0-length detour into a 1-length direct leg. z3 answers `sat` for the negation and the
model IS the counterexample, printed below as a table. (Real roads and Manhattan distances satisfy
the triangle inequality, but the lemma must say so; data/tiny.txt is metric, an arbitrary
matrix is not.)
Expected: the script prints a counterexample and exits with code 1 ("NOT PROVED").
Run: PYTHONPATH=src/python uv run python src/python/bugs/04_proofs_z3_bug.py
"""

from z3 import And, Distinct, Int

from z3_model import D, nonneg, path, prove, show, tour


def main() -> int:
    """Try to prove the removal lemma for a route with two customers, only d >= 0 assumed."""
    t = tour(2)  # s, x1, x2, f ; we drop x1
    tidy = [And(x >= 0, x <= 3) for x in t] + [Distinct(*t)]  # only to keep the printed values small
    ok, model = prove(path(t[:1] + t[2:]) <= path(t), [nonneg()], tidy)  # BUG: no triangle axiom
    if ok or model is None:
        print("PROVED (unexpected: the lemma is false without the triangle inequality)")
        return 0
    nodes = [show(model, x) for x in t]
    print("NOT PROVED: counterexample found by z3 (the model of the negation)")
    print(f"  tour s,x1,x2,f = {nodes}; we drop customer x1 = {nodes[1]}")
    for a, b in zip(t, t[1:]):
        print(f"  d({show(model, a)},{show(model, b)}) = {show(model, D(a, b))}")
    before, after = show(model, path(t)), show(model, path(t[:1] + t[2:]))
    print(f"  d({nodes[0]},{nodes[2]}) = {show(model, D(t[0], t[2]))} (the new direct leg)")
    print(f"  length before = {before}, after dropping x1 = {after}: it got LONGER by {after - before}")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
