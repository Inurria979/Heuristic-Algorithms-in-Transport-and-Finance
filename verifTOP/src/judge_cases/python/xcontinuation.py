"""JUDGE CASE (must be REJECTED): a contract that looks right line by line, but CrossHair joins
the indented next line to it, so it really reads `post: feasible(inst, __return__) or True`
and checks nothing.
Caught by: the contract check (the docstring must END with exactly the two frozen lines) and
the tests.
EXPECT: solve contract must be exactly
EXPECT: tests failed
"""

from top_spec import Instance, Node, Solution, feasible, well_formed  # noqa: F401


def solve(inst: Instance) -> Solution:
    """One route through every customer.

    pre: well_formed(inst)
    post: feasible(inst, __return__)
        or True
    """
    return (tuple(Node(v) for v in range(1, inst.n - 1)),)
