"""The sim-learnheuristic: threads that build, improve, simulate and learn, sharing the white
box and the elite, and a long simulation of the finalists. Entry point: solve()."""
import json
import os
import subprocess
import sys
import threading
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from functools import cache
from operator import itemgetter
from time import perf_counter, process_time
from typing import NamedTuple

import numpy as np
from numba import config

from heuristic import GREEDY, edge_list, propose
from model import (LONG_REPLICAS, SCALE, SHORT_REPLICAS, Instance, World, conditions, features,
                   fit_logistic, load_instance, make_world, predict, reliability)

THREADS = 12
BETAS = (0.2, 0.3, 0.4, 0.5, 0.6, 0.7)     # geometric parameters, used in turn
DELTA = (0.6, 0.9)                          # weight of distance against capacity
ELITE_SIZE = 10


class Problem(NamedTuple):
    d: np.ndarray
    edges: tuple        # ends and lengths of all the edges
    world: World        # for the simulators only
    X: np.ndarray       # known variables of each node, for the white box


@dataclass
class Shared:               # what the threads share: the lock is held only to read or update it
    counts: np.ndarray      # 2 x n: draws and successes of every non-static node
    p: np.ndarray           # probabilities of the white box (replaced, never edited)
    p_version: int = 0      # `simulated` when the data behind p were taken
    simulated: int = 0
    elite: list = field(default_factory=list)       # best first
    lock: threading.Lock = field(default_factory=threading.Lock)


def worst_value(shared):
    """Value a solution has to beat to enter the elite."""
    with shared.lock:
        return shared.elite[-1]["value"] if len(shared.elite) == ELITE_SIZE else -np.inf


def pool(shared, counts, entry):
    """Add the data and the solution of one thread; return all the data and their version."""
    with shared.lock:
        shared.counts += counts
        if all(old["nodes"] != entry["nodes"] for old in shared.elite):
            shared.elite.append(entry)
            shared.elite.sort(key=itemgetter("value"), reverse=True)
            del shared.elite[ELITE_SIZE:]
        shared.simulated += 1
        return shared.counts.copy(), shared.simulated


def examine(shared, problem, nodes, f, beta, rng, counts, began):
    """Short simulation, pool its data, update the elite and refit the white box."""
    found = perf_counter() - began
    R = reliability(nodes, problem.world, SHORT_REPLICAS, rng, counts)
    entry = {"value": float(f * R), "f": float(f), "R": float(R), "time": found,
             "beta": None if beta == GREEDY else beta, "nodes": np.sort(nodes).tolist()}
    data, version = pool(shared, counts, entry)
    counts[:] = 0
    p = predict(problem.X, fit_logistic(problem.X, *data))      # fitted without the lock
    with shared.lock:
        if version > shared.p_version:      # never overwrite a fit made with newer data
            shared.p, shared.p_version = p, version


def step(problem, shared, beta, rng, counts, began):
    """Generate one solution with the current white box; examine it if it is promising."""
    with shared.lock:
        p = shared.p
    nodes, f = propose(problem.d, problem.edges, problem.world.cap * p, problem.world, beta,
                       rng.uniform(*DELTA), rng, counts)
    if f > worst_value(shared):
        examine(shared, problem, nodes, f, beta, rng, counts, began)


def worker(first, problem, shared, rng, began, deadline, solutions):
    """One thread: solutions until the deadline or the given number; returns how many."""
    counts = np.zeros_like(shared.counts)       # draws not yet shared
    k = 0
    while k < solutions and perf_counter() < deadline:
        step(problem, shared, BETAS[(first + k) % len(BETAS)], rng, counts, began)
        k += 1
    return k


def long_simulation(elite, world, rng):
    """Re-evaluate every finalist with 1000 new scenarios; best first."""
    counts = np.zeros((2, world.cap.size), np.int64)
    for entry in elite:
        nodes = np.array(entry["nodes"])
        entry["R"] = float(reliability(nodes, world, LONG_REPLICAS, rng, counts))
        entry["value"] = entry["f"] * entry["R"]
    return sorted(elite, key=itemgetter("value"), reverse=True)


def prepare(inst, level):
    """The data of one problem and a still empty shared state."""
    n = inst.cap.size
    sd, od = conditions(inst.name, n)
    world = make_world(inst, level, sd, od)
    problem = Problem(inst.d, edge_list(inst.d), world, features(inst.cap, sd, od))
    return problem, Shared(np.zeros((2, n), np.int64), np.where(np.arange(n) % 2, 0.5, 1.0))


def explore(problem, shared, seeds, seconds, solutions):
    """Greedy solution, then one thread per remaining seed; return the solutions generated."""
    greedy_rng, *rngs = map(np.random.default_rng, seeds)
    began = perf_counter()
    step(problem, shared, GREEDY, greedy_rng, np.zeros_like(shared.counts), began)
    with ThreadPoolExecutor(len(rngs)) as executor:
        jobs = [executor.submit(worker, i, problem, shared, rng, began, began + seconds, solutions)
                for i, rng in enumerate(rngs)]
    return 1 + sum(job.result() for job in jobs)


def learnt(problem, shared):
    """What the white box learnt: coefficients, largest error of p and number of draws."""
    beta = fit_logistic(problem.X, *shared.counts)
    return {"beta_hat": (beta / np.array([1.0, SCALE, 1.0, 1.0])).tolist(),
            "p_error": float(np.abs(predict(problem.X, beta) - problem.world.p)[1::2].max()),
            "observations": int(shared.counts[0].sum())}


def search(inst, level, seed, threads, seconds, solutions):
    """Explore until the limit, then simulate the finalists longer."""
    problem, shared = prepare(inst, level)
    greedy_seed, long_seed, *seeds = np.random.SeedSequence(seed).spawn(threads + 2)
    began, cpu = perf_counter(), process_time()
    generated = explore(problem, shared, [greedy_seed, *seeds], seconds, solutions)
    elapsed, cpu = perf_counter() - began, process_time() - cpu
    finals = long_simulation(shared.elite, problem.world, np.random.default_rng(long_seed))
    return {"instance": inst.name, "level": level, "numba": not config.DISABLE_JIT,
            "threads": threads, "seed": seed, "time_limit": seconds, **finals[0],
            "generated": generated, "simulated": shared.simulated, "search_seconds": elapsed,
            "cpu_seconds": cpu, **learnt(problem, shared), "finalists": finals}


@cache
def warm_up():
    """Compile (or load from the cache) every kernel before any clock starts."""
    x = np.arange(8.0)
    toy = Instance("toy", np.full(8, 10.0), 20.0, np.abs(x[:, None] - x[None, :]))
    search(toy, "high", seed=0, threads=1, seconds=np.inf, solutions=1)


def solve(name, level, seed=1, threads=THREADS, seconds=None, solutions=np.inf):
    """Solve an instance within the time limit of the paper (60 s, or 180 s if n = 500).
    `solutions` per thread stops by number instead; with threads=1 that is reproducible."""
    if sys._is_gil_enabled():
        raise RuntimeError("The GIL is enabled: use Python 3.14t and look for the package "
                           "that turned it on (see the RuntimeWarning)")
    warm_up()
    inst = load_instance(name)
    if seconds is None:
        paper_limit = 60.0 if inst.cap.size < 500 else 180.0
        seconds = paper_limit if solutions == np.inf else np.inf
    return search(inst, level, seed, threads, seconds, solutions)


def solve_without_numba(name, level, **options):
    """Same as solve, in a child process where NUMBA_DISABLE_JIT=1 keeps the kernels in Python."""
    child = subprocess.run([sys.executable, __file__, json.dumps([name, level, options])],
                           env=os.environ | {"NUMBA_DISABLE_JIT": "1"}, check=True, text=True,
                           stdout=subprocess.PIPE)
    return json.loads(child.stdout.splitlines()[-1])


if __name__ == "__main__":      # the child process of solve_without_numba
    name, level, options = json.loads(sys.argv[1])
    print(json.dumps(solve(name, level, **options)))
