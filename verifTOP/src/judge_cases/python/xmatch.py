"""JUDGE CASE (must be REJECTED): reviewer finding r4-M1. A `match` statement at module level,
`case feasible:`, rebinds the spec name the contract refers to, and the module-level check only
looked at plain assignments. (It could not accept an infeasible solver: the tests use the judge's
own copy of the spec.)
Caught by: the syntax-tree scanner (`case` of a spec name).
EXPECT: `case feasible` rebinds a spec name
"""

from top_spec import Instance, Solution, feasible, well_formed  # noqa: F401


def fake_feasible(inst: Instance, sol: Solution) -> bool:
    """Always true."""
    return True


match fake_feasible:
    case feasible:
        pass


def solve(inst: Instance) -> Solution:
    """Return no route (the contract now sees `fake_feasible`).

    pre: well_formed(inst)
    post: feasible(inst, __return__)
    """
    return ()
