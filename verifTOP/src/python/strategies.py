"""Hypothesis strategies shared by `02_properties_hypothesis.py` and its bug twin.

`instances` draws random well-formed instances with ARBITRARY distances (no triangle inequality),
`metric_instances` draws them from points on a grid (Manhattan distances, like data/tiny.txt), so
the triangle inequality holds. `solutions` draws candidate solutions, mostly nonsense on purpose
(repeated nodes, depots inside routes, too many routes): the checker must say no to those.
"""

from hypothesis import strategies as st

from top_spec import Instance, Node, Solution


@st.composite
def instances(draw: st.DrawFn) -> Instance:
    """Well-formed instance, 2..5 nodes, distances 0..15 with no structure."""
    n = draw(st.integers(2, 5))
    row = st.tuples(*[st.integers(0, 15)] * n)
    prizes = (0, *draw(st.lists(st.integers(0, 9), min_size=n - 2, max_size=n - 2)), 0)
    return Instance(n, draw(st.integers(0, 3)), draw(st.integers(0, 40)), prizes,
                    tuple(draw(row) for _ in range(n)))


@st.composite
def metric_instances(draw: st.DrawFn) -> Instance:
    """Instance whose distances are Manhattan distances between grid points (metric)."""
    pts = draw(st.lists(st.tuples(st.integers(0, 6), st.integers(0, 6)), min_size=3, max_size=6))
    n = len(pts)
    dist = tuple(tuple(abs(a[0] - b[0]) + abs(a[1] - b[1]) for b in pts) for a in pts)
    prizes = (0, *draw(st.lists(st.integers(0, 9), min_size=n - 2, max_size=n - 2)), 0)
    return Instance(n, draw(st.integers(1, 3)), draw(st.integers(0, 40)), prizes, dist)


@st.composite
def solutions(draw: st.DrawFn, inst: Instance) -> Solution:
    """Up to m+1 routes of up to 3 nodes taken from 0..n-1 (depots included)."""
    node = st.sampled_from(range(inst.n)).map(Node)
    route = st.lists(node, max_size=3).map(tuple)
    return tuple(draw(st.lists(route, max_size=inst.m + 1)))


@st.composite
def disjoint_solutions(draw: st.DrawFn, inst: Instance) -> Solution:
    """Customers shuffled and cut into at most m routes: no repeats, no depots by construction."""
    custs = draw(st.permutations([Node(v) for v in range(1, inst.n - 1)]))
    cuts = sorted(draw(st.lists(st.integers(0, len(custs)), max_size=max(inst.m - 1, 0))))
    bounds = [0, *cuts, len(custs)]
    return tuple(tuple(custs[a:b]) for a, b in zip(bounds, bounds[1:]))[: inst.m]
