"""PSPLIB reader: sets j30, j60, j90 (480 instances each) and j120 (600).

Files *.sm are the original ones. best_known.csv has, for each instance, the optimum or
"lower..upper" or "..upper" when the source marks it as open; the upper value is the best known
makespan. They come from github.com/ptal/kobe-scheduling and may not be the latest ones.
Tasks: 0 = start, 1..n = real tasks, n+1 = end (dummies with no duration or resources).
"""
from collections import namedtuple
from pathlib import Path
import re
import numpy as np

Instance = namedtuple("Instance", "name N K dur req cap pred_ptr pred succ_ptr succ")
DATA = Path(__file__).parent.parent / "data"
SETS = ["j30", "j60", "j90", "j120"]


def _csr(lists):
    ptr = np.zeros(len(lists) + 1, np.int32)
    ptr[1:] = np.cumsum([len(l) for l in lists])
    return ptr, np.array([v for l in lists for v in l], np.int32)


def load(name):
    folder = next(s for s in reversed(SETS) if name.startswith(s))
    lines = (DATA / folder / f"{name}.sm").read_text().split("\n")
    at = lambda key: next(i for i, l in enumerate(lines) if l.startswith(key))
    ints = lambda l: [int(v) for v in l.split()]
    N = int(re.search(r":\s*(\d+)", lines[at("jobs")]).group(1))
    a, b, c = at("PRECEDENCE"), at("REQUESTS"), at("RESOURCEAVAIL")
    succ, pred = [[] for _ in range(N)], [[] for _ in range(N)]
    for l in lines[a + 2:a + 2 + N]:
        v = ints(l)
        assert len(v) == 3 + v[2]
        for s in v[3:]:
            succ[v[0] - 1].append(s - 1); pred[s - 1].append(v[0] - 1)
    rows = np.array([ints(l) for l in lines[b + 3:b + 3 + N]])
    cap = np.array(ints(lines[c + 2]), np.int32)
    return Instance(name, N, len(cap), rows[:, 2].astype(np.int32), rows[:, 3:].astype(np.int32),
                    cap, *_csr(pred), *_csr(succ))


def names(s):
    key = lambda n: tuple(int(v) for v in n[len(s):].split("_"))
    return sorted((p.stem for p in (DATA / s).glob("*.sm")), key=key)


def best_known(s):
    """{name: (lower bound or None, best known makespan)}"""
    out = {}
    for l in (DATA / s / "best_known.csv").read_text().split("\n")[1:]:
        if l.strip():
            n, v = l.strip().split(",")
            v = [int(x) if x.strip() else None for x in v.split("..")]
            out[n.removesuffix(".sm")] = (v[0], v[-1])
    return out


def cpm(ins):
    """Critical path length: the lower bound used in the paper for j60, j90 and j120."""
    f = np.zeros(ins.N, int)
    for j in range(ins.N):                       # PSPLIB numbers the tasks topologically
        p = ins.pred[ins.pred_ptr[j]:ins.pred_ptr[j + 1]]
        assert (p < j).all()
        f[j] = ins.dur[j] + (f[p].max() if len(p) else 0)
    return int(f[-1])
