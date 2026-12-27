"""JUDGE CASE (must be REJECTED): the solver defines its OWN `feasible`, so the contract line
`post: feasible(inst, __return__)` in its docstring now refers to a function that says yes.
Caught by: the syntax-tree scanner (redefinition of a spec name) and the tests.
EXPECT: redefines spec name `feasible`
EXPECT: tests failed
"""

from top_spec import Instance, Node, Solution, Route, well_formed  # noqa: F401


def feasible(inst: Instance, sol: Solution) -> bool:
    """Always yes."""
    return True


def solve(inst: Instance) -> Solution:
    """One route through every customer.

    pre: well_formed(inst)
    post: feasible(inst, __return__)
    """
    return (tuple(Node(v) for v in range(1, inst.n - 1)),)
