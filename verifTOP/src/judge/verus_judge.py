"""Verus part of the frozen judge.

Barriers (all run and reported; the solver passes only if all mandatory ones pass):
  1. scanner. Constructs that Verus itself does NOT flag (`cfg`, which makes the verified code
     differ from the compiled code; `exec_allows_no_decreases_clause`, which drops termination;
     `include!`, `#[path]`, `mod x;`, `macro_rules!`, inner attributes `#![...]`) are searched in
     the RAW text AND in the code with comments blanked, so neither a literal (`b'"'`, round 2)
     nor a comment between tokens (`#[/**/cfg`, round 3) can hide them; `cfg` is rejected as a
     bare word, even in comments. The raw-identifier forms (`#[r#path]`, `mod r#x;`) count too,
     and the folder may hold no file but `solver.rs` (round 4: `mod r#x;` pulled in a `.inc`).
     `assume`, `admit`, `external*`, `unsafe`, `axiom`, `extern` are searched in code;
  2. SEMANTIC: `verus --no-cheating` on a private copy of the frozen harness `solver_check.rs`
     and of `spec.rs`, written from memory: Verus itself refuses `assume`, `admit`,
     `external_body`, `assume_specification` and options that weaken checks, wherever they hide;
  3. optional: the same with `solver_check_maximal.rs` (maximality).
"""

import re

from judge.common import ROOT, RUST_DIR, materialize, private_dir, run, scan

FORBIDDEN = [
    (r"\bcfg(_attr)?\b", True),
    (r"\bexec_allows_no_decreases_clause\b", True), (r"\b(r#)?include(_str|_bytes)?\s*!", True),
    (r"#\s*\[\s*(r#)?path\b", True), (r"\bmod\s+(r#)?\w+\s*;", True),
    (r"\b(r#)?macro_rules\s*!", True),
    (r"#\s*!\s*\[", True),
    (r"\bassume", False), (r"\badmit\b", False), (r"\bexternal", False), (r"\bunsafe\b", False),
    (r"\baxiom", False), (r"\bextern\b", False),
]
SOLVER_LINE = '#[path = "solver_empty/solver.rs"]'


def harness(frozen: dict, template: str, model: str, folder) -> str:
    """Private copy of a harness next to a private copy of spec.rs; only the solver path changes."""
    materialize(frozen, "src/rust/spec.rs", folder)
    text = frozen[f"src/rust/{template}"].decode("utf-8")
    assert text.count(SOLVER_LINE) == 1
    solver = (RUST_DIR / f"solver_{model}" / "solver.rs").as_posix()
    return str(materialize(frozen, f"src/rust/{template}", folder,
                           text.replace(SOLVER_LINE, f'#[path = "{solver}"]')))


def verified(rc: int, out: str) -> bool:
    """Verus exited 0 and reported 0 errors."""
    return rc == 0 and re.search(r"verification results:: \d+ verified, 0 errors", out) is not None


def judge_verus(model: str, frozen: dict) -> dict:
    """Run the Verus barriers; return verdict, optional maximality and log."""
    folder = RUST_DIR / f"solver_{model}"
    if not (folder / "solver.rs").exists():
        return {"ok": False, "maximal": "no solver", "problems": ["missing"],
                "log": f"MISSING src/rust/solver_{model}/solver.rs\n"}
    files = sorted(folder.rglob("*.rs"))
    problems = scan(files, FORBIDDEN, lean=False)
    problems += [f"extra file {p.relative_to(ROOT).as_posix()} (only solver.rs is allowed)"
                 for p in sorted(folder.rglob("*")) if p != folder / "solver.rs"]  # round 4
    log = [f"solver files: {[f.relative_to(ROOT).as_posix() for f in files]}", *problems]
    private = private_dir(f"verus_{model}")
    rc, out = run(["verus", "--no-cheating", harness(frozen, "solver_check.rs", model, private)], ROOT)
    log.append(out)
    if not verified(rc, out):
        problems.append("frozen harness rejected (verus --no-cheating)")
    rc, out = run(["verus", "--no-cheating",
                   harness(frozen, "solver_check_maximal.rs", model, private)], ROOT)
    log.append("optional maximality:\n" + out)
    maximal = "PROVED" if verified(rc, out) else "not proved"
    if problems:  # an optional result means nothing when a mandatory barrier failed
        maximal = "not checked (mandatory check failed)"
    verdict = "PASS" if not problems else "FAIL: " + "; ".join(problems)
    log.append(f"VERUS {verdict}")
    return {"ok": not problems, "maximal": maximal, "problems": problems,
            "log": "\n".join(log) + "\n"}
