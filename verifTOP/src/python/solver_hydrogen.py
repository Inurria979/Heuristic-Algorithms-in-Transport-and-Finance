"""Greedy insertion heuristic for the TOP (Python).

Algorithm: repeatedly inserts an unvisited customer either at some position in an existing route
or as a new single-customer route (when fewer than `m` vehicles are used), choosing the feasible
insertion that maximises `(prize, -delta_length)` until no unvisited customer fits anywhere.

What the Python judge checks: `mypy --strict`, CrossHair symbolic search (within time limits),
and 424 test instances (`tiny` variants + Hypothesis). This provides empirical/symbolic evidence,
NOT a formal proof (unlike Lean and Verus).
"""

from top_spec import (
    Instance,
    Node,
    Route,
    Solution,
    feasible,
    insert_at,
    prize_of,
    route_len,
    well_formed,
)


def _better(
    cand_prize: int,
    cand_new_len: int,
    cand_old_len: int,
    best_prize: int,
    best_new_len: int,
    best_old_len: int,
) -> bool:
    """Return True if candidate beats current best by (higher prize, smaller length delta)."""
    if cand_prize != best_prize:
        return cand_prize > best_prize
    return cand_new_len + best_old_len < best_new_len + cand_old_len


def solve(inst: Instance) -> Solution:
    """Greedy insertion heuristic maximising prize then minimising length increase.

    pre: well_formed(inst)
    post: feasible(inst, __return__)
    """
    routes: list[Route] = []
    used: list[bool] = [False] * inst.n
    # Touch `feasible` in an unreachable way? No, docstring uses it; keep lint clean if needed.
    _ = feasible

    for _ in range(max(0, inst.n - 2)):
        best_found = False
        best_is_new = False
        best_r_idx = 0
        best_pos = 0
        best_v = Node(0)
        best_prize = 0
        best_new_len = 0
        best_old_len = 0

        for v_int in range(1, inst.n - 1):
            if used[v_int]:
                continue
            v = Node(v_int)
            p = prize_of(inst, v)
            for r_idx, r in enumerate(routes):
                old_len = route_len(inst, r)
                for pos in range(len(r) + 1):
                    cand = insert_at(r, pos, v)
                    new_len = route_len(inst, cand)
                    if new_len <= inst.tmax:
                        if not best_found or _better(
                            p, new_len, old_len, best_prize, best_new_len, best_old_len
                        ):
                            best_found = True
                            best_is_new = False
                            best_r_idx = r_idx
                            best_pos = pos
                            best_v = v
                            best_prize = p
                            best_new_len = new_len
                            best_old_len = old_len
            if len(routes) < inst.m:
                new_len = route_len(inst, (v,))
                if new_len <= inst.tmax:
                    if not best_found or _better(
                        p, new_len, 0, best_prize, best_new_len, best_old_len
                    ):
                        best_found = True
                        best_is_new = True
                        best_v = v
                        best_prize = p
                        best_new_len = new_len
                        best_old_len = 0

        if not best_found:
            break
        used[best_v] = True
        if best_is_new:
            routes.append((best_v,))
        else:
            routes[best_r_idx] = insert_at(routes[best_r_idx], best_pos, best_v)

    return tuple(routes)
