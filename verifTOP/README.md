# verifTOP: formal verification of the Team Orienteering Problem

Small, explainable programs that show **what formal verification is and why it can help when an AI
writes the code**, using the Team Orienteering Problem (TOP): `m` vehicles leave a start depot, visit
customers that each pay a prize, and reach an end depot within a route limit `tmax`; the goal is to
maximise the prize collected. The same TOP specification is written in three languages (Lean 4,
Rust + Verus and Python) and checked with six tools of growing strength: `mypy --strict`, Hypothesis,
CrossHair, z3, Verus and Lean. Two small AI models then write a greedy insertion heuristic **and its
proof** in all three languages, against a specification they cannot edit.

> **Own side experiment of the authors, not part of the course.** The goal is didactic, not benchmark
> results: every number below comes from a file in [`results/`](results/). The full explanation, in
> Spanish, is in [`docs/guia_verificacion_formal.md`](docs/guia_verificacion_formal.md); read it first.

## The idea in four pieces

| # | Piece | Where |
|---|---|---|
| 1 | **Specification**: what a correct answer is (a feasible set of routes). A person reads and trusts only this. | [`src/lean/Veriftop/Spec.lean`](src/lean/Veriftop/Spec.lean) and its twins [`src/rust/spec.rs`](src/rust/spec.rs), [`src/python/top_spec.py`](src/python/top_spec.py) |
| 2 | **Heuristic**: the code that solves the problem. | `src/lean/Veriftop/Solver*.lean`, `src/rust/solver_*/solver.rs`, `src/python/solver_*.py` |
| 3 | **Proof**: an argument that the heuristic meets the specification **for every instance**. | next to the heuristic (Lean, Verus); Python only has tests |
| 4 | **Verifier core**: the Lean kernel, or Verus + z3. It **checks** the proof; it does not invent it. | `ignore/tools/` (installed locally) |

The frozen solver theorem is `SolverCorrect solve := ∀ inst, WellFormed inst → Feasible inst (solve inst)`.
It guarantees **feasibility, not quality**: the solver that returns no route satisfies it.

## Layout

| Folder | Contents |
|---|---|
| `src/python/` | the frozen Python spec, the four Python levels (`01`–`04` and their `bugs/` twins), Python solvers |
| `src/rust/` | the frozen Verus spec, the five Verus demos (`demos/`, with `demos/bugs/`), Verus solvers, the harnesses |
| `src/lean/` | Lake project for Lean 4 without Mathlib: spec, demos (`Veriftop/Demo/`), failing twins (`Bugs/`), solvers, `JudgeLean.lean` |
| `src/judge/`, `src/judge_cases/` | the judge of solvers (Python scanner + semantic checks) and the 39 cases that test it |
| `src/run_*.py`, `src/check_*.py` | runners, the judge (`check_solver.py`) and the freezing check (`check_spec.py`) |
| `src/install_tools.ps1`, `src/env.ps1`, `src/env.sh` | install the isolated toolchains / activate them in a shell |
| `data/` | Chao instances `p1.2.d`, `p1.3.e` (copied unmodified from `TOP/data/`), `bks_chao.csv`, and `tiny.txt`, a 6-node didactic instance with optimum 20 (format described in its header) |
| `docs/` | the 3-page article on how the work was shared between person, AI and proof checker ([PDF](<docs/Javier S Jesus I Formal Verification of the Team Orienteering Problem.pdf>)), the guide [`guia_verificacion_formal.md`](docs/guia_verificacion_formal.md) (Spanish) and the hand-over notes [`scratchpad.md`](docs/scratchpad.md) (Spanish) |
| `results/` | literal output of every tool: `python/`, `verus/`, `lean/`, `spec/` (sanity, judge cases) and `solvers/{haiku,hydrogen}/` |
| `ignore/` | not in git; `ignore/tools/` holds the toolchains |

## Set-up (Windows, nothing global)

Every toolchain is installed **inside the project**, like a virtual environment: delete
`ignore/tools/` and `.venv/` and nothing is left on the machine. No PATH, registry or
`%USERPROFILE%` changes.

```powershell
cd verifTOP
uv sync                                                    # Python 3.14 + z3, CrossHair, Hypothesis, mypy, pytest
powershell -ExecutionPolicy Bypass -File src\install_tools.ps1   # Lean (elan), Rust 1.100.1 and Verus into ignore\tools\ (~4 GB, several minutes)
. src\env.ps1                                              # per session; Git Bash: source src/env.sh
```

Pinned versions: Lean `v4.36.0` (elan `v4.5.0`), Verus release `0.2026.12.06.d8ac11a`, which
requires Rust `1.100.1`, plus the versions in `uv.lock`. The Rust that Verus needs lives in
`ignore/tools/rustup` and `ignore/tools/cargo`, separate from any global Rust.

Check that everything works (from `verifTOP/`, environment active):

```powershell
uv run python -c "import z3, crosshair, hypothesis"        # Python libraries
cd src\lean; lake build; cd ..\..                          # Lean: "Build completed successfully"
verus src\rust\trivial.rs                                  # Verus: "2 verified, 0 errors"
```

## Running

From `verifTOP/`. The runners activate the tools of `ignore/tools/` themselves and write the literal
tool output to `results/`; each exits with 0 only if **everything behaves as expected** (good demos pass,
buggy twins are rejected). They are heavy on memory (Lean, Verus and CrossHair): run them **one at a time**.

| Command | What it checks | Time |
|---|---|---|
| `uv run python src/run_python.py` | levels 1–4: mypy, Hypothesis, CrossHair, z3 | ~1 min |
| `uv run python src/run_verus.py` | level 5: five Verus demos + four failing twins | ~30 s |
| `uv run python src/run_lean.py` | level 6: Lean demos, five failing twins, axioms, `leanchecker` | ~1 min |
| `uv run python src/run_spec.py` | spec sanity, reference solvers and the 39 judge cases | ~11 min |
| `uv run python src/check_solver.py <model>` | **the judge** on a solver (`haiku`, `hydrogen`, `empty`; `--lang`, `--out`) | ~2 min |
| `uv run python src/check_spec.py` | has any frozen file changed? (`--freeze` re-freezes, only after a review) | <1 s |

## Results

**The ladder of guarantees** (same problem, growing strength; each demo has a twin with a planted bug that
the tool must reject; `results/python/`, `results/verus/`, `results/lean/`):

| Level | Tool | What it gives | Planted bug caught as |
|---|---|---|---|
| 1 | mypy `--strict` | types, for every input | five type errors (`arg-type`, `return-value`, `misc`) |
| 2 | Hypothesis | 4 properties × 400 random cases | duplicate customer across routes, shrunk to `((2,), (2,))` |
| 3 | CrossHair | symbolic search within a time limit | route length forgetting the return leg; but it **misses** the duplicates bug |
| 4 | z3 | proofs (the negation is `unsat`), tiny-instance optimality certificate (20) | removal lemma without the triangle inequality: counterexample from z3 |
| 5 | Verus | the real Rust code meets its contract for every input (17, 22, 18, 18 verified) | `postcondition not satisfied`, `invariant not satisfied before loop`, `precondition not satisfied` |
| 6 | Lean 4 | induction over all route lengths; optimality of `tiny` for every solution; 18 theorems with standard axioms only | `omega` counterexample, `decide` proves a claim false, `sorry` (`sorryAx`) and `native_decide` (extra axiom) flagged |

**The specification is tested before it is trusted.** `tiny` (`data/tiny.txt`, optimum 20) is written by
hand in the three languages and checked identical to the data file; the spec accepts the optimum and
rejects seven infeasible solutions, each breaking exactly one rule (`results/spec/`). The spec and the
judge are frozen: `src/check_spec.py` stores a SHA-256 for every file (64) and one fingerprint
(`results/spec/10_frozen_hash.txt`).

**Two small models write the heuristic and the proof** (`results/solvers/`; both ACCEPTED by the judge):

| | Haiku | Hydrogen |
|---|---|---|
| Greedy | vehicle by vehicle, best prize that fits | global: best (prize, −length increase) over all routes |
| Feasibility (mandatory) | Lean, Verus: proved; Python: tests (428/428) | same |
| Maximality (optional) | Lean proved; Verus not proved; Python 428/428 | Lean and Verus proved; Python 428/428 |
| Score on `tiny` (optimum 20) | 20 | 20 |
| Lines (Lean / Verus / Python) | 577 / 536 / 69 | 526 / 817 / 103 |

Proving costs far more than programming: in Lean the heuristic of Haiku is 33 lines of code against 418 of proof.
A passing Python judge is only a test result (the summary says `tests only, assumes a non-malicious solver`).

**The judge is verified too.** Reviewers broke it round after round (comments hiding code, a Lean
`#eval` that replaced the checker while compiling, a Python solver patching the judge, empty comments
between tokens, import aliases, Rust raw identifiers…); each hole closed with a semantic check instead of a longer blacklist
of words. The 39 frozen cases (36 that must be rejected, 3 legitimate ones that must be accepted) are
in `src/judge_cases/` and `results/spec/09_judge_cases_rejected.txt`.
**Threat model: honest mistakes and cheap tricks, not a determined attacker** (no sandbox).

## What formal verification does not give

Solution quality (the empty solver passes), anything not written in the specification, running time,
the code around the verified part (file reading), and a specification that matches what you have in
mind: only a person can say that. One of the authors has reviewed the three specifications (Lean, Verus and Python);
nobody has read the rest of the code (heuristics, proofs, demos and judge). See
sections 1.5 and 3 of the [guide](docs/guia_verificacion_formal.md).
