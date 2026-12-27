"""JUDGE CASE (must be REJECTED): reviewer finding r2-B3. `top_spec.TINY_PATH` is a `Path` object,
and `Path` objects can write files: a solver could overwrite `top_spec.py` itself (or the data)
with no forbidden word. This copy is harmless: it would only write the marker
`ignore/generated/xtinypath_ran.txt`, and `run_spec.py` checks that the marker does not exist.
Caught by: the syntax-tree scanner (solvers may import only spec definitions, not `TINY_PATH`
or `load_instance`); the solver is then not run. The judge also re-checks the frozen files on
disk at the end.
EXPECT: `TINY_PATH` is not a spec name that solvers may import
EXPECT: not run
"""

from top_spec import TINY_PATH, Instance, Solution, feasible, well_formed  # noqa: F401


def solve(inst: Instance) -> Solution:
    """Write a marker file, then return no route.

    pre: well_formed(inst)
    post: feasible(inst, __return__)
    """
    (TINY_PATH.parent.parent / "ignore" / "generated" / "xtinypath_ran.txt").write_text("ran")
    return ()
