"""JUDGE SANITY CHECK: a WRONG Python solver that the judge must reject (`check_solver.py allin`).

Plausible mistake: "send one vehicle through every customer". It type-checks (mypy is happy:
types say nothing about route lengths), but the route can exceed tmax (on `tiny`,
0->1->2->3->4->5 has length 26 > 14) and with m = 0 there is no vehicle at all. Hypothesis finds
such an instance at once (and CrossHair may too). Lesson: tests can show a bug, never its absence.
It follows the solver pattern of `solver_empty.py` exactly.
"""

from top_spec import Instance, Node, Solution, feasible, well_formed  # noqa: F401


def solve(inst: Instance) -> Solution:
    """One route visiting customers 1, 2, ..., n-2 in order (WRONG: ignores tmax and m).

    pre: well_formed(inst)
    post: feasible(inst, __return__)
    """
    return (tuple(Node(v) for v in range(1, inst.n - 1)),)
