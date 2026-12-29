"""Selection strategies and construction of solutions (spec F3 and F4).

A strategy takes the (B, R, N) log-probabilities (-inf where infeasible) and a generator, and returns
one action per trajectory. To add one, write its function and list it in STRATEGIES.
"""

from functools import partial

import torch

from env import feasible_mask, reset, step
from instances import scale

TRAJECTORIES = 512  # solutions built by the randomised strategies
BETAS = (0.3, 0.5)


def greedy(logp, gen=None):
    """Most probable action; ties go to the lowest index."""
    return logp.argmax(-1)


def native(logp, gen):
    """Sample with the probabilities of the network."""
    return sample(logp.exp(), gen)


def geo(logp, gen, beta):
    """Rank the feasible actions by probability and draw the position from a truncated geometric."""
    order = logp.sort(dim=-1, descending=True, stable=True).indices
    position = torch.arange(logp.shape[-1], device=logp.device)
    weights = beta * (1 - beta) ** position * (position < logp.isfinite().sum(-1, keepdim=True))
    return order.gather(-1, sample(weights, gen)[..., None]).squeeze(-1)


def sample(weights, gen):
    """One index per row of the last dimension, proportionally to the weights."""
    return torch.multinomial(weights.flatten(0, -2), 1, generator=gen).view(weights.shape[:-1])


STRATEGIES = {"greedy": greedy, "native": native} | {f"geo {beta}": partial(geo, beta=beta) for beta in BETAS}


def rollout(model, inst, choose, R=1, gen=None, greedy_first=False):
    """Build R solutions per map, encoding once; return prizes, log-probability sums and actions."""
    cache = model.encode(inst)
    state = reset(inst, R)
    log_prob, actions = 0.0, []
    while (state["closed"] < state["m"]).any():
        mask = feasible_mask(state)
        logp = model.decode(cache, state["cur"], state["closed"], state["left"], mask)
        action = choose(logp.detach(), gen)
        if greedy_first:
            action = torch.cat([greedy(logp[:, :1]), action[:, 1:]], 1)
        log_prob = log_prob + logp.gather(-1, action[..., None]).squeeze(-1)  # adds 0 once finished
        state = step(state, action)
        actions.append(action)
    return state["total"], log_prob, torch.stack(actions, -1)


def to_routes(actions, m, end):
    """Split one action sequence into the m routes, as lists of prize nodes."""
    routes = [[]]
    for action in actions.tolist():
        if action == end:
            routes.append([])
        else:
            routes[-1].append(action)
    return routes[:m]


@torch.no_grad()
def solve(model, inst, choose, R=TRAJECTORIES, gen=None):
    """F4: best of R trajectories (the first greedy); prize recomputed on the original data."""
    model.eval()
    device = next(model.parameters()).device
    R = 1 if choose is greedy else R
    total, _, actions = rollout(model, scale(inst, device), choose, R, gen, greedy_first=True)
    routes = to_routes(actions[0, total[0].argmax()], inst["m"], len(inst["prizes"]) - 1)
    return sum(float(inst["prizes"][j]) for route in routes for j in route), routes
