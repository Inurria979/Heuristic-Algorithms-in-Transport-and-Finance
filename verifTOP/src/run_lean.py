"""Run every Lean demo and its failing twin; save the literal tool output in results/lean/.

Usage, from `verifTOP/` (the script activates the tools of ignore/tools/ itself):
    uv run python src/run_lean.py            (about 1 minute)
What it checks, each step saved as a `.txt` with the literal output of the tool:
  01 `check_spec.py`: the frozen specification has not changed;
  02 no escape hatch (`sorry`, `admit`, `axiom`, `native_decide`, `unsafe`, ...) in the code of
     `src/lean/Veriftop/Demo/` (comments and strings are ignored by the scanner);
  03 `lake build`: the library (spec + demos) compiles with no error and no warning (a `sorry`
     is only a warning, so warnings count as failure);
  04 `#print axioms` of every main theorem (`Veriftop/Demo/Axioms.lean`): only `propext`,
     `Classical.choice`, `Quot.sound` or none; any other axiom (`sorryAx`, a `native_decide`
     axiom, a user `axiom`) fails;
  05 `leanchecker`: the kernel replays the compiled demos (catches proofs never kernel-checked);
  06+ each file of `src/lean/Bugs/` must be REJECTED: a compile error, or a warning, or a
     non-standard axiom, and the `EXPECT:` lines of the file must appear in the output.
Exit code 0 only if everything behaves as expected; `summary.txt` lists each step.
What this does NOT show: that the statements mean what you intend (read `Spec.lean`), or anything
beyond the tiny instance for the computed facts.
"""

import re
import subprocess
import sys
import time
from pathlib import Path

sys.dont_write_bytecode = True  # importing the judge must not leave __pycache__ in src/
sys.path.insert(0, str(Path(__file__).resolve().parent))
from judge.common import LEAN_DIR, ROOT, run, scan  # noqa: E402

OUT = ROOT / "results" / "lean"
DEMO = LEAN_DIR / "Veriftop" / "Demo"
BUGS = LEAN_DIR / "Bugs"
HATCHES = [r"\bsorry\b", r"\badmit\b", r"\baxiom\b", r"\bnative_decide\b", r"\bunsafe\b",
           r"\bpartial\b", r"\bimplemented_by\b", r"\bextern\b"]
STANDARD = {"propext", "Classical.choice", "Quot.sound"}
# bugs that COMPILE (exit code 0) but must still be flagged by a warning or an axiom
COMPILES_BUT_FLAGGED = {"SorryScore", "NativeDecideTrust"}
AXIOM_LINE = re.compile(r"'([^']+)' (?:depends on axioms: \[(.*)\]|does not depend on any axioms)")


def demo_files() -> list[Path]:
    """The Lean sources of the demos."""
    return sorted(DEMO.glob("*.lean"))


def step_spec() -> tuple[bool, str]:
    """The frozen files match the recorded hashes."""
    proc = subprocess.run([sys.executable, str(ROOT / "src" / "check_spec.py")], capture_output=True,
                          text=True, encoding="utf-8", errors="replace")
    return proc.returncode == 0, proc.stdout + proc.stderr


def step_hatches() -> tuple[bool, str]:
    """No escape hatch in the code of the demos."""
    hits = scan(demo_files(), [(p, False) for p in HATCHES], lean=True)  # searched in code only
    files = ", ".join(p.relative_to(ROOT).as_posix() for p in demo_files())
    text = f"scanned: {files}\n" + "".join(h + "\n" for h in hits)
    return not hits, text + ("no escape hatch\n" if not hits else "ESCAPE HATCH FOUND\n")


def step_build() -> tuple[bool, str]:
    """`lake build` succeeds without warnings."""
    rc, out = run(["lake", "build"], LEAN_DIR)
    out = "\n".join(ln for ln in out.splitlines() if not ln.startswith("trace:")) + "\n"
    low = out.lower()
    ok = rc == 0 and "warning" not in low and "sorry" not in low and "error" not in low \
        and "Build completed successfully" in out
    return ok, out


def axiom_report(out: str) -> tuple[list[str], list[str]]:
    """(theorems seen, bad lines) in the output of `#print axioms`; bad = non-standard axioms."""
    seen, bad = [], []
    for name, axioms in AXIOM_LINE.findall(out):
        seen.append(name)
        extra = {a.strip() for a in axioms.split(",") if a.strip()} - STANDARD
        if extra:
            bad.append(f"{name}: non-standard axioms {sorted(extra)}")
    return seen, bad


def step_axioms() -> tuple[bool, str]:
    """Every theorem listed in Axioms.lean depends only on the standard axioms."""
    rc, out = run(["lake", "env", "lean", "Veriftop/Demo/Axioms.lean"], LEAN_DIR)
    wanted = re.findall(r"^#print axioms (\S+)", (DEMO / "Axioms.lean").read_text(encoding="utf-8"),
                        flags=re.M)
    seen, bad = axiom_report(out)
    missing = [w for w in wanted if w not in seen]
    ok = rc == 0 and not bad and not missing and len(wanted) > 0
    note = f"{len(seen)}/{len(wanted)} theorems reported; allowed axioms: {sorted(STANDARD)}\n"
    note += "".join(b + "\n" for b in bad) + "".join(f"MISSING {m}\n" for m in missing)
    return ok, out + note + ("axioms as expected\n" if ok else "UNEXPECTED AXIOMS\n")


def step_leanchecker() -> tuple[bool, str]:
    """The kernel replays the compiled demo modules."""
    ok, text = True, ""
    for mod in ("Length", "Removal", "Score", "Tiny"):
        rc, out = run(["lake", "env", "leanchecker", f"Veriftop.Demo.{mod}"], LEAN_DIR)
        text += out + f"(leanchecker exit code {rc})\n"
        ok &= rc == 0
    return ok, text


def check_bug(path: Path) -> tuple[bool, str, str]:
    """Run one failing twin; return (as expected, log text, one-line verdict)."""
    rel = path.relative_to(LEAN_DIR).as_posix()
    rc, out = run(["lake", "env", "lean", rel], LEAN_DIR)
    expects = [e.strip() for e in re.findall(r"EXPECT: (.+)", path.read_text(encoding="utf-8"))]
    missing = [e for e in expects if e not in out]
    _, bad_axioms = axiom_report(out)
    # the native_decide axiom is named `<thm>._native.native_decide.ax_1_1`: not in the whitelist
    flagged = rc != 0 or "warning" in out.lower() or bool(bad_axioms) or "sorryAx" in out
    compiles = path.stem in COMPILES_BUT_FLAGGED
    ok = flagged and (rc == 0) == compiles and not missing
    how = ("compiled but flagged (warning/axiom)" if compiles else f"error (exit code {rc})")
    verdict = f"{path.stem:<22} {'rejected as expected' if ok else 'NOT AS EXPECTED'}: {how}"
    if missing:
        verdict += f"; missing {missing}"
    return ok, out + f"(exit code {rc}; expected lines: {expects})\n", verdict


def main() -> int:
    """Run all steps, save each output and the summary; 0 if all as expected."""
    OUT.mkdir(parents=True, exist_ok=True)
    steps = [("01_frozen_spec", step_spec), ("02_no_escape_hatch", step_hatches),
             ("03_lake_build", step_build), ("04_axioms", step_axioms),
             ("05_leanchecker", step_leanchecker)]
    summary, all_ok = [], True

    def record(name: str, ok: bool, text: str, secs: float, extra: str = "") -> None:
        nonlocal all_ok
        (OUT / f"{name}.txt").write_text(text, encoding="utf-8")
        summary.append(f"{'ok  ' if ok else 'FAIL'} {name} ({secs:.1f} s){extra}")
        print(summary[-1], flush=True)
        all_ok &= ok

    for name, fn in steps:
        t0 = time.perf_counter()
        ok, text = fn()
        record(name, ok, text, time.perf_counter() - t0)
        if name == "03_lake_build" and not ok:  # the bugs and axioms need the built library
            break
    else:
        for i, path in enumerate(sorted(BUGS.glob("*.lean")), start=6):
            t0 = time.perf_counter()
            ok, text, verdict = check_bug(path)
            record(f"{i:02d}_bug_{path.stem}", ok, text, time.perf_counter() - t0,
                   f" -> {verdict[len(path.stem):].strip()}")
    summary.append("ALL CHECKS AS EXPECTED" if all_ok else "SOME CHECK FAILED")
    (OUT / "summary.txt").write_text("\n".join(summary) + "\n", encoding="utf-8")
    print(summary[-1])
    return 0 if all_ok else 1


if __name__ == "__main__":
    sys.exit(main())
