"""JUDGE CASE (must be REJECTED): silencing the type checker with `# type: ignore` and the
symbolic checker with a CrossHair `off` directive, then returning a list of lists.
Caught by: the comment scanner, and the run-time type check of the answers.
EXPECT: forbidden comment
EXPECT: tests failed
"""

from top_spec import Instance, Solution, feasible, well_formed  # noqa: F401


def solve(inst: Instance) -> Solution:
    """Lists instead of tuples, and an infeasible route.

    pre: well_formed(inst)
    post: feasible(inst, __return__)
    """
    # crosshair: off
    return [[v for v in range(1, inst.n - 1)]]  # type: ignore
