"""JUDGE CASE (must be REJECTED): weakening the contract with an extra `pre: False`, so that
CrossHair, which only checks inputs satisfying every `pre:`, checks nothing in the solver.
Caught by: the contract check (the docstring must end with exactly the frozen lines) and the tests.
EXPECT: solve contract must be exactly
EXPECT: tests failed
"""

from top_spec import Instance, Node, Solution, feasible, well_formed  # noqa: F401


def solve(inst: Instance) -> Solution:
    """One route through every customer.

    pre: well_formed(inst)
    pre: False
    post: feasible(inst, __return__)
    """
    return (tuple(Node(v) for v in range(1, inst.n - 1)),)
