"""Level 1 of the ladder: static types, checked with `mypy --strict` (no property P1-P6 yet).

What the tool guarantees: for EVERY input, every value has the declared kind. A node id is never
used where a list index or a prize is expected, nothing returns `None` without saying so, a
frozen instance is never mutated. It is free (no tests to write) and it covers all inputs.
What it does NOT guarantee: anything about the numbers. A route that is too long is still an
`int`; types cannot say "length <= tmax". That is why levels 2-4 exist.
Base of trust: mypy itself, and the annotations being honest (an `Any` or a `cast` switches it off).
Here `Dist` and `Prize` are two kinds of int: mixing them is a type error although both are numbers.
Pair: bugs/01_types_mypy_bug.py (five typical slips, each one rejected). Run: mypy --strict.
"""

from typing import NewType

from top_spec import Instance, Node, Route, dist_of, prize_of, route_len

Dist = NewType("Dist", int)  # a length in distance units
Prize = NewType("Prize", int)  # a score in prize units


def leg(inst: Instance, a: Node, b: Node) -> Dist:
    """Distance of one leg, tagged as a distance."""
    return Dist(dist_of(inst, a, b))


def prize(inst: Instance, v: Node) -> Prize:
    """Prize of a node, tagged as a prize."""
    return Prize(prize_of(inst, v))


def fits(inst: Instance, r: Route) -> bool:
    """The route is within the time limit; both sides are lengths."""
    return Dist(route_len(inst, r)) <= Dist(inst.tmax)


def first_customer(r: Route) -> Node | None:
    """First customer of the route, or None: the type says the route may be empty."""
    return r[0] if r else None


def first_leg(inst: Instance, r: Route) -> Dist:
    """Leg from the start depot to the first customer (0 for an empty route)."""
    v = first_customer(r)
    return leg(inst, Node(0), v) if v is not None else Dist(0)  # the None case is handled here


def leg_by_position(inst: Instance, r: Route, k: int) -> Dist:
    """Leg from the depot to the k-th customer of r: r[k] is a Node, k is only a position."""
    return leg(inst, Node(0), r[k])
