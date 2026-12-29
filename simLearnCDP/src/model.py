"""The problem: instances, the black box ("real world"), its Monte Carlo simulation and the
white box that learns it. Node i is stochastic (log-normal capacity) if i is even and
non-static (all of its capacity or nothing) if i is odd."""
import hashlib
import math
import zlib
from pathlib import Path
from typing import NamedTuple

import numpy as np
from numba import config, njit

SRC = Path(__file__).resolve().parent
DATA = SRC.parent / "data"

# Numba's cache only watches the file of each cached function, not the files of the kernels it
# calls, so any change in src/ must open a new cache folder.
stamp = hashlib.sha1(b"".join(path.read_bytes() for path in sorted(SRC.glob("*.py"))))
config.CACHE_DIR = str(SRC.parent / "ignore" / "numba_cache" / stamp.hexdigest()[:12])
# With the environment variable NUMBA_DISABLE_JIT=1 the kernels stay plain Python functions.
kernel = njit(nogil=True, cache=True)

# Black box coefficients (intercept, capacity, seasonal demand, operational disruption) and
# variance factor of the log-normal capacities (Table 2 of the paper).
LEVELS = {"high": ((-1.5, 0.005, 2.0, 1.0), 10.0),
          "low": ((-0.7, 0.010, 0.8, 1.0), 5.0)}
WORLD_SEED = 2024       # fixes seasonal demand and operational disruption of every instance
TEST_REPLICAS = 20      # reliability test used while building
SHORT_REPLICAS = 100    # promising solutions
LONG_REPLICAS = 1000    # finalists
SCALE = 1000.0          # the capacity enters the regression divided by 1000
RIDGE = 1e-6            # tiny penalty, in case a group has only successes or only failures


class Instance(NamedTuple):
    name: str
    cap: np.ndarray     # mean capacity of each node
    demand: float       # minimum capacity B
    d: np.ndarray       # distances, n x n


class World(NamedTuple):
    cap: np.ndarray     # mean capacity
    demand: float
    mu: np.ndarray      # parameters of the log-normal capacities
    sigma: np.ndarray
    p: np.ndarray       # true probability that a non-static node works


def instance_names():
    """Short names (e.g. "GKD-b_11") of the instances in data/."""
    return sorted(path.name.split("_n")[0] for path in DATA.glob("*.txt"))


def load_instance(name):
    """Read "n, B, n capacities, n x n distances" (whitespace separated)."""
    path, = DATA.glob(f"{name}_n*.txt")
    values = np.array(path.read_text().split(), float)
    n = int(values[0])
    assert values.size == 2 + n + n * n, f"{path.name}: unexpected number of values"
    cap, d = values[2:n + 2].copy(), values[n + 2:].reshape(n, n).copy()
    return Instance(name, cap, float(values[1]), d)


def conditions(name, n):
    """Seasonal demand and operational disruption (0/1) of each node, fixed per instance."""
    rng = np.random.default_rng([WORLD_SEED, zlib.crc32(name.encode())])
    sd, od = rng.integers(0, 2, (2, n)).astype(float)
    return sd, od


def logistic(z):
    """Sigmoid, clipped to avoid overflows."""
    return 1.0 / (1.0 + np.exp(-np.clip(z, -30.0, 30.0)))


def black_box(cap, sd, od, level):
    """True probability that each node delivers its capacity (eq. 3.10)."""
    b0, b1, b2, b3 = LEVELS[level][0]
    return logistic(b0 + b1 * cap + b2 * sd + b3 * od)


def make_world(inst, level, sd, od):
    """What the simulators need: log-normals of mean c and variance factor * c, and p."""
    s2 = np.log1p(LEVELS[level][1] / inst.cap)
    return World(inst.cap, inst.demand, np.log(inst.cap) - s2 / 2, np.sqrt(s2),
                 black_box(inst.cap, sd, od, level))


# `counts` (2 x n) collects, for each non-static node, the number of draws and the number of
# times it worked: the data the white box learns from.

@kernel
def total_capacity(nodes, world, rng, counts):
    """One scenario: the capacity that the nodes really deliver."""
    total = 0.0
    for i in nodes:
        if i % 2 == 0:      # stochastic node: log-normal capacity
            total += math.exp(world.mu[i] + world.sigma[i] * rng.standard_normal())
        else:               # non-static node: all or nothing, as the black box says
            works = rng.random() < world.p[i]
            counts[0, i] += 1
            counts[1, i] += works
            total += world.cap[i] * works
    return total


@kernel
def is_reliable(nodes, world, rng, counts):
    """True if the demand is met in 20 scenarios out of 20 (stops at the first failure)."""
    for _ in range(TEST_REPLICAS):
        if total_capacity(nodes, world, rng, counts) < world.demand:
            return False
    return True


@kernel
def reliability(nodes, world, replicas, rng, counts):
    """Fraction of `replicas` scenarios in which the demand is met."""
    met = 0
    for _ in range(replicas):
        met += total_capacity(nodes, world, rng, counts) >= world.demand
    return met / replicas


def features(cap, sd, od):
    """Regression variables of each node: 1, capacity / 1000, sd, od."""
    return np.column_stack([np.ones(cap.size), cap / SCALE, sd, od])


def fit_logistic(X, draws, successes):
    """Binomial logistic regression (one row per node) by Newton's method."""
    beta = np.zeros(X.shape[1])
    for _ in range(30):
        p = logistic(X @ beta)
        gradient = X.T @ (successes - draws * p) - RIDGE * beta
        hessian = (X.T * (draws * p * (1 - p))) @ X + RIDGE * np.eye(beta.size)
        step = np.linalg.solve(hessian, gradient)
        beta += step
        if np.abs(step).max() < 1e-8:
            break
    return beta


def predict(X, beta):
    """Estimated probability of each node: 1 for the stochastic (even) ones."""
    p = logistic(X @ beta)
    p[::2] = 1.0
    return p
