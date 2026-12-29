"""Biased-randomised construction and local search. A solution S is a list of nodes, oldest
first, and dmin[i] is the distance from node i to S, or -1 if i is in S.
value[i] = c_i * p_i is the capacity that the white box expects from node i."""
import math

import numpy as np

from model import is_reliable, kernel

GREEDY = 1.0        # a geometric law with parameter 1 always picks the first position
MAX_IT = 50         # iterations without improvement before the local search stops


def edge_list(d):
    """Ends and length of every edge i < j, in lexicographic order."""
    i, j = np.triu_indices(d.shape[0], 1)
    return i, j, d[i, j]


@kernel
def add(d, S, dmin, v):
    """Append node v to S and update the distance of every node to S."""
    S.append(v)
    dmin[v] = -1.0
    for i in range(dmin.size):
        if d[v, i] < dmin[i]:
            dmin[i] = d[v, i]


@kernel
def drop_oldest(d, S, dmin):
    """Remove and return the oldest node of S; recompute the nodes that had it as closest."""
    u = S.pop(0)
    for i in range(dmin.size):
        if i == u or d[u, i] == dmin[i]:
            dmin[i] = np.inf
            for v in S:
                if d[v, i] < dmin[i]:
                    dmin[i] = d[v, i]
    return u


@kernel
def dispersion(d, S):
    """f(S): the smallest distance between two nodes of S."""
    f = np.inf
    for k in range(len(S)):
        for h in range(k):
            f = min(f, d[S[k], S[h]])
    return f


@kernel
def geometric(beta, size, rng):
    """Random position 0 .. size-1 following a geometric law of parameter beta."""
    if beta >= 1.0:
        return 0
    return int(math.log(1.0 - rng.random()) / math.log(1.0 - beta)) % size


@kernel
def ranked(score, k):
    """Index of the k-th largest score, k from 0 (ties: lowest index first)."""
    value = np.partition(score, score.size - 1 - k)[score.size - 1 - k]
    ties = np.flatnonzero(score == value)
    return ties[k - np.count_nonzero(score > value)]


@kernel
def edge_scores(edges, value, cmax, delta):
    """Eq. 4.2: normalised length of each edge plus expected capacity of its two ends."""
    end_i, end_j, length = edges
    longest = length.max()
    score = np.empty(length.size)
    for e in range(length.size):
        capacity = (value[end_i[e]] + value[end_j[e]]) / cmax
        score[e] = delta * length[e] / longest + (1 - delta) / 2 * capacity
    return score


@kernel
def node_scores(cand, dmin, value, cap, delta):
    """Eq. 4.3: normalised distance to S plus expected capacity of each candidate."""
    far = max(1e-12, dmin[cand].max())      # all the candidates may be at distance 0 (MDG-b)
    cmax = cap[cand].max()
    score = np.empty(cand.size)
    for k in range(cand.size):
        score[k] = delta * dmin[cand[k]] / far + (1 - delta) * value[cand[k]] / cmax
    return score


@kernel
def construct(d, edges, value, world, beta, delta, rng, counts):
    """A biased-random long edge, then biased-random nodes until S passes the reliability test."""
    end_i, end_j, length = edges
    scores = edge_scores(edges, value, world.cap.max(), delta)
    e = ranked(scores, geometric(beta, length.size, rng))
    S, dmin = [end_i[e]], d[end_i[e]].copy()
    dmin[end_i[e]] = -1.0
    add(d, S, dmin, end_j[e])
    while len(S) < dmin.size and not is_reliable(S, world, rng, counts):
        cand = np.flatnonzero(dmin >= 0)
        score = node_scores(cand, dmin, value, world.cap, delta)
        add(d, S, dmin, cand[ranked(score, geometric(beta, cand.size, rng))])
    return S, dmin


@kernel
def refill(d, S, dmin, removed, world, rng, counts):
    """Add the farthest node (never `removed`), and more until S is reliable again."""
    while True:
        score = dmin.copy()
        score[removed] = -1.0
        v = int(np.argmax(score))   # a Python int is much faster to use without Numba
        if score[v] < 0:            # no node left
            return
        add(d, S, dmin, v)
        if is_reliable(S, world, rng, counts):
            return


@kernel
def improve(d, S, dmin, world, rng, counts):
    """Swap the oldest node for far ones; return the best S seen and its f."""
    best = np.array(S)
    f_best = dispersion(d, best)
    k = 0
    while k < MAX_IT:
        k += 1
        removed = drop_oldest(d, S, dmin)
        refill(d, S, dmin, removed, world, rng, counts)
        f = dispersion(d, S)
        if f > f_best:
            best, f_best, k = np.array(S), f, 0
    return best, f_best


@kernel
def propose(d, edges, value, world, beta, delta, rng, counts):
    """The metaheuristic: construct one solution and improve it."""
    S, dmin = construct(d, edges, value, world, beta, delta, rng, counts)
    return improve(d, S, dmin, world, rng, counts)
