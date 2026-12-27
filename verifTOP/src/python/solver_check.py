"""FROZEN HARNESS (Python): the contract every Python solver is tested against.

Template: `src/check_solver.py <model>` copies it to `ignore/generated/`, replacing only the
module name `solver_empty` in the import line by `solver_<model>`, and runs `mypy --strict` and
`crosshair check` on the copy. As written, it checks the empty solver.
The contract (`pre:`/`post:` lines, read by CrossHair) is typed here, not by the solver, so the
solver cannot weaken it. CrossHair searches symbolically for an input that breaks it, within
fixed time limits: finding none is NOT a proof (unlike Lean and Verus), only evidence.
"""

import solver_empty as solver
from top_spec import Instance, Solution, feasible, well_formed


def checked_solve(inst: Instance) -> Solution:
    """The frozen contract around the solver under test.

    pre: well_formed(inst)
    post: feasible(inst, __return__)
    """
    return solver.solve(inst)
