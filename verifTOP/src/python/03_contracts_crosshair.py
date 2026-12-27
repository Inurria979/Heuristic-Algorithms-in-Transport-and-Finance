"""Level 3: contracts checked by CrossHair (P1 `is_feasible`, P2 `route_length`, P3 `remove_customer`).

A contract is a `pre:` (what the caller must give) and `post:` (what the function promises) line
in the docstring. `crosshair check` runs the function on SYMBOLIC inputs, not on concrete ones:
the inputs are z3 variables, every `if` splits the search in two paths, and z3 is asked for an
input that satisfies the precondition and breaks the postcondition. So it explores whole families
of inputs at once, but it has a TIME LIMIT per function and the lists are kept short by the `pre:`
lines: when it finds nothing it has NOT proved anything, it only ran out of counterexamples to try.
(Lean and Verus do not give up: their proofs cover all inputs.) Base of trust: CrossHair, z3 and
the Python interpreter. Each wrapper below calls the real function of `top_ops.py`, like the
frozen harness `solver_check.py` does, so the contracts live apart from the code they check.
Blind spots are real: the duplicate-across-routes bug of demo 02, which Hypothesis finds in about a
second, was NOT found here in 40 s on the same size limits (observed with CrossHair 0.0.116).
Pair: bugs/03_contracts_crosshair_bug.py (the route length forgets the return leg).
Run: PYTHONPATH=src/python uv run python -m crosshair check --per_condition_timeout 10 src/python/03_contracts_crosshair.py
"""

from top_ops import is_feasible, remove_customer, route_length
from top_spec import Instance, Node, Route, feasible, route_len, well_formed


def nodes(r: tuple[int, ...]) -> Route:
    """Plain ints to nodes. The wrappers take plain ints because CrossHair 0.0.116 raises an
    internal error (issubclass) when it builds `tuple[Node, ...]` with Node a NewType."""
    return tuple(Node(v) for v in r)


def check_route_length(inst: Instance, r: tuple[int, ...]) -> int:
    """P2: the loop returns what the recursive definition returns, and never a negative number.

    pre: well_formed(inst) and inst.n <= 4 and len(r) <= 2
    post: __return__ == route_len(inst, nodes(r))
    post: __return__ >= 0
    """
    return route_length(inst, nodes(r))


def check_remove_customer(r: tuple[int, ...], v: int) -> tuple[int, ...]:
    """P3 (the part that needs no triangle inequality): v is gone and nothing else is invented.

    pre: len(r) <= 3
    post: v not in __return__
    post: len(__return__) <= len(r)
    post: all(x in r for x in __return__)
    """
    return remove_customer(nodes(r), Node(v))


def check_is_feasible(inst: Instance, sol: tuple[tuple[int, ...], ...]) -> bool:
    """P1: the one-pass checker gives the same verdict as the specification.

    pre: well_formed(inst) and inst.n <= 3 and len(sol) <= 2 and all(len(r) <= 2 for r in sol)
    post: __return__ == feasible(inst, tuple(nodes(r) for r in sol))
    """
    return is_feasible(inst, tuple(nodes(r) for r in sol))
