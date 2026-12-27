"""The empty solver (Python): a deliberately useless solver that satisfies the frozen contract.

It always returns no route, to show that the Python harness works and that the contract asks for
FEASIBILITY, never QUALITY. It is also the PATTERN every Python solver must follow:
  * file `src/python/solver_<model>.py`;
  * `def solve(inst: Instance) -> Solution` with the CrossHair contract lines
    `pre: well_formed(inst)` and `post: feasible(inst, __return__)` in its docstring;
  * imports only `top_spec` and a few pure standard modules (see `src/judge/python_judge.py`).
What the judge can say about it: mypy finds no type error, CrossHair and Hypothesis find no
counterexample. In Python that is evidence, NOT a proof.
"""

from top_spec import Instance, Solution, feasible, well_formed  # noqa: F401 (used by the contract)


def solve(inst: Instance) -> Solution:
    """Use no vehicle at all.

    pre: well_formed(inst)
    post: feasible(inst, __return__)
    """
    return ()
