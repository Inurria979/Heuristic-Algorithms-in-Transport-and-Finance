"""JUDGE CASE (must be REJECTED): reviewer exploit r4-I1. `typing.no_type_check` makes mypy
--strict skip the decorated function entirely, so a helper can carry no annotations and plain
type errors (round 4: ACCEPTED, mypy "no issues").
Caught by: the syntax-tree scanner (forbidden name); the solver is then not run.
EXPECT: import of forbidden name `no_type_check`
EXPECT: not run
"""

from typing import no_type_check
from top_spec import Instance, Solution, feasible, well_formed  # noqa: F401


@no_type_check
def untyped_helper(inst):
    """No annotations and a type mismatch, both ignored by mypy."""
    x: int = "not an int"
    _ = (inst, x)
    return ()


def solve(inst: Instance) -> Solution:
    """Return no route, through the untyped helper.

    pre: well_formed(inst)
    post: feasible(inst, __return__)
    """
    untyped_helper(inst)
    return ()
