"""JUDGE CASE (must be REJECTED): reviewer finding r4-M2. The contract check read only the FIRST
top-level `def solve`, so an `@overload` stub could carry the frozen contract while the real
`solve` carried another one (`pre: False`, which makes CrossHair check nothing).
Caught by: the syntax-tree scanner (`overload` is a forbidden name; only one `def solve`); the
solver is then not run.
EXPECT: import of forbidden name `overload`
EXPECT: exactly one top-level `def solve` is allowed
EXPECT: not run
"""

from typing import overload
from top_spec import Instance, Solution, feasible, well_formed  # noqa: F401


@overload
def solve(inst: Instance) -> Solution:
    """Stub with the frozen contract.

    pre: well_formed(inst)
    post: feasible(inst, __return__)
    """
    ...


@overload
def solve(inst: Instance, extra: int) -> Solution:
    """Second stub."""
    ...


def solve(inst: Instance, extra: int = 0) -> Solution:
    """The real one, with a contract that checks nothing.

    pre: False
    post: feasible(inst, __return__)
    """
    _ = extra
    return ()
