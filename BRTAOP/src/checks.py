"""Checks of spec section 9 and of the training loop. Run with: uv run python src/checks.py"""

from itertools import permutations
from math import dist
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
import torch

from decoding import BETAS, STRATEGIES, TRAJECTORIES, geo, native, rollout, solve, to_routes
from env import feasible_mask, reset, step
from evaluate import SEED
from instances import check_routes, generate, generator, read_chao, read_table, scale
from model import Model
from train import DEVICE, SIZES, greedy_prizes, make_set, setup, train

torch.manual_seed(0)  # untrained weights whose greedy does visit nodes (those of seed 1234 do not)
UNTRAINED = Model().to(DEVICE).eval()
TINY = {"n_range": (8, 10), "m_range": (1, 2)}  # small maps to train on a laptop


def solve_all(inst):
    """Prize and routes of every strategy on one instance, verified on the original data."""
    gen = generator(SEED, DEVICE)
    results = {name: solve(UNTRAINED, inst, choose, gen=gen) for name, choose in STRATEGIES.items()}
    for prize, routes in results.values():
        assert np.isclose(prize, check_routes(inst, routes))
    return results


def originals(batch):
    """Split a generated batch into single instances in the format of read_chao."""
    arrays = (batch[key].double().numpy() for key in ("coords", "prizes", "dmax"))
    return [{"coords": c, "prizes": p, "dmax": float(d), "m": batch["m"]} for c, p, d in zip(*arrays)]


def check_all_trajectories(inst):
    """Sample many trajectories and validate every one of them, not only the best."""
    with torch.no_grad():
        total, _, actions = rollout(UNTRAINED, scale(inst, DEVICE), native, TRAJECTORIES,
                                    generator(SEED, DEVICE))
    end = len(inst["prizes"]) - 1
    assert not (actions == 0).any()
    assert ((actions == end).sum(-1) >= inst["m"]).all()
    for sequence in actions[0]:
        check_routes(inst, to_routes(sequence, inst["m"], end))
    return total


def best_by_enumeration(inst):
    """Optimum and optimal routes of a tiny one-vehicle instance, trying every ordered subset."""
    xy, end = inst["coords"], len(inst["prizes"]) - 1
    found = {}
    for size in range(end):
        for route in permutations(range(1, end), size):
            path = [0, *route, end]
            if sum(dist(xy[i], xy[j]) for i, j in zip(path, path[1:])) <= inst["dmax"] + 1e-9:
                found[route] = float(sum(inst["prizes"][j] for j in route))
    best = max(found.values())
    return best, [list(route) for route, prize in found.items() if prize == best]


def env_optimum(inst):
    """Best prize over every action sequence that the environment allows."""
    def visit(state):
        if state["closed"].item() == state["m"]:
            return [state["total"].item()]
        allowed = feasible_mask(state)[0, 0].nonzero().flatten()
        return [p for a in allowed for p in visit(step(state, a.view(1, 1)))]

    return max(visit(reset(scale(inst)))) * inst["prizes"].max()


def example():
    """The instance of spec section 2: two opposite nodes and room for only one."""
    return {"coords": np.array([[0, 0], [0.8, 0], [-0.8, 0], [0, 0]]),
            "prizes": np.array([0, 0.9, 0.5, 0]), "dmax": 2.0, "m": 1}


def check_verification():
    """The verification of solutions rejects long, repeated, depot and missing routes."""
    inst = example()
    assert check_routes(inst, [[1]]) == 0.9
    for routes in ([[1, 2]], [[1, 1]], [[3]], [[0]], [[1], []], []):
        try:
            check_routes(inst, routes)
        except AssertionError:
            continue
        raise AssertionError(f"invalid solution accepted: {routes}")


def check_example():
    """Spec section 2: two opposite nodes and room for only one; the optimum is 0.9."""
    inst = example()
    assert best_by_enumeration(inst) == (0.9, [[1]])
    assert np.isclose(env_optimum(inst), 0.9)
    results = solve_all(inst)
    assert all(prize <= 0.9 for prize, _ in results.values())
    assert results["native"][1] == [[1]]


def check_enumeration():
    """Five nodes and one vehicle: no method beats enumeration, sampling never loses to greedy."""
    for inst in originals(generate(8, 5, 1, generator(7))):
        optimum, _ = best_by_enumeration(inst)
        assert np.isclose(env_optimum(inst), optimum)
        results = solve_all(inst)
        for prize, _ in results.values():
            assert prize <= optimum + 1e-9
            assert prize >= results["greedy"][0] - 1e-9


def check_geo_frequencies(samples=200_000):
    """The position drawn by geo follows the truncated geometric among the feasible actions."""
    gen = generator(SEED, DEVICE)
    ranking = torch.tensor([7, 2, 9, 4, 1, 11], device=DEVICE)  # feasible actions, best first
    logp = torch.full((12,), -torch.inf, device=DEVICE)
    logp[ranking] = torch.linspace(-1.0, -6.0, len(ranking), device=DEVICE)
    for beta in BETAS:
        actions = geo(logp.expand(1, samples, -1), gen, beta)
        frequency = torch.bincount(actions.flatten(), minlength=12) / samples
        expected = torch.zeros(12, device=DEVICE)
        i = torch.arange(len(ranking), device=DEVICE)
        expected[ranking] = beta * (1 - beta) ** i / (1 - (1 - beta) ** len(ranking))
        assert frequency[expected == 0].sum() == 0
        assert (frequency - expected).abs().max() < 0.005


def check_same_depot():
    """Start and end at the same point: the start is never chosen and all routes are valid."""
    inst = originals(generate(1, 20, 3, generator(11)))[0]
    inst["coords"][-1] = inst["coords"][0]
    assert (check_all_trajectories(inst) > 0).any()
    solve_all(inst)  # every strategy gives valid routes


def check_chao():
    """The three test instances with an untrained network, validated on the original data."""
    for name, row in read_table("bks_chao.csv").items():
        inst, bks = read_chao(name), row["bks"]
        check_all_trajectories(inst)
        results = solve_all(inst)
        assert results["greedy"][0] > 0  # otherwise the comparisons with greedy would be empty
        for prize, _ in results.values():
            assert prize <= bks  # a prize above the best known almost surely means a bug
            assert prize >= results["greedy"][0]
        print(f"      {name}: " + ", ".join(f"{s} {p:.0f}" for s, (p, _) in results.items())
              + f" (BKS {bks:g}, untrained)")


def check_decoder_vehicles():
    """The decoder output changes when only the number of remaining vehicles changes."""
    maps = generate(1, 10, 3, generator(5), DEVICE)
    state = reset(maps)
    mask = feasible_mask(state)
    with torch.no_grad():
        cache = UNTRAINED.encode(maps)
        three, one = (UNTRAINED.decode(cache, state["cur"], state["closed"] + used, state["left"], mask)
                      for used in (0, 2))
    assert not torch.allclose(three, one)


def check_training():
    """A tiny training run clearly beats the same network untrained, greedy or sampled (CPU)."""
    maps = make_set(generator(99), SIZES | TINY | {"per_size": 200}, "cpu")  # not used to train or select
    with TemporaryDirectory() as out:
        train(out, 3, "cpu", steps=20, batch=64, per_size=32, **TINY)
        trained = Model()
        trained.load_state_dict(torch.load(Path(out) / "model.pt", weights_only=True))
    initial = setup("cpu")["model"].eval()  # the weights training started from
    with torch.no_grad():  # sampling them is close to a random feasible policy
        sampled = torch.cat([rollout(initial, b, native, gen=generator(SEED))[0] for b in maps]).mean().item()
    before = greedy_prizes(initial, maps).mean().item()
    after = greedy_prizes(trained, maps).mean().item()
    print(f"      prize on {200 * len(maps)} unseen maps: untrained {before:.3f} greedy and {sampled:.3f} "
          f"sampled, trained {after:.3f} greedy")
    assert after > 1.5 * max(before, sampled)


def same(a, b):
    """Exact equality of two checkpoints, ignoring the wall-clock column."""
    if isinstance(a, torch.Tensor):
        return torch.equal(a, b)
    if isinstance(a, dict):
        return a.keys() == b.keys() and all(same(a[k], b[k]) for k in a if k != "seconds")
    if isinstance(a, list):
        return len(a) == len(b) and all(map(same, a, b))
    return a == b or (a != a and b != b)  # nan p-values


def check_resume():
    """Stopping after two epochs and resuming gives the same result as not stopping (CPU)."""
    tiny = TINY | {"steps": 5, "batch": 16, "per_size": 16}
    with TemporaryDirectory() as whole, TemporaryDirectory() as parts:
        train(whole, 4, "cpu", **tiny)
        train(parts, 2, "cpu", **tiny)
        train(parts, 4, "cpu", **tiny)
        for name in ("last.pt", "model.pt"):
            assert same(*(torch.load(Path(folder) / name, weights_only=True) for folder in (whole, parts)))
        log = torch.load(Path(parts) / "last.pt", weights_only=True)["progress"]["log"]
        assert any(row["reference_updated"] for row in log[:2])  # the comparison set had to be rebuilt


if __name__ == "__main__":
    for check in (check_verification, check_example, check_enumeration, check_geo_frequencies, check_same_depot, check_chao,
                  check_decoder_vehicles, check_training, check_resume):
        check()
        print(f"OK    {check.__name__}: {check.__doc__}")
    print(f"All checks passed on {DEVICE}.")
