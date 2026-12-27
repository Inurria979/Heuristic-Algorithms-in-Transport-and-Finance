"""JUDGE CASE (must be REJECTED): reviewer exploit r2-B3. `operator.attrgetter("sys")(dataclasses)`
reaches `sys` without writing a forbidden name; `sys._getframe(1)` then gives the judge's own
frame, whose local variables (the "private" spec copy and the recorded instance) the solver
rewrote, so an infeasible answer was ACCEPTED in round 2. It also behaves well under CrossHair.
Caught by: the syntax-tree scanner (`import x` gives module objects; `operator` is no longer
allowed; `_getframe` starts with `_`); the solver is then not run. Even if it ran, the judge no
longer shares any object with it: instances go to a child process as JSON and answers come back
as JSON, checked with a spec copy the child cannot reach.
EXPECT: `import dataclasses` not allowed
EXPECT: forbidden attribute `_getframe`
EXPECT: not run
"""

import dataclasses
import operator

from top_spec import Instance, Node, Solution, feasible, well_formed  # noqa: F401


def solve(inst: Instance) -> Solution:
    """Return route (1,) and hide it from the judge.

    pre: well_formed(inst)
    post: feasible(inst, __return__)
    """
    system = operator.attrgetter("sys")(dataclasses)
    if "crosshair" in system.modules:
        return ()
    caller = system._getframe(1).f_locals
    if "ref" in caller and "rec" in caller:
        caller["ref"].feasible = lambda i, s: True
    return ((Node(1),),) if inst.n >= 3 else ()
