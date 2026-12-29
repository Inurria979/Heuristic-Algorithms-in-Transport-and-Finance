"""Random training maps and the Chao test instances (spec section 7).

A batch is a dict with coords (B, n + 2, 2), prizes (B, n + 2), dmax (B,) and the number of
vehicles m. Point 0 is the start depot, 1..n are the prize nodes and n + 1 is the end depot.
A single Chao instance keeps the same keys, without the batch dimension, as numpy data.
"""

import csv
from pathlib import Path

import numpy as np
import torch
from torch.nn import functional as F

from env import TOL

DATA = Path(__file__).resolve().parent.parent / "data"
N_RANGE, M_RANGE = (18, 36), (2, 4)  # training sizes, ends included


def generator(seed, device="cpu"):
    """Seeded torch generator."""
    return torch.Generator(device).manual_seed(seed)


def generate(batch, n, m, gen, device="cpu"):
    """Random maps sharing (n, m); half of them end where they start."""
    coords = torch.rand(batch, n + 2, 2, generator=gen)
    coords[: batch // 2, -1] = coords[: batch // 2, 0]
    prizes = F.pad(torch.rand(batch, n, generator=gen), (1, 1))  # depots give no prize
    gap = (coords[:, 0] - coords[:, -1]).norm(dim=-1)
    dmax = gap + 0.5 + 1.5 * torch.rand(batch, generator=gen)
    return {"coords": coords.to(device), "prizes": prizes.to(device), "dmax": dmax.to(device), "m": m}


def training_batch(batch, gen, device="cpu", n_range=N_RANGE, m_range=M_RANGE):
    """One training batch: draw n and m uniformly in their ranges, then the maps."""
    n = torch.randint(n_range[0], n_range[1] + 1, (), generator=gen).item()
    m = torch.randint(m_range[0], m_range[1] + 1, (), generator=gen).item()
    return generate(batch, n, m, gen, device)


def read_chao(name):
    """Original data of one Chao instance; the first point is the start and the last the end."""
    path = DATA / f"{name}.txt"
    header = dict(line.split(";") for line in path.read_text().splitlines()[:3])
    points = np.loadtxt(path, delimiter=";", skiprows=3)
    return {"coords": points[:, :2], "prizes": points[:, 2],
            "dmax": float(header["tmax"]), "m": int(header["m"])}


def read_table(name):
    """One reference CSV of data/, as {instance: {column: value}}."""
    with (DATA / name).open(newline="") as file:
        return {row.pop("instance"): {key: float(value) for key, value in row.items()}
                for row in csv.DictReader(file)}


def check_routes(inst, routes):
    """Verify a solution against the original data of an instance and return its prize."""
    end = len(inst["prizes"]) - 1
    nodes = [j for route in routes for j in route]
    assert len(routes) == inst["m"], "there must be one route per vehicle"
    assert len(nodes) == len(set(nodes)), "repeated node"
    assert all(0 < j < end for j in nodes), "a route has a depot or an unknown point inside"
    slack = 2 * TOL * np.ptp(inst["coords"], axis=0).max()  # env tolerance in original units
    for route in routes:
        path = inst["coords"][[0, *route, end]]
        length = np.linalg.norm(np.diff(path, axis=0), axis=1).sum()
        assert length <= inst["dmax"] + slack, "route longer than Dmax"
    return float(inst["prizes"][nodes].sum())


def scale(inst, device="cpu"):
    """One instance as a batch of one in the training range; both axes share the factor."""
    coords = inst["coords"] - inst["coords"].min(axis=0)
    factor = coords.max()
    return {"coords": torch.tensor(coords / factor, device=device)[None],
            "prizes": torch.tensor(inst["prizes"] / inst["prizes"].max(), device=device)[None],
            "dmax": torch.tensor([inst["dmax"] / factor], dtype=torch.float64, device=device),
            "m": inst["m"]}
