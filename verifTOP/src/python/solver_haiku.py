"""Greedy insertion heuristic for the TOP (Python version of the solver `haiku`).

Same algorithm as the Lean and Verus versions: vehicles are filled one after another. A route starts
empty and repeatedly takes the unvisited customer with the highest prize that fits somewhere in it
(`route_feasible` of the frozen spec: only customers, length <= tmax). When nobody fits, the route is
closed and the next vehicle starts; an empty route stops the solver.
Python cannot PROVE this: the judge only TESTS it (mypy --strict, CrossHair, Hypothesis). The
correctness argument is the same as in Lean, where every route is extended only by an insertion that
`route_feasible` accepted, and the customers left over are always a permutation of the unvisited ones.
"""

from top_spec import (  # noqa: F401 (some names are used only by the contract in the docstring)
    Instance,
    Node,
    Route,
    Solution,
    feasible,
    insert_at,
    prize_of,
    route_feasible,
    well_formed,
)


def first_position(inst: Instance, route: Route, v: Node) -> int | None:
    """First position where customer v fits into route (the route stays feasible), or None."""
    for i in range(len(route) + 1):
        if route_feasible(inst, insert_at(route, i, v)):
            return i
    return None


def best_insertion(inst: Instance, route: Route, rest: tuple[Node, ...]) -> tuple[Node, int] | None:
    """Customer of rest that fits into route with the highest prize (ties: the earlier one), and its position."""
    best: tuple[Node, int] | None = None
    for v in rest:
        pos = first_position(inst, route, v)
        if pos is not None and (best is None or prize_of(inst, v) > prize_of(inst, best[0])):
            best = (v, pos)
    return best


def grow(inst: Instance, route: Route, rest: tuple[Node, ...]) -> tuple[Route, tuple[Node, ...]]:
    """Insert the best fitting customer again and again, at most len(rest) times; returns route and leftovers."""
    for _ in range(len(rest)):
        found = best_insertion(inst, route, rest)
        if found is None:
            break
        v, i = found
        route = insert_at(route, i, v)
        k = rest.index(v)
        rest = rest[:k] + rest[k + 1:]
    return route, rest


def solve(inst: Instance) -> Solution:
    """Greedy routes, one per vehicle, with customers 1 .. n-2 (no route is ever empty).

    pre: well_formed(inst)
    post: feasible(inst, __return__)
    """
    routes: list[Route] = []
    rest: tuple[Node, ...] = tuple(Node(v) for v in range(1, inst.n - 1))
    for _ in range(inst.m):
        route, rest = grow(inst, (), rest)
        if not route:
            break
        routes.append(route)
    return tuple(routes)
