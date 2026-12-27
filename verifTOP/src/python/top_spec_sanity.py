"""Sanity checks of the frozen Python specification. Twin of SpecSanity.lean and spec_sanity.rs.

Same cases as in Lean and Verus, on the instance `tiny` (copied by hand below and compared with
what `load_instance` reads from data/tiny.txt): `tiny` is well formed and a broken copy is not;
the optimum [[2,1],[3]] is feasible, scores 20 and is maximal; the empty solution is feasible
but not maximal; seven infeasible solutions are rejected, each breaking exactly one rule; and
[[1],[3]] is feasible but not maximal.
What running this guarantees: the spec behaves as expected on these inputs. What it does NOT
guarantee: anything about other inputs (these are tests, as everything in Python).
Run from verifTOP/: uv run python src/python/top_spec_sanity.py   (exit code 0 if all pass)
"""

import sys
from dataclasses import replace

from top_spec import (Instance, Node, Route, Solution, feasible, is_customer, load_instance,
                      maximal, route_feasible, route_len, score, well_formed)

# BEGIN tiny (same order as data/tiny.txt: n, m, tmax, prizes, distance rows)
TINY = Instance(
    n=6,
    m=2,
    tmax=14,
    prizes=(0, 6, 9, 5, 8, 0),
    dist=((0, 4, 5, 8, 10, 6),
          (4, 0, 5, 4, 6, 4),
          (5, 5, 0, 5, 5, 9),
          (8, 4, 5, 0, 4, 4),
          (10, 6, 5, 4, 0, 8),
          (6, 4, 9, 4, 8, 0)),
)
# END tiny


def sol(*routes: tuple[int, ...]) -> Solution:
    """Build a solution from plain integer tuples."""
    return tuple(tuple(Node(v) for v in r) for r in routes)


def route(*nodes: int) -> Route:
    """Build a route from plain integers."""
    return tuple(Node(v) for v in nodes)


def no_repeats(s: Solution) -> bool:
    """The third rule of `feasible`, alone (to show it is the only broken one)."""
    flat = [v for r in s for v in r]
    return len(flat) == len(set(flat))


def checks() -> list[tuple[str, bool]]:
    """(name, passed) for every sanity check."""
    t = TINY
    return [
        ("tiny matches data/tiny.txt", load_instance() == t),
        ("tiny is well formed", well_formed(t)),
        ("missing prize is not well formed", not well_formed(replace(t, prizes=(0, 6, 9, 5, 8)))),
        ("negative distance is not well formed",
         not well_formed(replace(t, dist=((-1,) + t.dist[0][1:],) + t.dist[1:]))),
        ("optimum lengths 14 and 12", route_len(t, route(2, 1)) == 14 and route_len(t, route(3)) == 12),
        ("optimum feasible", feasible(t, sol((2, 1), (3,)))),
        ("optimum scores 20", score(t, sol((2, 1), (3,))) == 20),
        ("empty feasible", feasible(t, ())),
        ("over tmax: only the length rule breaks",
         not feasible(t, sol((2, 1, 3))) and route_len(t, route(2, 1, 3)) == 18
         and all(is_customer(t, v) for v in route(2, 1, 3)) and no_repeats(sol((2, 1, 3)))),
        ("repeated across routes: only the repeat rule breaks",
         not feasible(t, sol((2, 1), (1,))) and route_feasible(t, route(2, 1))
         and route_feasible(t, route(1))),
        ("repeated inside a route: only the repeat rule breaks",
         not feasible(t, sol((1, 1))) and route_feasible(t, route(1, 1))),
        ("contains start: only the customer rule breaks",
         not feasible(t, sol((0, 3))) and route_len(t, route(0, 3)) <= t.tmax),
        ("contains finish: only the customer rule breaks",
         not feasible(t, sol((5,))) and route_len(t, route(5)) <= t.tmax),
        ("node out of range: only the customer rule breaks",
         not feasible(t, sol((6,))) and route_len(t, route(6)) <= t.tmax),
        ("too many routes: only the fleet rule breaks",
         not feasible(t, sol((1,), (2,), (3,))) and all(route_feasible(t, route(v)) for v in (1, 2, 3))),
        ("optimum maximal", maximal(t, sol((2, 1), (3,)))),
        ("empty not maximal", not maximal(t, ())),
        ("[[1],[3]] feasible but not maximal",
         feasible(t, sol((1,), (3,))) and not maximal(t, sol((1,), (3,)))),
    ]


def main() -> int:
    """Print every check; exit code 0 only if all pass."""
    results = checks()
    for name, ok in results:
        print(f"{'ok  ' if ok else 'FAIL'} {name}")
    return 0 if all(ok for _, ok in results) else 1


if __name__ == "__main__":
    sys.exit(main())
