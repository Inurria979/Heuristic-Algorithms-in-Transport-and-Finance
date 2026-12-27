"""FROZEN SPECIFICATION of the Team Orienteering Problem (TOP), Python version.

Third twin of `src/lean/Veriftop/Spec.lean` and `src/rust/spec.rs`: the same definitions as
ordinary Python functions, which can be RUN (an executable specification). Python cannot prove
anything: a Python solver is only TESTED against these functions (`mypy --strict`, CrossHair
symbolic search with time limits, Hypothesis random instances; see `src/check_solver.py`). Even
if every test passes, a counterexample may still exist; in Lean and Verus it cannot.
Property: the definition behind P1–P6 of the plan (feasibility, length, score, maximality).
Differences: Python `int` is unbounded like Lean's `Nat` but can be NEGATIVE, so `well_formed`
also asks every number to be >= 0 (Lean gets that from `Nat`, Verus from `nat`/`u64`).
Recursive functions mirror the Lean ones on purpose (readability over speed; instances are small).
This file is hashed (`src/frozen_spec.sha256`): any change is detected by `src/check_spec.py`.
"""

from dataclasses import dataclass
from pathlib import Path
from typing import NewType

Node = NewType("Node", int)  # 0 = start depot, n-1 = end depot, 1..n-2 = customers
Route = tuple[Node, ...]  # only the CUSTOMERS a vehicle visits, in order
Solution = tuple[Route, ...]  # one route per vehicle used

TINY_PATH = Path(__file__).resolve().parent.parent.parent / "data" / "tiny.txt"


@dataclass(frozen=True)
class Instance:
    """A TOP instance with integer distances (rows of the matrix, like Lean)."""

    n: int  # number of nodes
    m: int  # number of vehicles (maximum number of routes)
    tmax: int  # maximum length of each route
    prizes: tuple[int, ...]  # prizes[v] = prize of node v
    dist: tuple[tuple[int, ...], ...]  # dist[i][j] = distance from i to j


def start(inst: Instance) -> Node:
    """The start depot."""
    return Node(0)


def finish(inst: Instance) -> Node:
    """The end depot (last node)."""
    return Node(inst.n - 1)


def dist_of(inst: Instance, i: Node, j: Node) -> int:
    """Distance from i to j (0 outside the matrix, like Lean's getD; ruled out by well_formed)."""
    row = inst.dist[i] if 0 <= i < len(inst.dist) else ()
    return row[j] if 0 <= j < len(row) else 0


def prize_of(inst: Instance, v: Node) -> int:
    """Prize of node v (0 outside the list)."""
    return inst.prizes[v] if 0 <= v < len(inst.prizes) else 0


def well_formed(inst: Instance) -> bool:
    """Right shape (two depots, one prize per node, n x n matrix) and no negative number."""
    return (inst.n >= 2 and len(inst.prizes) == inst.n and len(inst.dist) == inst.n
            and all(len(row) == inst.n for row in inst.dist)
            and inst.m >= 0 and inst.tmax >= 0 and all(p >= 0 for p in inst.prizes)
            and all(d >= 0 for row in inst.dist for d in row))


def is_customer(inst: Instance, v: Node) -> bool:
    """v is a real node that is neither the start nor the end depot."""
    return 0 < v < inst.n - 1


def tour(inst: Instance, r: Route) -> tuple[Node, ...]:
    """The full path driven by a vehicle: start depot, its customers, end depot."""
    return (start(inst), *r, finish(inst))


def path_len(inst: Instance, p: tuple[Node, ...]) -> int:
    """Sum of the distances between consecutive nodes."""
    if len(p) < 2:
        return 0
    return dist_of(inst, p[0], p[1]) + path_len(inst, p[1:])


def route_len(inst: Instance, r: Route) -> int:
    """Length of a route = length of its tour (legs from and to the depots count)."""
    return path_len(inst, tour(inst, r))


def route_feasible(inst: Instance, r: Route) -> bool:
    """Visits only customers and its length does not exceed tmax."""
    return all(is_customer(inst, v) for v in r) and route_len(inst, r) <= inst.tmax


def flatten(sol: Solution) -> list[Node]:
    """All routes one after another."""
    return [v for r in sol for v in r]


def feasible(inst: Instance, sol: Solution) -> bool:
    """At most m routes, every route feasible, no customer twice (inside or across routes)."""
    flat = flatten(sol)
    return (len(sol) <= inst.m and all(route_feasible(inst, r) for r in sol)
            and len(flat) == len(set(flat)))


def route_score(inst: Instance, r: Route) -> int:
    """Prize collected by one route."""
    return 0 if not r else prize_of(inst, r[0]) + route_score(inst, r[1:])


def score(inst: Instance, sol: Solution) -> int:
    """Total prize collected (meaningful for feasible solutions)."""
    return 0 if not sol else route_score(inst, sol[0]) + score(inst, sol[1:])


def insert_at(r: Route, i: int, v: Node) -> Route:
    """Route r with customer v inserted at position i (0 = first, len(r) = last)."""
    return (*r[:i], v, *r[i:])


def no_room_for(inst: Instance, sol: Solution, v: Node) -> bool:
    """v cannot be inserted anywhere in any route, nor alone in an unused vehicle."""
    nowhere = all(not route_feasible(inst, insert_at(r, i, v))
                  for r in sol for i in range(len(r) + 1))
    return nowhere and (len(sol) >= inst.m or not route_feasible(inst, (v,)))


def maximal(inst: Instance, sol: Solution) -> bool:
    """No unvisited customer fits."""
    flat = flatten(sol)
    return all(no_room_for(inst, sol, Node(v)) for v in range(inst.n)
               if is_customer(inst, Node(v)) and v not in flat)


def load_instance(path: Path = TINY_PATH) -> Instance:
    """Read an instance in the format of data/tiny.txt (n, m, tmax, prizes, matrix rows)."""
    lines = [ln for ln in path.read_text(encoding="utf-8").splitlines()
             if ln.strip() and not ln.startswith("#")]
    fields = [[int(tok) for tok in ln.split(";")[1:]] for ln in lines[:4]]
    rows = tuple(tuple(int(tok) for tok in ln.split(";")) for ln in lines[4:])
    return Instance(fields[0][0], fields[1][0], fields[2][0], tuple(fields[3]), rows)
