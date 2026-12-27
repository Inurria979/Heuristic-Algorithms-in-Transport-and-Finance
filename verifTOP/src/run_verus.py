"""Run every Verus demo of verifTOP and save the literal tool output in results/verus/.

Usage, from `verifTOP/` (the script activates the tools of ignore/tools/ itself):
    uv run python src/run_verus.py            (about 1 minute)
Steps, each saved as a `.txt` with the literal output of Verus (timing in summary.txt):
  0  `check_spec.py`: the frozen specification is intact (otherwise nothing below means anything);
  1  no escape hatch (`assume`, `admit`, `external_body`, ...) in ANY demo, good or bug: a "proof"
     that cheats is not a proof, so the scanner reads the code (comments and strings excluded);
  2  each good demo in src/rust/demos/ verifies with "N verified, 0 errors";
  3  each file in src/rust/demos/bugs/ is REJECTED, with the error message we expect
     (a proof obligation Verus cannot prove), not by a typo or a compile error;
  4  `05_run_tiny.rs`: verified code compiled with `--compile` and executed on the instance `tiny`.
Exit code 0 only if everything behaves as expected.
What this does NOT show: that the spec is the TOP we have in mind (human review), or that the
demos cover every property; each file says what it proves and what it leaves out.
"""

import re
import subprocess
import sys
import time
from pathlib import Path

sys.dont_write_bytecode = True  # importing the judge helpers must not leave __pycache__ in src/
sys.path.insert(0, str(Path(__file__).resolve().parent))
from judge.common import ROOT, RUST_DIR, run, scan  # noqa: E402

OUT = ROOT / "results" / "verus"
DEMOS = RUST_DIR / "demos"
BUILD = ROOT / "ignore" / "verus_build"  # compiled executables (not uploaded)
HATCHES = [r"\bassume", r"\badmit\b", r"\bexternal", r"\baxiom", r"\bexec_allows_no_decreases_clause\b"]
VERIFIED = re.compile(r"verification results:: (\d+) verified, 0 errors")
REJECTED = re.compile(r"verification results:: \d+ verified, [1-9]\d* errors")
# Message each bug must produce (see the comment at the top of each bug file).
EXPECTED = {
    "01_route_length_bug": "postcondition not satisfied",
    "02_feasibility_bug": "invariant not satisfied before loop",
    "03_removal_lemma_bug": "postcondition not satisfied",
    "04_score_bound_bug": "precondition not satisfied",
}
TINY_VERDICTS = ["true ", "true ", "false", "false", "false"]  # the five cases of 05_run_tiny.rs


def rel(path: Path) -> str:
    """Path relative to verifTOP, with forward slashes."""
    return path.relative_to(ROOT).as_posix()


def clean(text: str) -> str:
    """Forward slashes in the paths Verus prints (it mixes `/` and `\\` on Windows)."""
    return text.replace("\\", "/")


def timed(cmd: list[str], cwd: Path = ROOT) -> tuple[int, str, float]:
    """Run a tool command; return (exit code, cleaned output, seconds)."""
    t0 = time.perf_counter()
    code, out = run(cmd, cwd)
    return code, clean(out), time.perf_counter() - t0


def step_spec() -> tuple[bool, str, float]:
    """The frozen specification matches its recorded hash."""
    t0 = time.perf_counter()
    proc = subprocess.run([sys.executable, str(ROOT / "src" / "check_spec.py")], capture_output=True,
                          text=True, encoding="utf-8", errors="replace")
    return proc.returncode == 0, proc.stdout + proc.stderr, time.perf_counter() - t0


def step_hatches() -> tuple[bool, str, float]:
    """No escape hatch in any demo (good or bug), nor in the shared helpers."""
    t0 = time.perf_counter()
    files = sorted(DEMOS.rglob("*.rs"))
    hits = scan(files, [(p, False) for p in HATCHES], lean=False)  # searched in code only
    text = "scanned: " + ", ".join(rel(f) for f in files) + "\n" + "".join(h + "\n" for h in hits)
    return not hits, text + ("no escape hatch\n" if not hits else "ESCAPE HATCH FOUND\n"), time.perf_counter() - t0


def step_good(path: Path) -> tuple[bool, str, float]:
    """A good demo verifies with zero errors."""
    code, out, secs = timed(["verus", rel(path)])
    return code == 0 and VERIFIED.search(out) is not None, out, secs


def step_bug(path: Path) -> tuple[bool, str, float]:
    """A bug is rejected by Verus with the expected proof-obligation message."""
    code, out, secs = timed(["verus", rel(path)])
    want = EXPECTED[path.stem]
    ok = code != 0 and REJECTED.search(out) is not None and f"error: {want}" in out
    note = f"\nrejected as expected: {'yes' if ok else 'NO'} (expected `{want}`)\n"
    return ok, out + note, secs


def step_run_tiny() -> tuple[bool, str, float]:
    """Verify, compile and execute 05_run_tiny.rs; the five verdicts must be true,true,false,false,false."""
    BUILD.mkdir(parents=True, exist_ok=True)
    src = DEMOS / "05_run_tiny.rs"
    code, out, secs = timed(["verus", "../../" + rel(src), "--compile"], BUILD)
    exe = BUILD / ("05_run_tiny.exe" if sys.platform == "win32" else "05_run_tiny")
    ok = code == 0 and VERIFIED.search(out) is not None and exe.exists()
    if ok:
        code2, run_out, secs2 = timed([str(exe)], BUILD)
        lines = [ln for ln in run_out.splitlines() if ln.startswith("is_feasible")]
        got = [ln.split("=")[1].strip()[:5] for ln in lines]
        ok = code2 == 0 and [g.ljust(5) for g in got] == [v.ljust(5) for v in TINY_VERDICTS]
        out += "\n" + run_out + f"\nverdicts as expected: {'yes' if ok else 'NO'}\n"
        secs += secs2
    return ok, out, secs


def main() -> int:
    """Run all steps, save each output and the summary; 0 if everything is as expected."""
    OUT.mkdir(parents=True, exist_ok=True)
    steps = [("00_frozen_spec", step_spec), ("00_no_escape_hatch", step_hatches),
             ("00_trivial", lambda: step_good(RUST_DIR / "trivial.rs"))]
    steps += [(p.stem, lambda p=p: step_good(p)) for p in sorted(DEMOS.glob("0[1-4]_*.rs"))]
    steps += [(p.stem, lambda p=p: step_bug(p)) for p in sorted((DEMOS / "bugs").glob("*.rs"))]
    steps += [("05_run_tiny", step_run_tiny)]
    summary, all_ok = [], True
    for name, fn in steps:
        ok, text, secs = fn()
        (OUT / f"{name}.txt").write_text(text, encoding="utf-8")
        counted = VERIFIED.search(text) or re.search(r"verification results:: (\d+) verified", text)
        extra = f", {counted.group(1)} verified" if counted else ""
        summary.append(f"{'ok  ' if ok else 'FAIL'} {name} ({secs:.1f} s{extra})")
        print(summary[-1], flush=True)
        all_ok &= ok
    missing = set(EXPECTED) - {p.stem for p in (DEMOS / "bugs").glob("*.rs")}
    if missing:
        summary.append(f"FAIL missing bug files: {sorted(missing)}")
        all_ok = False
    summary.append("ALL CHECKS AS EXPECTED" if all_ok else "SOME CHECK FAILED")
    (OUT / "summary.txt").write_text("\n".join(summary) + "\n", encoding="utf-8")
    print(summary[-1])
    return 0 if all_ok else 1


if __name__ == "__main__":
    sys.exit(main())
