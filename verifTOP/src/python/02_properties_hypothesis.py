"""Level 2: property-based testing with Hypothesis (P1, P2, P3, P4 of the plan).

Hypothesis writes thousands of random instances and solutions, runs the property on each and, if
one fails, SHRINKS it to a small counterexample. Each property is a claim about ALL inputs, but it
is only tried on the ones drawn: TESTING IS NOT PROVING. A bug that needs a rare input can hide.
  P1 `is_feasible` (iterative, top_ops) answers exactly like the spec `feasible`;
  P2 `route_length` (iterative) equals `route_len` (recursive spec);
  P3 on metric instances (triangle inequality) removing a customer keeps a feasible solution feasible;
  P4 the score of a feasible solution never exceeds the total prize and equals `score`.
`event(...)` records how many drawn cases were feasible and how many not (see the statistics the
runner prints), so a test that never sees a feasible solution cannot pass unnoticed.
Guarantee: no counterexample in the examples tried. NOT guaranteed: absence of counterexamples.
Pair: bugs/02_properties_hypothesis_bug.py. Run: PYTHONPATH=src/python uv run python -m pytest src/python/02_properties_hypothesis.py
"""

from hypothesis import assume, event, given, settings
from hypothesis import strategies as st

from strategies import disjoint_solutions, instances, metric_instances, solutions
from top_ops import is_feasible, remove_customer, route_length, solution_score
from top_spec import Instance, Solution, feasible, route_len, score

# derandomize: same examples on every run (reproducible output); no database: no files written
CONFIG = settings(max_examples=400, derandomize=True, database=None)


@st.composite
def instance_and_solution(draw: st.DrawFn) -> tuple[Instance, Solution]:
    """A random instance together with a random candidate solution for it."""
    inst = draw(instances())
    return inst, draw(solutions(inst))


@CONFIG
@given(instance_and_solution())
def test_p1_is_feasible_matches_spec(case: tuple[Instance, Solution]) -> None:
    """P1: same verdict as the definition."""
    inst, sol = case
    event(f"spec says feasible={feasible(inst, sol)}")
    assert is_feasible(inst, sol) == feasible(inst, sol)


@CONFIG
@given(instance_and_solution())
def test_p2_iterative_length_equals_recursive(case: tuple[Instance, Solution]) -> None:
    """P2: loop and recursion give the same length for every route."""
    inst, sol = case
    assert all(route_length(inst, r) == route_len(inst, r) for r in sol)


@CONFIG
@given(st.data())
def test_p3_removal_keeps_feasibility(data: st.DataObject) -> None:
    """P3: with the triangle inequality, dropping any customer keeps the solution feasible."""
    inst = data.draw(metric_instances())
    sol = data.draw(disjoint_solutions(inst))
    assume(feasible(inst, sol) and any(sol))
    k = data.draw(st.sampled_from([i for i, r in enumerate(sol) if r]))
    v = data.draw(st.sampled_from(sol[k]))
    smaller = (*sol[:k], remove_customer(sol[k], v), *sol[k + 1:])
    event("removed one customer from a feasible solution")
    assert feasible(inst, smaller)


@CONFIG
@given(instance_and_solution())
def test_p4_score_bounds(case: tuple[Instance, Solution]) -> None:
    """P4: for a feasible solution, score <= total prize, and the iterative score is the spec's."""
    inst, sol = case
    assume(feasible(inst, sol))
    assert score(inst, sol) <= sum(inst.prizes)
    assert solution_score(inst, sol) == score(inst, sol)
