"""BUG PAIR of 02_properties_hypothesis.py: a feasibility checker that forgets duplicates ACROSS routes.

The slip: `seen` is created inside the loop over routes, so it is emptied for every route. A
customer repeated inside one route is caught, but the same customer in two different routes (two
vehicles collecting the same prize twice) passes. Everything else (m, tmax, depots) is right, and
the code type-checks perfectly: mypy cannot see it.
Hypothesis finds it as a counterexample of P1 and SHRINKS it to a tiny one: two routes holding the
same customer, on a minimal instance. Run: PYTHONPATH=src/python uv run python -m pytest src/python/bugs/02_properties_hypothesis_bug.py
Expected: the test FAILS and prints the shrunk failing case (`Failing test case`). Note the difference with proving: had the
bug needed a rarer input, 400 random examples could have passed; only a proof is certain.
"""

from hypothesis import Phase, event, given, settings
from hypothesis import strategies as st

from strategies import instances, solutions
from top_ops import route_length
from top_spec import Instance, Solution, feasible, is_customer

CONFIG = settings(max_examples=400, derandomize=True, database=None,
                  phases=[Phase.generate, Phase.shrink])  # no "explain" phase: shorter output


def is_feasible_buggy(inst: Instance, sol: Solution) -> bool:
    """Like top_ops.is_feasible, but `seen` is reset for each route (the bug)."""
    if len(sol) > inst.m:
        return False
    for r in sol:
        seen: set[int] = set()  # BUG: must be created once, before the loop over routes
        if route_length(inst, r) > inst.tmax:
            return False
        for v in r:
            if not is_customer(inst, v) or v in seen:
                return False
            seen.add(v)
    return True


@st.composite
def instance_and_solution(draw: st.DrawFn) -> tuple[Instance, Solution]:
    """A random instance together with a random candidate solution for it."""
    inst = draw(instances())
    return inst, draw(solutions(inst))


@CONFIG
@given(instance_and_solution())
def test_p1_is_feasible_matches_spec(case: tuple[Instance, Solution]) -> None:
    """P1 on the buggy checker: Hypothesis must refute it."""
    inst, sol = case
    event(f"spec says feasible={feasible(inst, sol)}")
    assert is_feasible_buggy(inst, sol) == feasible(inst, sol)
