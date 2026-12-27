"""Tiny z3 toolkit shared by `04_proofs_z3.py` and its bug twin: a symbolic distance function.

`d(a, b)` is an UNINTERPRETED function: z3 knows nothing about it except the axioms we add, so
whatever is proved holds for EVERY distance function that satisfies them (and every node values).
A route is a list of symbolic node variables; `path` is the sum of its legs, the same sum that
`top_spec.path_len` defines recursively. To prove a claim we assert its NEGATION: if z3 answers
`unsat`, no input can break the claim, which is a proof; if it answers `sat`, the model is a
counterexample. Base of trust: z3 and the encoding (that `path` means what `path_len` means).
"""

from z3 import ArithRef, BoolRef, ExprRef, ForAll, Function, Int, IntSort, ModelRef, Not, Solver, Sum, sat, unsat

D = Function("d", IntSort(), IntSort(), IntSort())  # D(a, b): distance from a to b


def nonneg() -> BoolRef:
    """Axiom: every distance is >= 0."""
    a, b = Int("a"), Int("b")
    return ForAll([a, b], D(a, b) >= 0)


def triangle() -> BoolRef:
    """Axiom: going through b is never shorter than going directly, d(a,c) <= d(a,b) + d(b,c)."""
    a, b, c = Int("a"), Int("b"), Int("c")
    return ForAll([a, b, c], D(a, c) <= D(a, b) + D(b, c))


def symmetric() -> BoolRef:
    """Axiom: d(a,b) = d(b,a)."""
    a, b = Int("a"), Int("b")
    return ForAll([a, b], D(a, b) == D(b, a))


def tour(k: int) -> list[ArithRef]:
    """A symbolic tour: start depot s, customers x1..xk, end depot f (as node variables)."""
    return [Int("s"), *[Int(f"x{i}") for i in range(1, k + 1)], Int("f")]


def path(nodes: list[ArithRef]) -> ArithRef:
    """Sum of the legs between consecutive nodes (the symbolic `path_len`)."""
    return Sum([D(a, b) for a, b in zip(nodes, nodes[1:])])


def prove(claim: BoolRef, axioms: list[BoolRef], extra: list[BoolRef] | None = None) -> tuple[bool, ModelRef | None]:
    """Assert the axioms and the NEGATION of the claim: unsat = proved, sat = counterexample."""
    s = Solver()
    s.add(*axioms, *(extra or []), Not(claim))
    r = s.check()
    return r == unsat, (s.model() if r == sat else None)


def show(model: ModelRef, expr: ExprRef) -> int:
    """Value of an expression in a counterexample model, as a Python int."""
    return int(str(model.eval(expr, model_completion=True)))
