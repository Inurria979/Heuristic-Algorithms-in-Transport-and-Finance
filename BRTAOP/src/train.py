"""REINFORCE training with a greedy rollout baseline (spec F6) and speed test (spec F7).

python src/train.py --out DIR --epochs N   trains into DIR, resuming DIR/last.pt if it exists
python src/train.py --speed                times this machine and extrapolates to one epoch
"""

import argparse
import copy
import csv
import os
import platform
import time
from pathlib import Path

import torch
from scipy.stats import ttest_rel

from decoding import greedy, native, rollout
from instances import M_RANGE, N_RANGE, generate, generator, training_batch
from model import Model

DEVICE = "cuda" if torch.cuda.is_available() else "cpu"
# steps per epoch, batch, sizes, and maps of each (n, m) in the two evaluation sets (57 x 175 = 9975)
SIZES = {"steps": 2700, "batch": 256, "n_range": N_RANGE, "m_range": M_RANGE, "per_size": 175}
LR, MAX_NORM, DECAY, ALPHA, PATIENCE = 1e-4, 1.0, 0.8, 0.05, 10
SEED_TRAIN, SEED_COMPARE, SEED_VALID = 1234, 2345, 4321


def setup(device):
    """A new run, holding everything a checkpoint needs."""
    torch.manual_seed(SEED_TRAIN)
    model = Model().to(device)
    return {"model": model,
            "reference": copy.deepcopy(model).eval(),
            "optimizer": torch.optim.Adam(model.parameters(), lr=LR),
            "data": generator(SEED_TRAIN),
            "sample": generator(SEED_TRAIN + 1, device),  # on CPU, 1234 would repeat the data stream
            "progress": {"epoch": 0, "stale": 0, "best": -float("inf"), "log": [],
                         "compare": generator(SEED_COMPARE).get_state()}}


def atomic_save(obj, path):
    """torch.save that never leaves a broken file behind."""
    partial = path.with_name(path.name + ".tmp")
    torch.save(obj, partial)
    os.replace(partial, path)


def save_run(run, path):
    """Checkpoint a run: generators and torch objects by their state, the progress as it is."""
    states = {key: value if key == "progress" else value.get_state() if isinstance(value, torch.Generator)
              else value.state_dict() for key, value in run.items()}
    atomic_save(states, path)


def load_run(run, path):
    """Restore a checkpoint into a run made by setup."""
    for key, state in torch.load(path, map_location="cpu", weights_only=True).items():
        if key == "progress":
            run[key] = state
        elif isinstance(run[key], torch.Generator):
            run[key].set_state(state)
        else:
            run[key].load_state_dict(state)


def make_set(gen, sizes, device):
    """A fixed set of maps: one batch for every (n, m) combination."""
    (n_low, n_high), (m_low, m_high) = sizes["n_range"], sizes["m_range"]
    return [generate(sizes["per_size"], n, m, gen, device)
            for n in range(n_low, n_high + 1) for m in range(m_low, m_high + 1)]


@torch.no_grad()
def greedy_prizes(model, maps):
    """Greedy prize of every map of a set."""
    model.eval()
    return torch.cat([rollout(model, batch, greedy)[0][:, 0] for batch in maps])


def train_steps(run, sizes, first):
    """REINFORCE steps on fresh maps; returns the mean sampled prize."""
    model, reference, optimizer, gen = run["model"], run["reference"], run["optimizer"], run["sample"]
    model.train()
    total, average = 0.0, None
    for _ in range(sizes["steps"]):
        maps = training_batch(sizes["batch"], run["data"], gen.device, sizes["n_range"], sizes["m_range"])
        prize, log_prob, _ = rollout(model, maps, native, gen=gen)
        if first:  # first epoch: exponential moving average of the batch prizes
            average = prize.mean() if average is None else DECAY * average + (1 - DECAY) * prize.mean()
            baseline = average
        else:
            with torch.no_grad():
                baseline = rollout(reference, maps, greedy)[0]
        optimizer.zero_grad()
        (-(prize - baseline) * log_prob).mean().backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), MAX_NORM)
        optimizer.step()
        total += prize.mean()  # stays on the device until the epoch ends
    return total.item() / sizes["steps"]


def challenge_reference(run, sizes):
    """One-sided paired t-test; a significantly better network becomes the reference."""
    gen = torch.Generator()
    gen.set_state(run["progress"]["compare"])  # rebuilds the current comparison set
    maps = make_set(gen, sizes, run["sample"].device)
    prizes = [greedy_prizes(run[name], maps).cpu().numpy() for name in ("model", "reference")]
    p_value = float(ttest_rel(*prizes, alternative="greater").pvalue)  # nan if all prizes are equal
    if p_value < ALPHA:
        run["reference"].load_state_dict(run["model"].state_dict())
        run["progress"]["compare"] = gen.get_state()  # the next epochs use a new set
    return p_value


def run_epoch(run, sizes, validation):
    """One epoch of F6: update the progress and tell whether the validation prize improved."""
    progress, start = run["progress"], time.perf_counter()
    train_prize = train_steps(run, sizes, first=progress["epoch"] == 0)
    p_value = challenge_reference(run, sizes)
    valid_prize = greedy_prizes(run["model"], validation).mean().item()
    improved = valid_prize > progress["best"]
    progress["best"] = max(progress["best"], valid_prize)
    progress["stale"] = 0 if improved else progress["stale"] + 1
    progress["epoch"] += 1
    progress["log"].append({"epoch": progress["epoch"], "train_prize": train_prize,
                            "valid_prize": valid_prize, "reference_updated": p_value < ALPHA,
                            "p_value": p_value, "seconds": round(time.perf_counter() - start, 1)})
    return improved


def write_log(log, path):
    """One CSV row per epoch."""
    with path.open("w", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=log[0].keys())
        writer.writeheader()
        writer.writerows(log)


def train(out, epochs, device=DEVICE, **changes):
    """Train up to `epochs` or PATIENCE epochs without improving; `changes` overrides SIZES."""
    sizes = SIZES | changes
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    run = setup(device)
    if (out / "last.pt").exists():
        load_run(run, out / "last.pt")
    validation = make_set(generator(SEED_VALID), sizes, device)
    while run["progress"]["epoch"] < epochs and run["progress"]["stale"] < PATIENCE:
        if run_epoch(run, sizes, validation):
            atomic_save(run["model"].state_dict(), out / "model.pt")
        write_log(run["progress"]["log"], out / "training_log.csv")
        save_run(run, out / "last.pt")  # written last: it commits the epoch
        print(run["progress"]["log"][-1], flush=True)


def on_gpu(device):
    """True for any CUDA device: "cuda", "cuda:0" or a torch.device."""
    return str(device).startswith("cuda")


def clock(device):
    """Wall time once the GPU has finished its queued work."""
    if on_gpu(device):
        torch.cuda.synchronize()
    return time.perf_counter()


def speed_test(timed=200, warmup=10, device=DEVICE, **changes):
    """F7: time training steps at the largest size and extrapolate to one epoch."""
    sizes = SIZES | changes
    n, m = sizes["n_range"][1], sizes["m_range"][1]
    largest = sizes | {"n_range": (n, n), "m_range": (m, m)}
    run = setup(device)
    if warmup:
        train_steps(run, largest | {"steps": warmup}, first=False)
    # the untrained reference closes its routes at once: time the baseline with the warmed-up network
    run["reference"].load_state_dict(run["model"].state_dict())
    start = clock(device)
    train_steps(run, largest | {"steps": timed}, first=False)
    step_s = (clock(device) - start) / timed
    maps = make_set(generator(SEED_VALID), sizes, device)
    start = clock(device)
    greedy_prizes(run["model"], maps)
    pass_s = clock(device) - start

    # a rollout lasts until its slowest map ends: a trained network may need up to n + m steps
    batch = training_batch(sizes["batch"], run["data"], device, (n, n), (m, m))
    with torch.no_grad():
        used = min(rollout(run["model"], batch, choose, gen=run["sample"])[2].shape[-1]
                   for choose in (native, greedy))
    hours = (sizes["steps"] * step_s + 3 * pass_s) / 3600  # passes: model, reference, validation
    gpu = on_gpu(device)
    print(f"GPU {torch.cuda.get_device_name() if gpu else 'none'}, python {platform.python_version()}, "
          f"torch {torch.__version__}, CUDA {torch.version.cuda}")
    print(f"seconds per training step (n={n}, m={m}, batch {sizes['batch']}): {step_s:.4f}")
    print(f"seconds per evaluation pass ({len(maps) * sizes['per_size']} maps): {pass_s:.1f}")
    print(f"peak GPU memory in GB: {torch.cuda.max_memory_reserved() / 2**30 if gpu else 0:.2f}")
    print(f"hours per epoch: {hours:.3f} (pessimistic: {hours * (n + m) / used:.3f})")


def main():
    """Command line: --speed, or --out DIR --epochs N."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--speed", action="store_true", help="run the speed test")
    parser.add_argument("--out", help="output folder of the training run")
    parser.add_argument("--epochs", type=int, help="maximum number of epochs")
    args = parser.parse_args()
    if args.speed:
        speed_test()
    elif args.out and args.epochs:
        train(args.out, args.epochs)
    else:
        parser.error("give --speed, or both --out and --epochs")


if __name__ == "__main__":
    main()
