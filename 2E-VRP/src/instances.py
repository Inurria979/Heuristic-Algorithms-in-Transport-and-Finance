"""Instances for the two-echelon VRP with pickup and delivery (2E-VRP-PD).

The 80 benchmark files of Abdulkader et al. (2018) are not publicly available, so
  * a1            is the REAL first instance, transcribed from Table 6.1 of
                  Abdulkader's PhD thesis (Univ. of Manitoba, 2017). Optimum 386.91.
  * sa02 .. sa20  are SYNTHETIC small instances  (same |R|,|C| as a2..a20)
  * sb01 .. sb60  are SYNTHETIC large instances  (same |R|,|C| as b1..b60)
generated with the rules of Section 6.5.1 of the thesis (the ones the paper cites):
  coordinates U[0,100]; store demand U{25..50}; Q = 100; L = 480 min; 5 min per stop;
  3-5 products (small) or 10-20 (large); one unit of one product per customer.
Inventory of product p (D_p = total demand of p):
  tight      D_p * (1 + U[0.1,0.2])   shared out among the stores
  relaxed    D_p * (1 + U[0.5,1.0])   shared out among the stores
  abundant   D_p in EVERY store
sbXX, sb(XX+20) and sb(XX+40) share geometry and demands: only the inventory changes.

Nodes: 0 = depot, 1..R = stores (PL), R+1..R+C = customers (FAL).
Distance unit = 1 minute of travel.
"""
from collections import namedtuple
from pathlib import Path
import numpy as np

Instance = namedtuple("Instance", "name R C P Q L serv x y dem prod inv")
DIR = Path(__file__).parent.parent / "data"


def save(ins):
    with open(DIR / f"{ins.name}.txt", "w") as f:
        f.write(f"{ins.R} {ins.C} {ins.P} {ins.Q} {ins.L} {ins.serv}\n")
        for k in range(1 + ins.R + ins.C):      # x y store_demand product(-1 if none)
            f.write(f"{ins.x[k]:g} {ins.y[k]:g} {ins.dem[k]:g} {ins.prod[k]}\n")
        for r in range(ins.R):                  # inventory row of store r+1
            f.write(" ".join(str(v) for v in ins.inv[r]) + "\n")


def load(name):
    rows = (DIR / f"{name}.txt").read_text().split("\n")
    R, C, P = (int(v) for v in rows[0].split()[:3])
    Q, L, serv = (float(v) for v in rows[0].split()[3:])
    n = 1 + R + C
    a = np.array([[float(v) for v in l.split()] for l in rows[1:n + 1]])
    inv = np.array([[int(v) for v in l.split()] for l in rows[n + 1:n + 1 + R]], dtype=np.int64)
    return Instance(name, R, C, P, Q, L, serv, a[:, 0].copy(), a[:, 1].copy(),
                    a[:, 2].copy(), a[:, 3].astype(np.int64), inv)


def generate(name, R, C, P, scenario, seed):
    g = np.random.default_rng(seed)             # geometry and demand
    n = 1 + R + C
    x, y = g.integers(0, 101, n).astype(float), g.integers(0, 101, n).astype(float)
    dem = np.zeros(n); dem[1:R + 1] = g.integers(25, 51, R)
    prod = np.full(n, -1); prod[R + 1:] = g.integers(0, P, C)
    D = np.bincount(prod[R + 1:], minlength=P)
    h = np.random.default_rng([seed, {"tight": 1, "relaxed": 2, "abundant": 3}[scenario]])
    inv = np.zeros((R, P), dtype=np.int64)
    for p in range(P):
        if scenario == "abundant":
            inv[:, p] = D[p]
        else:
            lo, hi = (0.1, 0.2) if scenario == "tight" else (0.5, 1.0)
            total = int(np.ceil(D[p] * (1 + h.uniform(lo, hi))))
            inv[:, p] = h.multinomial(total, np.full(R, 1 / R))
    return Instance(name, R, C, P, 100, 480, 5, x, y, dem, prod, inv)


def a1():
    x = [95, 54, 19, 75, 60, 8, 35, 60, 48, 41]
    y = [66, 23, 40, 19, 20, 89, 42, 10, 93, 99]
    return Instance("a1", 3, 6, 3, 100, 480, 5, np.array(x, float), np.array(y, float),
                    np.array([0, 37, 42, 28, 0, 0, 0, 0, 0, 0], float),
                    np.array([-1, -1, -1, -1, 2, 1, 1, 0, 0, 1]),
                    np.array([[0, 2, 1], [1, 2, 0], [2, 0, 1]]))


SMALL = ["a1"] + [f"sa{k:02d}" for k in range(2, 21)]
LARGE = [f"sb{k:02d}" for k in range(1, 61)]
SCENARIOS = ["tight", "relaxed", "abundant"]


def scenario_of(name):
    return "small" if "a" in name else SCENARIOS[(int(name[2:]) - 1) // 20]


def build_all():
    DIR.mkdir(exist_ok=True)
    save(a1())
    g = np.random.default_rng(2026)
    k = 0
    for R in (3, 4, 5, 6):
        for C in (6, 9, 12, 15, 18):
            k += 1
            P = int(g.integers(3, 6))
            if k > 1:
                save(generate(f"sa{k:02d}", R, C, P, "tight", 1000 + k))
    k = 0
    for R in (10, 15, 20, 25):
        for C in (25, 50, 75, 100, 150):
            k += 1
            P = int(g.integers(10, 21))
            for s, sc in enumerate(SCENARIOS):
                save(generate(f"sb{k + 20 * s:02d}", R, C, P, sc, 2000 + k))


if __name__ == "__main__":
    build_all()
    print(len(list(DIR.glob("*.txt"))), "instances written")
