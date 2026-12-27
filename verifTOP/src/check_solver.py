"""Judge a solver against the frozen TOP specification, in Lean, Verus and Python.

Usage, from `verifTOP/` (no need to activate the tools first):
    uv run python src/check_solver.py <model> [--out DIR] [--lang lean,verus,python]
`<model>` is a lowercase name (`hydrogen`, `haiku`, the reference `empty`...). The solver must
live in (Lean name = "Solver" + capitalised model, e.g. `SolverHydrogen`):
  Lean  : src/lean/Veriftop/Solver<Model>.lean (+ optional src/lean/Veriftop/Solver<Model>/*.lean),
          namespace Veriftop.Solver<Model>, `def solve : Instance → Solution`,
          `theorem solve_correct : SolverCorrect solve` (mandatory),
          `theorem solve_maximal : SolverMaximal solve` (optional);
          imports only Veriftop.Spec, Std/Std.* and its own Veriftop.Solver<Model>.* modules.
  Verus : src/rust/solver_<model>/solver.rs (one file), `use crate::spec::*;`,
          `pub fn solve(inst: &Instance) -> (sol: Solution)`, `requires` implied by `wf(inst@)`,
          `ensures` implying `feasible(inst@, solution_view(&sol))` (mandatory) and optionally
          `maximal(inst@, solution_view(&sol))`.
  Python: src/python/solver_<model>.py, `def solve(inst: Instance) -> Solution` with the
          docstring contract `pre: well_formed(inst)` / `post: feasible(inst, __return__)`.
The checks of each language are described in src/judge/{lean,verus,python}_judge.py. In Lean and
Verus a pass is a PROOF for every well-formed instance; in Python it is only a TEST result.
Outputs `lean.txt`, `verus.txt`, `python.txt`, `summary.txt` in DIR (default
`results/solvers/<model>/`). Exit 0 only if the frozen spec is unchanged and the MANDATORY claim
(feasibility) passes in every requested language (default: all three). Maximality is optional
and the score on `tiny` is informative: neither changes the exit code. This file is frozen.

THREAT MODEL. The judge protects against honest mistakes and CHEAP tricks of an AI writing a
solver (`sorry`, `assume`, new axioms, `cfg`, macros, obvious patches of the spec). It does NOT
protect against a determined attacker with arbitrary code execution: judging a solver means
compiling and running untrusted code (Lean runs code while compiling, CrossHair and the tests run
the Python solver), which extends the trusted base to that whole process. Only a sandbox (a
container or a separate machine) would close that; we have none. Within the model: the frozen
files are read into memory and checked BEFORE any solver code runs, the judge executes private
copies of them, code that could run at build time is never compiled, and the disk is checked
again at the end.
"""

import hashlib
import sys
from pathlib import Path

sys.dont_write_bytecode = True  # keep src/ free of __pycache__
sys.path.insert(0, str(Path(__file__).resolve().parent))
from judge.common import ROOT, changed_on_disk, load_frozen  # noqa: E402
from judge.lean_judge import judge_lean  # noqa: E402
from judge.python_judge import judge_python  # noqa: E402
from judge.verus_judge import judge_verus  # noqa: E402

JUDGES = {"lean": judge_lean, "verus": judge_verus, "python": judge_python}


def option(argv: list[str], flag: str, default: str) -> str:
    """Value after `flag` in argv, or the default."""
    if flag in argv and argv.index(flag) + 1 < len(argv):
        return argv[argv.index(flag) + 1]
    return default


def main(argv: list[str]) -> int:
    """Run every requested language for one model and write the outputs."""
    langs = option(argv, "--lang", "lean,verus,python").split(",")
    if not argv or not argv[0].isalnum() or not argv[0].islower() or set(langs) - set(JUDGES):
        print(__doc__)
        return 2
    model = argv[0]
    out_dir = Path(option(argv, "--out", str(ROOT / "results" / "solvers" / model)))
    out_dir = out_dir if out_dir.is_absolute() else ROOT / out_dir
    out_dir.mkdir(parents=True, exist_ok=True)
    frozen, start_problems = load_frozen()  # before any solver code runs
    fingerprint = hashlib.sha256(frozen.get("src/frozen_spec.sha256", b"")).hexdigest()
    results = {}
    for lang in langs:
        results[lang] = JUDGES[lang](model, frozen)
        (out_dir / f"{lang}.txt").write_text(results[lang]["log"], encoding="utf-8")
    end_problems = changed_on_disk(frozen)
    spec_ok = not start_problems and not end_problems
    ok = spec_ok and all(r["ok"] for r in results.values())
    lines = [f"model: {model}",
             f"frozen spec: {'unchanged' if spec_ok else 'MODIFIED'} (fingerprint {fingerprint})",
             *[f"  {p}" for p in start_problems + end_problems], "",
             "MANDATORY - feasibility (SolverCorrect):"]
    kinds = {"lean": "proof", "verus": "proof",
             "python": "tests only, assumes a non-malicious solver"}
    for lang, r in results.items():
        state = "PASS" if r["ok"] else "FAIL: " + "; ".join(r["problems"])
        lines.append(f"  {lang:<6} [{kinds[lang]}] {state}")
    lines += ["", "OPTIONAL - maximality (SolverMaximal):"]
    lines += [f"  {lang:<6} {r['maximal']}" for lang, r in results.items()]
    lines += ["", "INFORMATIVE - score on tiny (optimum 20):"]
    lines += [f"  {lang:<6} {r['score']}" for lang, r in results.items() if "score" in r]
    lines += ["", "Threat model: honest mistakes and cheap tricks, not a determined attacker (no sandbox).",
              f"VERDICT {model}: {'ACCEPTED' if ok else 'REJECTED'}"]
    summary = "\n".join(lines) + "\n"
    (out_dir / "summary.txt").write_text(summary, encoding="utf-8")
    print(summary, end="")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
