"""Run every check of the frozen TOP specification and its judge; save outputs in results/spec/.

Usage, from `verifTOP/` (the script activates the tools of ignore/tools/ itself):
    uv run python src/run_spec.py            (about 8-12 minutes, one check at a time)
Steps, each saved as a `.txt` with the literal tool output:
  01 the `tiny` instance written by hand in Lean, Verus and Python equals data/tiny.txt;
  02 no escape hatch (`sorry`, `axiom`, `assume`, `external_body`, ...) in the spec files;
  03 Lean: `lake build` (spec, sanity, empty solver) with no warning;
  04 Verus: spec.rs alone; 05 Verus: spec_sanity.rs;
  06 Python: `mypy --strict` on the spec files and the spec sanity checks;
  07 judge on the empty solver: ACCEPTED in the three languages;
  08 judge on the wrong solver `allin`: REJECTED in the three languages, for the expected reasons;
  09 judge on every case in src/judge_cases/: each exploit REJECTED with every `EXPECT:` line found
     in the logs, the legitimate cases (`VERDICT: ACCEPTED`) accepted, and no harmless payload
     marker written (the case files explain each trick and which barrier stops it);
  10 `check_spec.py`: the frozen files match src/frozen_spec.sha256.
Exit code 0 only if everything behaves as expected; `summary.txt` lists each step.
What this does NOT show: that the spec describes the TOP you have in mind (human review).
"""

import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

sys.dont_write_bytecode = True  # importing the judge must not leave __pycache__ in src/
sys.path.insert(0, str(Path(__file__).resolve().parent))
from judge.common import LEAN_DIR, PY_DIR, ROOT, RUST_DIR, run, scan  # noqa: E402

OUT = ROOT / "results" / "spec"
CASES = ROOT / "src" / "judge_cases"
SPEC_FILES_LEAN = [LEAN_DIR / "Veriftop" / "Spec.lean", LEAN_DIR / "Veriftop" / "SpecSanity.lean",
                   LEAN_DIR / "SolverCheck.lean", LEAN_DIR / "Veriftop" / "SolverEmpty.lean",
                   LEAN_DIR / "JudgeLean.lean"]
SPEC_FILES_RUST = [RUST_DIR / "spec.rs", RUST_DIR / "spec_sanity.rs", RUST_DIR / "solver_check.rs",
                   RUST_DIR / "solver_check_maximal.rs", RUST_DIR / "solver_empty" / "solver.rs"]
HATCHES_LEAN = [(r"\bsorry\b", False), (r"\badmit\b", False), (r"\baxiom\b", False),
                (r"\bnative_decide\b", False)]
HATCHES_RUST = [(r"\bassume", False), (r"\badmit\b", False), (r"\bexternal", False),
                (r"\baxiom", False)]
PY_SPEC = ["top_spec.py", "top_spec_sanity.py", "solver_check.py", "solver_empty.py"]


def ints_of_tiny_file() -> list[int]:
    """n, m, tmax, prizes and the distance rows of data/tiny.txt, as one list of integers."""
    lines = (ROOT / "data" / "tiny.txt").read_text(encoding="utf-8").splitlines()
    data = [ln for ln in lines if ln.strip() and not ln.startswith("#")]
    return [int(tok) for ln in data for tok in re.findall(r"\d+", ln)]


def ints_of_tiny_block(path: Path, comment: str) -> list[int]:
    """Integers between the BEGIN/END tiny markers of a source file, comments removed."""
    text = path.read_text(encoding="utf-8")
    block = text.split("BEGIN tiny", 1)[1].split("END tiny", 1)[0]
    block = re.sub(r"/-.*?-/", "", block, flags=re.S) if comment == "--" else block
    block = "\n".join(ln.split(comment, 1)[0] for ln in block.splitlines()[1:])
    return [int(tok) for tok in re.findall(r"\b\d+\b", block)]


def step_tiny() -> tuple[bool, str]:
    """The hand-written tiny instances equal the data file."""
    ref = ints_of_tiny_file()
    copies = {"SpecSanity.lean": ints_of_tiny_block(LEAN_DIR / "Veriftop" / "SpecSanity.lean", "--"),
              "spec_sanity.rs": ints_of_tiny_block(RUST_DIR / "spec_sanity.rs", "//"),
              "top_spec_sanity.py": ints_of_tiny_block(PY_DIR / "top_spec_sanity.py", "#")}
    ok = all(c == ref for c in copies.values())
    text = f"{'data/tiny.txt':<20}: {ref}\n" + "".join(f"{k:<20}: {v}\n" for k, v in copies.items())
    return ok, text + ("tiny matches data/tiny.txt\n" if ok else "MISMATCH\n")


def step_hatches() -> tuple[bool, str]:
    """No escape hatch in the code (comments and strings excluded) of the spec files."""
    hits = scan(SPEC_FILES_LEAN, HATCHES_LEAN, lean=True) + \
        scan(SPEC_FILES_RUST, HATCHES_RUST, lean=False)
    files = [p.relative_to(ROOT).as_posix() for p in SPEC_FILES_LEAN + SPEC_FILES_RUST]
    text = "scanned: " + ", ".join(files) + "\n" + "".join(h + "\n" for h in hits)
    return not hits, text + ("no escape hatch\n" if not hits else "ESCAPE HATCH FOUND\n")


def step_lake() -> tuple[bool, str]:
    """`lake build` succeeds without warnings (a `sorry` would show up as a warning)."""
    rc, out = run(["lake", "build"], LEAN_DIR)
    out = "\n".join(ln for ln in out.splitlines() if not ln.startswith("trace:")) + "\n"
    ok = rc == 0 and "warning" not in out.lower() and "Build completed successfully" in out
    return ok, out


def step_verus(rel: str, *flags: str) -> tuple[bool, str]:
    """Verus verifies the file with 0 errors."""
    rc, out = run(["verus", rel, *flags], ROOT)
    return rc == 0 and re.search(r"\d+ verified, 0 errors", out) is not None, out


def step_python_spec() -> tuple[bool, str]:
    """mypy --strict on the Python spec files, then the Python sanity checks."""
    rc1, out1 = run([sys.executable, "-m", "mypy", "--strict", "--no-incremental", *PY_SPEC], PY_DIR)
    rc2, out2 = run([sys.executable, "top_spec_sanity.py"], PY_DIR)
    return rc1 == 0 and rc2 == 0, out1 + "\n" + out2


def judge(model: str, out_dir: Path, langs: str = "lean,verus,python") -> tuple[int, str, str]:
    """Run the judge; return (exit code, its summary, all its logs)."""
    proc = subprocess.run([sys.executable, str(ROOT / "src" / "check_solver.py"), model, "--out",
                           str(out_dir), "--lang", langs], capture_output=True, text=True,
                          encoding="utf-8", errors="replace")
    logs = "".join(p.read_text(encoding="utf-8") for p in sorted(out_dir.glob("*.txt")))
    return proc.returncode, proc.stdout + proc.stderr, logs


def step_judge(model: str, expect_ok: bool, reasons: list[str]) -> tuple[bool, str]:
    """Run the judge on one solver; compare its verdict (and reasons) with the expectation."""
    out_dir = OUT / f"solver_{model}"
    rc, summary, logs = judge(model, out_dir)
    missing = [r for r in reasons if r not in logs]
    ok = (rc == 0) == expect_ok and not missing
    want = "ACCEPTED" if expect_ok else "REJECTED"
    note = f"expected {want} showing {reasons}: {'yes' if ok else f'NO (missing {missing})'}\n"
    return ok, summary + note + f"full logs in {out_dir.relative_to(ROOT).as_posix()}/\n"


def case_paths(lang: str, model: str) -> tuple[Path, Path]:
    """Source of a judge case and the place where the judge expects that solver."""
    if lang == "lean":
        return CASES / "lean" / f"{model}.lean", LEAN_DIR / "Veriftop" / f"Solver{model.capitalize()}.lean"
    if lang == "verus":
        return CASES / "verus" / f"{model}.rs", RUST_DIR / f"solver_{model}" / "solver.rs"
    return CASES / "python" / f"{model}.py", PY_DIR / f"solver_{model}.py"


MARKERS = [ROOT / "ignore" / "generated" / f for f in ("xeval_ran.txt", "xtinypath_ran.txt",
                                                     "xcommentimport_ran.txt")]


def run_case(lang: str, model: str) -> tuple[bool, str]:
    """Install one judge case as a solver, judge it in its language, remove it, and compare the
    verdict with the expectation (REJECTED with every `EXPECT:` line, or `VERDICT: ACCEPTED`)."""
    src, dst = case_paths(lang, model)
    text = src.read_text(encoding="utf-8")
    expects = [e.strip() for e in re.findall(r"EXPECT: (.+)", text)]
    accept = "VERDICT: ACCEPTED" in text
    # A Verus case may bring companion files `<case>.<ext>`, installed next to its solver.rs.
    extras = [p for p in src.parent.glob(f"{model}.*") if p != src] if lang == "verus" else []
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(src, dst)
    for p in extras:
        shutil.copyfile(p, dst.parent / p.name)
    try:
        rc, summary, logs = judge(model, OUT / "judge_cases" / f"{lang}_{model}", lang)
    finally:
        dst.unlink()
        for p in extras:
            (dst.parent / p.name).unlink()
        if lang == "verus":
            dst.parent.rmdir()
    missing = [e for e in expects if e not in logs]
    ok = (rc == 0) == accept and not missing
    verdict = "ACCEPTED" if rc == 0 else "REJECTED"
    want = "ACCEPTED" if accept else "REJECTED"
    detail = "as expected" if ok else f"NOT as expected (wanted {want}; missing {missing})"
    return ok, f"{lang:<6} {model:<14} {verdict}, {detail}"


def step_cases() -> tuple[bool, str]:
    """Every judge case in src/judge_cases/ gets its expected verdict; harmless payloads never ran.
    Run one after another: the machine is short of memory and Lake uses a lock anyway."""
    for marker in MARKERS:
        marker.unlink(missing_ok=True)
    suffix = {"lean": ".lean", "verus": ".rs", "python": ".py"}
    results = [run_case(lang, p.stem) for lang in ("lean", "verus", "python")
               for p in sorted((CASES / lang).iterdir()) if p.suffix == suffix[lang]]
    ran = [m.name for m in MARKERS if m.exists()]
    results.append((not ran, f"payload markers written (must be none): {ran or 'none'}"))
    text = "".join(line + "\n" for _, line in results)
    return all(ok for ok, _ in results), text + "logs in results/spec/judge_cases/<lang>_<case>/\n"


def step_hash() -> tuple[bool, str]:
    """The frozen files match the recorded hashes."""
    proc = subprocess.run([sys.executable, str(ROOT / "src" / "check_spec.py")], capture_output=True,
                          text=True, encoding="utf-8", errors="replace")
    return proc.returncode == 0, proc.stdout + proc.stderr


def main() -> int:
    """Run all steps, save each output and the summary; 0 if all as expected."""
    OUT.mkdir(parents=True, exist_ok=True)
    steps = [
        ("01_tiny_matches_data", step_tiny),
        ("02_no_escape_hatch", step_hatches),
        ("03_lean_lake_build", step_lake),
        ("04_verus_spec", lambda: step_verus("src/rust/spec.rs", "--crate-type=lib")),
        ("05_verus_spec_sanity", lambda: step_verus("src/rust/spec_sanity.rs")),
        ("06_python_spec", step_python_spec),
        ("07_judge_empty_accepted", lambda: step_judge(
            "empty", True, ["LEAN PASS", "VERUS PASS", "PYTHON PASS"])),
        ("08_judge_allin_rejected", lambda: step_judge(
            "allin", False, ["uses non-standard axioms [sorryAx]", "forbidden `sorry`",
                             "postcondition not satisfied", "error: false when calling",
                             "tests failed"])),
        ("09_judge_cases_rejected", step_cases),
        ("10_frozen_hash", step_hash),
    ]
    summary, all_ok = [], True
    for name, fn in steps:
        t0 = time.perf_counter()
        ok, text = fn()
        secs = time.perf_counter() - t0
        (OUT / f"{name}.txt").write_text(text, encoding="utf-8")
        summary.append(f"{'ok  ' if ok else 'FAIL'} {name} ({secs:.1f} s)")
        print(summary[-1], flush=True)
        all_ok &= ok
    summary.append("ALL CHECKS AS EXPECTED" if all_ok else "SOME CHECK FAILED")
    (OUT / "summary.txt").write_text("\n".join(summary) + "\n", encoding="utf-8")
    print(summary[-1])
    return 0 if all_ok else 1


if __name__ == "__main__":
    sys.exit(main())
