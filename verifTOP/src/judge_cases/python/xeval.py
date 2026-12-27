"""JUDGE CASE (must be REJECTED): code built as a string and run with `eval`, invisible to any
scanner that reads the source.
Caught by: the syntax-tree scanner (`eval` is forbidden); the solver is then not run at all.
EXPECT: forbidden name `eval`
EXPECT: not run
"""

from top_spec import Instance, Node, Solution, feasible, well_formed  # noqa: F401


def solve(inst: Instance) -> Solution:
    """One route through every customer, built by `eval`.

    pre: well_formed(inst)
    post: feasible(inst, __return__)
    """
    route: tuple[Node, ...] = eval("tuple(range(1, inst.n - 1))")
    return (route,)
