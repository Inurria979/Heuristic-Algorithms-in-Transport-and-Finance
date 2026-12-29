"""Test experiment of spec section 8 on the three Chao instances, and its figures.

python src/evaluate.py [--results DIR]   reads DIR/model.pt and DIR/training_log.csv (default results/)
                                         and writes test_runs.csv, test_summary.csv and figures/ there

In test_runs.csv the routes are separated by "|". Each route lists point indices joined by "-": the
0-based row of the point in the instance file, not counting its header.
"""

import argparse
import csv
import platform
import time
import warnings
from itertools import groupby
from operator import itemgetter
from pathlib import Path

import numpy as np
import torch
from matplotlib.figure import Figure
from matplotlib.ticker import MaxNLocator

from decoding import STRATEGIES, greedy, rollout, solve
from instances import check_routes, generator, read_chao, read_table, scale
from model import Model
from train import DEVICE, on_gpu, write_log

RESULTS = Path(__file__).resolve().parent.parent / "results"
SEED, REPEATS = 2026, 10  # seed of repetition r is SEED + r
CONFIDENT = 0.9  # top probability counted by the diagnostic (paper p. 16)
COLORS = ("#0072B2", "#E69F00", "#009E73", "#CC79A7")  # colour-blind safe, one per vehicle


def load_model(path):
    """Trained network in evaluation mode."""
    model = Model().to(DEVICE)
    model.load_state_dict(torch.load(path, map_location=DEVICE, weights_only=True))
    return model.eval()


def machine():
    """What the times are measured on."""
    if on_gpu(DEVICE):
        return torch.cuda.get_device_name()
    return f"CPU {platform.processor()}, {torch.get_num_threads()} threads"


def gap(prize, bks):
    """Percentage below the best known solution."""
    return 100 * (bks - prize) / bks


@torch.no_grad()
def confident_steps(model, inst):
    """Percentage of all greedy steps, forced ones included, whose top probability exceeds CONFIDENT."""
    model.eval()
    top = []

    def record(logp, gen):
        top.append(logp.max().exp().item())
        return greedy(logp)

    rollout(model, scale(inst, DEVICE), record)
    return 100 * np.mean(np.array(top) > CONFIDENT)


def timed_runs(model, inst, name):
    """Timed runs of one method on one instance, after an untimed warm-up call."""
    choose = STRATEGIES[name]
    solve(model, inst, choose, gen=generator(SEED, DEVICE))
    for repetition in range(1 if choose is greedy else REPEATS):
        gen = generator(SEED + repetition, DEVICE)
        start = time.perf_counter()
        claimed, routes = solve(model, inst, choose, gen=gen)  # ends on the CPU, so the GPU has finished
        yield repetition, claimed, routes, time.perf_counter() - start


def run_instance(model, instance, inst, bks):
    """One verified row per run of every method."""
    rows = []
    for name in STRATEGIES:
        method, _, beta = name.partition(" ")
        for repetition, claimed, routes, seconds in timed_runs(model, inst, name):
            prize = check_routes(inst, routes)
            assert np.isclose(claimed, prize), f"{instance}, {name}: solve says {claimed}, routes give {prize}"
            if prize > bks:
                warnings.warn(f"{instance}, {name}: prize {prize:g} above the BKS {bks:g}; check {routes}")
            rows.append({"instance": instance, "method": method, "beta": beta, "repetition": repetition,
                         "seed": "" if method == "greedy" else SEED + repetition, "prize": prize,
                         "gap": gap(prize, bks), "seconds": round(seconds, 4),
                         "visited": sum(map(len, routes)), "routes": routes, "device": machine()})
    return rows


def summarise(runs, references, confident):
    """Statistics per instance and method, followed by the mean gap of each method."""
    rows = []
    for (instance, method, beta), group in groupby(runs, itemgetter("instance", "method", "beta")):
        group = list(group)
        prizes = [run["prize"] for run in group]
        rows.append({"instance": instance, "method": method, "beta": beta, "runs": len(group),
                     "mean_prize": np.mean(prizes), "best_prize": max(prizes), "worst_prize": min(prizes),
                     "gap": gap(np.mean(prizes), references[instance]["bks"]),
                     "seconds": round(np.mean([run["seconds"] for run in group]), 4),
                     "greedy_confident_steps_pct": confident[instance] if method == "greedy" else "",
                     **references[instance], "device": group[0]["device"]})
    for key in dict.fromkeys((row["method"], row["beta"]) for row in rows):
        gaps = [row["gap"] for row in rows if (row["method"], row["beta"]) == key]
        rows.append({"instance": "all", "method": key[0], "beta": key[1], "gap": np.mean(gaps)})
    return rows


def as_text(routes, end):
    """Routes in the format of test_runs.csv, depots included."""
    return "|".join("-".join(map(str, [0, *route, end])) for route in routes)


def plot_learning_curve(log_path, path):
    """Greedy prize on the validation set and sampled prize in training, per epoch."""
    with log_path.open(newline="") as file:
        log = list(csv.DictReader(file))
    figure = Figure(figsize=(6, 4))
    ax = figure.subplots()
    for column, label, color in zip(("valid_prize", "train_prize"),
                                    ("validation, greedy", "training, sampled"), COLORS):
        ax.plot([int(row["epoch"]) for row in log], [float(row[column]) for row in log],
                ".-", color=color, label=label)
    ax.set(xlabel="Epoch", ylabel="Mean prize per map", title="Learning curve")
    ax.xaxis.set_major_locator(MaxNLocator(integer=True))
    ax.grid(alpha=0.3)
    ax.legend()
    figure.savefig(path, dpi=200, bbox_inches="tight")


def plot_routes(inst, routes, title, path):
    """Map of one solution; the area of a node grows with its prize."""
    xy, prizes = inst["coords"], inst["prizes"]
    end = len(prizes) - 1
    area = 15 + 80 * prizes / prizes.max()
    figure = Figure(figsize=(6, 6))
    ax = figure.subplots()
    ax.scatter(*xy[1:end].T, s=area[1:end], color="0.75", label="node not visited")
    for vehicle, (route, color) in enumerate(zip(routes, COLORS), 1):
        ax.plot(*xy[[0, *route, end]].T, color=color, label=f"vehicle {vehicle}: prize {prizes[route].sum():g}")
        ax.scatter(*xy[route].T, s=area[route], color=color, zorder=3)
    ax.plot(*xy[0], "ks", markersize=9, zorder=4, label="start depot")
    ax.plot(*xy[end], "k*", markersize=13, zorder=4, label="end depot")
    ax.set(xlabel="x", ylabel="y", title=title, aspect="equal", adjustable="datalim")
    ax.legend(loc="upper left", bbox_to_anchor=(1.02, 1))
    figure.savefig(path, dpi=200, bbox_inches="tight")


def evaluate(results):
    """Run the experiment with results/model.pt and write its tables and figures into results."""
    results = Path(results)
    figures = results / "figures"
    figures.mkdir(exist_ok=True)
    plot_learning_curve(results / "training_log.csv", figures / "learning_curve.png")

    model = load_model(results / "model.pt")
    top = read_table("top_reference.csv")
    references = {name: row | top[name] for name, row in read_table("bks_chao.csv").items()}
    instances = {name: read_chao(name) for name in references}
    runs, confident = [], {}
    for name, inst in instances.items():
        confident[name] = confident_steps(model, inst)
        runs += run_instance(model, name, inst, references[name]["bks"])

    summary = summarise(runs, references, confident)
    write_log([run | {"routes": as_text(run["routes"], len(instances[run["instance"]]["prizes"]) - 1)}
               for run in runs], results / "test_runs.csv")
    write_log(summary, results / "test_summary.csv")

    for name, inst in instances.items():
        best = max((run for run in runs if run["instance"] == name), key=itemgetter("prize"))  # first of ties
        method = f"{best['method']} {best['beta']}".strip()
        title = f"{name}: prize {best['prize']:g}, BKS {references[name]['bks']:g} ({method})"
        plot_routes(inst, best["routes"], title, figures / f"routes_{name}.png")
    print((results / "test_summary.csv").read_text())


def main():
    """Command line: optionally, the folder to read from and write to."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--results", type=Path, default=RESULTS, help="folder with model.pt and training_log.csv")
    evaluate(parser.parse_args().results)


if __name__ == "__main__":
    main()
