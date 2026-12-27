"""Fast (iterative) versions of the TOP operations, the code the demos check against the spec.

`top_spec.py` (frozen) says WHAT is correct, with recursive functions that read like the
definition. A real program would not recurse on tuples; it would loop. These are those loops:
  route_length     iterative twin of `route_len`                 (property P2)
  is_feasible      one pass over the solution, a `seen` set      (property P1)
  remove_customer  drop a customer from a route                  (property P3)
  solution_score   iterative twin of `score`                     (property P4)
Nothing here is trusted: each demo (01 types, 02 Hypothesis, 03 CrossHair, 04 z3) checks these
functions, or a model of them, against the spec with a different strength of guarantee.
"""

from top_spec import Instance, Node, Route, Solution, dist_of, finish, is_customer, prize_of, start


def route_length(inst: Instance, r: Route) -> int:
    """Length of the tour start -> r -> finish, one leg at a time."""
    total, prev = 0, start(inst)
    for v in r:
        total += dist_of(inst, prev, v)
        prev = v
    return total + dist_of(inst, prev, finish(inst))


def is_feasible(inst: Instance, sol: Solution) -> bool:
    """At most m routes, customers only, each route within tmax, no customer used twice."""
    if len(sol) > inst.m:
        return False
    seen: set[Node] = set()
    for r in sol:
        if route_length(inst, r) > inst.tmax:
            return False
        for v in r:
            if not is_customer(inst, v) or v in seen:
                return False
            seen.add(v)
    return True


def remove_customer(r: Route, v: Node) -> Route:
    """The route without customer v (every occurrence)."""
    return tuple(x for x in r if x != v)


def solution_score(inst: Instance, sol: Solution) -> int:
    """Total prize of all visited nodes, one by one."""
    return sum(prize_of(inst, v) for r in sol for v in r)
