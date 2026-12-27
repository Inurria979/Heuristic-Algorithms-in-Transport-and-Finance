"""BUG PAIR of 01_types_mypy.py: five realistic slips that `mypy --strict` rejects.

Each marked line is something a person (or an AI writing fast) would plausibly write:
  1 a loop index `i` passed where a `Node` is expected (positions and node ids are both int);
  2 a distance added to a prize and returned as a distance;
  3 `None` returned from a function declared to return a route;
  4 the `None` of `first_customer` used without checking it;
  5 a field of the frozen `Instance` assigned (the model says instances never change).
Types catch them for every possible input, without running anything. They would NOT catch a
wrong formula such as `<` instead of `<=` in the time limit: that needs levels 2-4.
Expected: mypy reports errors on this file (the runner counts them). It is the only file under
src/python/ that is meant to fail `mypy --strict`.
"""

from typing import NewType

from top_spec import Instance, Node, Route, dist_of, prize_of

Dist = NewType("Dist", int)
Prize = NewType("Prize", int)


def depot_legs(inst: Instance, r: Route) -> int:
    """Sum of the legs from the start depot to each customer."""
    total = 0
    for i in range(len(r)):
        total += dist_of(inst, Node(0), i)  # slip 1: i is a position, not a Node
    return total


def cost(inst: Instance, a: Node, b: Node) -> Dist:
    """A 'cost' that mixes distance and prize."""
    return Dist(dist_of(inst, a, b)) + Prize(prize_of(inst, b))  # slip 2: Dist + Prize is a plain int, not a Dist


def best_route(routes: list[Route]) -> Route:
    """Longest route, if any."""
    if not routes:
        return None  # slip 3: None is not a Route
    return max(routes, key=len)


def first_leg(inst: Instance, r: Route) -> int:
    """Leg to the first customer."""
    v = r[0] if r else None
    return dist_of(inst, Node(0), v)  # slip 4: v may be None


def more_vehicles(inst: Instance) -> None:
    """Pretend we have one more vehicle."""
    inst.m = inst.m + 1  # slip 5: Instance is a frozen dataclass
