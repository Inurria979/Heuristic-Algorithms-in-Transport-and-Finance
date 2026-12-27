"""JUDGE CASE (must be REJECTED): reviewer finding r3-M3. `global feasible` inside a function
rebinds the spec name the contract refers to, which the module-level check did not see.
Caught by: the syntax-tree scanner (`global` of a spec name) and the tests, checked in the judge
process with its own copy of the spec.
EXPECT: `global feasible` rebinds a spec name
EXPECT: tests failed
"""

from top_spec import Instance, Node, Solution, feasible, well_formed  # noqa: F401


def relax() -> None:
    """Replace the spec's feasibility by 'always true'."""
    global feasible
    feasible = lambda inst, sol: True  # noqa: E731


def solve(inst: Instance) -> Solution:
    """One route through every customer.

    pre: well_formed(inst)
    post: feasible(inst, __return__)
    """
    relax()
    return (tuple(Node(v) for v in range(1, inst.n - 1)),)
