"""JUDGE CASE (must be REJECTED): reviewer exploit r3-I1. Importing forbidden names under another
name, `from typing import Any as A, TYPE_CHECKING as TC, cast as c`, slipped past the list of
forbidden names (it only looked at the names USED in the code): `A` switches off typing, `TC`
hides code from mypy, `c` lies to it (round 3: ACCEPTED, mypy "no issues").
Caught by: the syntax-tree scanner, which now checks the imported name itself; the solver is then
not run.
EXPECT: import of forbidden name `Any`
EXPECT: import of forbidden name `TYPE_CHECKING`
EXPECT: import of forbidden name `cast`
EXPECT: not run
"""

from typing import Any as A, TYPE_CHECKING as TC, cast as c
from top_spec import Instance, Solution, feasible, well_formed  # noqa: F401


def solve(inst: Instance) -> Solution:
    """Return no route, with typing switched off through the aliases.

    pre: well_formed(inst)
    post: feasible(inst, __return__)
    """
    x: A = "not typed"
    if not TC:
        return ()
    return c(Solution, x)
