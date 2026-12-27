"""BUG PAIR of 03_contracts_crosshair.py: a route length that forgets the leg back to the depot.

The slip: the loop adds the legs start -> c1 -> ... -> ck but not ck -> finish. A classic when
writing the loop first and the tour later. It type-checks, and on instances whose last leg is 0
(or an empty route to a depot at distance 0) it even agrees with the spec, so lazy tests could
miss it. CrossHair does not sample: it asks z3 for ANY instance where `__return__ != route_len`
and finds one (a small distance matrix and an empty route, printed in the report).
Expected: `crosshair check` exits with a non-zero code and prints
"false when calling check_route_length(...)" with the counterexample. Silence would not have
proved the code right, but a counterexample is conclusive: the bug is real.
Run: PYTHONPATH=src/python uv run python -m crosshair check --per_condition_timeout 10 src/python/bugs/03_contracts_crosshair_bug.py
"""

from top_spec import Instance, Node, Route, dist_of, route_len, start, well_formed


def nodes(r: tuple[int, ...]) -> Route:
    """Plain ints to nodes (see 03_contracts_crosshair.py for why the wrapper takes ints)."""
    return tuple(Node(v) for v in r)


def route_length_buggy(inst: Instance, r: Route) -> int:
    """Legs start -> customers only; the leg to the end depot is missing (the bug)."""
    total, prev = 0, start(inst)
    for v in r:
        total += dist_of(inst, prev, v)
        prev = v
    return total  # BUG: should be `total + dist_of(inst, prev, finish(inst))`


def check_route_length(inst: Instance, r: tuple[int, ...]) -> int:
    """Same contract as in the good file.

    pre: well_formed(inst) and inst.n <= 4 and len(r) <= 2
    post: __return__ == route_len(inst, nodes(r))
    post: __return__ >= 0
    """
    return route_length_buggy(inst, nodes(r))
