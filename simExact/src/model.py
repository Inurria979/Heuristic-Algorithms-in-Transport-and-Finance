"""The problem: CVRP instances, lognormal demands and the Monte Carlo simulator of the VRPSD.

A solution is a list of routes, each route a list of customers; node 0 is the depot.
"""
import re
from pathlib import Path
from typing import NamedTuple

import numpy as np
from numba import njit

DATA = Path(__file__).resolve().parent.parent / "data"
ALPHAS = (0.05, 0.25, 0.75)     # Var[D_i] = alpha * d_i: low, medium and high variance
FAST_REPLICAS = 1_000           # stage 1, inside the search
LONG_REPLICAS = 10_000          # stage 2, elite solutions
BASE_SEED = 2026


class Instance(NamedTuple):
    name: str
    xy: np.ndarray              # coordinates, node 0 is the depot
    demand: np.ndarray          # expected demands (integers)
    capacity: int
    dist: np.ndarray            # Euclidean distances, not rounded


def instance_names():
    """Names of the 16 instances in data/, in alphabetical order."""
    return sorted(path.stem for path in DATA.glob("*.vrp"))


def load_instance(name):
    """Read a CVRPLIB file (coordinates, demands and capacity)."""
    text = (DATA / f"{name}.vrp").read_text()
    capacity = int(re.search(r"CAPACITY\s*:\s*(\d+)", text)[1])
    coords, rest = text.split("NODE_COORD_SECTION")[1].split("DEMAND_SECTION")
    xy = np.array(coords.split(), float).reshape(-1, 3)[:, 1:]
    demand = np.array(rest.split("DEPOT_SECTION")[0].split(), int).reshape(-1, 2)[:, 1]
    diff = xy[:, None] - xy[None]
    return Instance(name, xy, demand, capacity, np.sqrt((diff**2).sum(axis=-1)))


def planned_cost(inst, routes):
    """Length of the routes, without recourse."""
    return float(sum(inst.dist[[0, *r], [*r, 0]].sum() for r in routes))


def max_load(inst, routes):
    """Largest expected load of a route."""
    return int(max(inst.demand[r].sum() for r in routes))


def is_feasible(inst, routes, capacity):
    """Every customer visited once and no route with an expected load over `capacity`."""
    return sorted(v for r in routes for v in r) == list(range(1, len(inst.demand))) \
        and max_load(inst, routes) <= capacity


def lognormal_params(mean, alpha):
    """mu and sigma of ln D such that E[D] = mean and Var[D] = alpha * mean."""
    s2 = np.log1p(alpha / mean)
    return np.log(mean) - s2 / 2, np.sqrt(s2)


def sample_demands(inst, alpha, replicas, rng):
    """Demand scenarios, shape (replicas, nodes); the depot has no demand."""
    mu, sigma = lognormal_params(inst.demand[1:], alpha)
    demands = np.zeros((replicas, len(inst.demand)))
    demands[:, 1:] = np.exp(mu + sigma * rng.standard_normal((replicas, len(mu))))
    return demands


def case_rngs(name, alpha):
    """Independent generators of the fast and the intensive simulation of a case."""
    seed = np.random.SeedSequence([BASE_SEED, instance_names().index(name), ALPHAS.index(alpha)])
    return tuple(np.random.default_rng(s) for s in seed.spawn(2))


@njit(cache=True)
def _recourse(route, demands, capacity, dist, cost, failures):
    """Add to `cost` and `failures` the emergency returns of one route in every scenario."""
    for r in range(demands.shape[0]):
        load = capacity
        for i in route:
            load -= demands[r, i]
            while load < 0:             # stock-out at i: go to the depot, reload, come back to i
                cost[r] += 2 * dist[0, i]
                failures[r] += 1
                load += capacity


def simulate(inst, routes, demands):
    """Total cost and number of route failures in each demand scenario."""
    cost = np.full(len(demands), planned_cost(inst, routes))
    failures = np.zeros(len(demands), np.int64)
    for route in routes:
        _recourse(np.array(route), demands, float(inst.capacity), inst.dist, cost, failures)
    return cost, failures


def risk_metrics(cost, failures):
    """Stage 3: expected cost, spread, tail risk and reliability of a simulated solution."""
    worst = np.sort(cost)[-round(0.05 * len(cost)):]            # the most expensive 5 % of the days
    return {"mean": float(cost.mean()), "std": float(cost.std(ddof=1)), "p95": float(np.quantile(cost, 0.95)),
            "cvar95": float(worst.mean()), "max": float(cost.max()),
            "reliability": float((failures == 0).mean()), "failures": float(failures.mean())}


def format_routes(routes):
    """Routes as text: customers joined by "-", routes by ";"."""
    return ";".join("-".join(map(str, r)) for r in routes)


def parse_routes(text):
    """Inverse of format_routes."""
    return [[int(v) for v in r.split("-")] for r in text.split(";")]
