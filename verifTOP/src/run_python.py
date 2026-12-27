"""Run every Python demo of verifTOP (levels 1-4) and save the literal tool output in results/python/.

Usage, from `verifTOP/` (about 1 minute):  uv run python src/run_python.py
First it checks that the frozen specification is unchanged (`check_spec.py`); then, for each demo,
the GOOD file must pass its tool and the BUG twin in `src/python/bugs/` must be REJECTED:
  01 mypy --strict      types: clean on all of src/python/, five errors in the bug file;
  02 pytest+Hypothesis  random tests: 4 properties pass; the bug is refuted with a shrunk case;
  03 CrossHair          symbolic contracts: no finding; the bug gets a counterexample;
  04 z3                 proofs: everything proved; the bug's lemma is refuted with a model.
Each step writes one `.txt` (paths made relative, timings replaced by <t>) plus `summary.txt`.
Exit code 0 only if every step behaves as expected.
What this does NOT show: that the tools are right (they are the base of trust, see each demo's
header) nor that the demos cover every property in every tool.
"""

import os
import re
import subprocess
import sys
import time
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PY = ROOT / "src" / "python"
OUT = ROOT / "results" / "python"
GOOD_TYPED = sorted(p.relative_to(ROOT).as_posix() for p in [*PY.glob("*.py"), *PY.glob("bugs/0[234]*.py")])


@dataclass(frozen=True)
class Step:
    """One tool run: the command, whether it must pass, and text that must appear in its output."""

    name: str
    cmd: list[str]
    must_pass: bool
    expect: str  # regex that must match the output
    forbid: str = r"(?!)"  # regex that must NOT match (default: never matches)


def clean(text: str) -> str:
    """Make the output portable: no absolute paths, no Windows separators in paths, no timings."""
    for root in (str(ROOT), ROOT.as_posix()):
        text = text.replace(root, "<verifTOP>")
    text = re.sub(r"[\w<>.\-]+(?:\\[\w.\-]+)+", lambda m: m.group(0).replace("\\", "/"), text)  # path tokens
    text = re.sub(r"\d+\.\d+ seconds", "<t> seconds", text)
    text = re.sub(r"Typical runtimes: .*", "Typical runtimes: <t>", text)
    return re.sub(r"in \d+\.\d+s", "in <t>s", text).replace("\r\n", "\n")


def tool(*args: str) -> list[str]:
    """Command line that runs a module of the active Python (venv) as `python -m ...`."""
    return [sys.executable, "-m", *args]


def steps() -> list[Step]:
    """The eight tool runs, in reading order."""
    mypy = tool("mypy", "--config-file", "src/python/mypy.ini", "--strict", "--cache-dir", "ignore/cache/mypy")
    pytest = tool("pytest", "-p", "no:cacheprovider", "-q", "--hypothesis-show-statistics")
    crosshair = tool("crosshair", "check", "--per_condition_timeout", "10")
    return [
        Step("01_types_mypy", [*mypy, *GOOD_TYPED], True, r"Success: no issues found in \d+ source files"),
        Step("01_types_mypy_bug", [*mypy, "src/python/bugs/01_types_mypy_bug.py"], False,
             r"(?s)(?=.*\[arg-type\])(?=.*\[return-value\])(?=.*\[misc\]).*Found 5 errors"),
        Step("02_properties_hypothesis", [*pytest, "src/python/02_properties_hypothesis.py"], True, r"4 passed",
             r"FAILED|[1-9]\d* failed"),
        Step("02_properties_hypothesis_bug", [*pytest, "src/python/bugs/02_properties_hypothesis_bug.py"], False,
             r"(?s)Failing test case.*1 failed"),
        Step("03_contracts_crosshair", [*crosshair, "src/python/03_contracts_crosshair.py"], True,
             r"(?s)\A\s*\Z"),
        Step("03_contracts_crosshair_bug", [*crosshair, "src/python/bugs/03_contracts_crosshair_bug.py"], False,
             r"false when calling check_route_length"),
        Step("04_proofs_z3", [sys.executable, "src/python/04_proofs_z3.py"], True, r"ALL PROVED",
             r"NOT PROVED"),
        Step("04_proofs_z3_bug", [sys.executable, "src/python/bugs/04_proofs_z3_bug.py"], False,
             r"NOT PROVED: counterexample found by z3"),
    ]


def run_step(step: Step, env: dict[str, str]) -> tuple[bool, str, float]:
    """Run one step; ok = behaved as expected (passed if must_pass, was rejected otherwise)."""
    t0 = time.time()
    proc = subprocess.run(step.cmd, cwd=ROOT, env=env, capture_output=True, text=True, encoding="utf-8")
    text = clean(proc.stdout + proc.stderr)
    passed = proc.returncode == 0
    ok = passed == step.must_pass and re.search(step.expect, text) is not None \
        and re.search(step.forbid, text) is None
    return ok, text, time.time() - t0


def main() -> int:
    """Check the frozen spec, run all steps, write results/python/, return the exit code."""
    env = {**os.environ, "PYTHONPATH": str(PY), "MYPYPATH": str(PY), "PYTHONDONTWRITEBYTECODE": "1",
           "HYPOTHESIS_STORAGE_DIRECTORY": str(ROOT / "ignore" / "cache" / "hypothesis"),
           "PYTHONIOENCODING": "utf-8"}
    OUT.mkdir(parents=True, exist_ok=True)
    for old in OUT.glob("*.txt"):
        old.unlink()
    spec = subprocess.run([sys.executable, "src/check_spec.py"], cwd=ROOT, env=env, capture_output=True, text=True,
                          encoding="utf-8")
    (OUT / "00_frozen_spec.txt").write_text(clean(spec.stdout + spec.stderr), encoding="utf-8")
    if spec.returncode != 0:
        print("FROZEN SPEC CHANGED: refusing to run (see results/python/00_frozen_spec.txt)")
        return 1
    lines = ["00_frozen_spec: ok (specification unchanged)"]
    all_ok = True
    for step in steps():
        ok, text, secs = run_step(step, env)
        (OUT / f"{step.name}.txt").write_text(text, encoding="utf-8")
        verdict = ("passed as expected" if step.must_pass else "rejected as expected") if ok else "UNEXPECTED"
        lines.append(f"{step.name}: {verdict}")
        print(f"{step.name:<32} {verdict} ({secs:.1f} s)")
        all_ok &= ok
    lines.append("ALL AS EXPECTED" if all_ok else "SOMETHING UNEXPECTED")
    (OUT / "summary.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(lines[-1])
    return 0 if all_ok else 1


if __name__ == "__main__":
    sys.exit(main())
