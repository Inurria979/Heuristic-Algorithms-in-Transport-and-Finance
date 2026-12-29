"""Batched TOP environment (spec F1 and F2): B maps with R trajectories each.

Actions are point indices: 0 is the start depot, 1..n the prize nodes and n + 1 the end depot.
Distances are kept in double precision so that route lengths respect Dmax exactly.
"""

import torch

TOL = 1e-6


def reset(inst, R=1):
    """Initial state of the B x R trajectories."""
    coords = inst["coords"].double()
    B, N = coords.shape[:2]
    zeros = torch.zeros(B, R, dtype=torch.long, device=coords.device)
    dmax = inst["dmax"].double()[:, None]
    return {"dist": (coords[:, :, None] - coords[:, None]).norm(dim=-1),
            "prizes": inst["prizes"].double(),
            "dmax": dmax,
            "m": inst["m"],
            "batch": torch.arange(B, device=coords.device)[:, None],
            "visited": torch.zeros(B, R, N, dtype=torch.bool, device=coords.device),
            "cur": zeros,
            "closed": zeros,  # routes already closed; the trajectory ends when it reaches m
            "left": dmax.expand(B, R),
            "total": zeros.double()}


def feasible_mask(s):
    """F1: unvisited nodes that still allow reaching the end; closing the route is always allowed."""
    trip = s["dist"][s["batch"], s["cur"]] + s["dist"][:, None, :, -1]
    mask = ~s["visited"] & (trip <= s["left"][..., None] + TOL)
    mask &= (s["closed"] < s["m"])[..., None]  # finished trajectories can only wait at the end
    mask[..., 0] = False
    mask[..., -1] = True
    return mask


def step(s, action):
    """F2: move to a node and collect its prize, or close the route at the end depot."""
    N = s["visited"].shape[-1]
    live = s["closed"] < s["m"]
    close = live & (action == N - 1)
    move = live & (action != N - 1)
    chosen = action[..., None] == torch.arange(N, device=action.device)  # one_hot would sync the GPU
    return s | {
        "visited": s["visited"] | (chosen & move[..., None]),
        "cur": torch.where(move, action, torch.where(close, 0, s["cur"])),
        "closed": s["closed"] + close,
        "left": torch.where(close, s["dmax"], s["left"] - s["dist"][s["batch"], s["cur"], action] * move),
        "total": s["total"] + s["prizes"][s["batch"], action] * move,
    }
