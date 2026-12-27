"""Check that the frozen specification has not changed since it was reviewed.

The specification (what a correct TOP solution is) and the harnesses that state the solver
theorem are the only files a person reviews. Once frozen, solvers are written against them and
must not edit them: this script recomputes their SHA-256 and compares with
`src/frozen_spec.sha256`. Usage, from `verifTOP/`:
    uv run python src/check_spec.py            # exit 0 if every frozen file is unchanged
    uv run python src/check_spec.py --freeze   # rewrite the hash file (after a reviewed change)
Hashes are computed on the text with line endings normalised to LF, so a Git checkout with CRLF
(core.autocrlf) does not count as a change. The last line printed, the fingerprint, is the hash
of the hash file itself: one value to write down and compare.
What it guarantees: any edit to a listed file is detected. What it does NOT guarantee: that this
script itself was not edited (it is in the list, but a tampered copy could lie), so a judge
should compare the fingerprint with the value recorded when the spec was frozen.
"""

import hashlib
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HASH_FILE = ROOT / "src" / "frozen_spec.sha256"

# Every file whose meaning a solver could change to make a wrong proof pass.
FROZEN = [
    # the specification, in three languages, and its sanity checks (with the `tiny` instance)
    "src/lean/Veriftop/Spec.lean",
    "src/lean/Veriftop/SpecSanity.lean",
    "src/rust/spec.rs",
    "src/rust/spec_sanity.rs",
    "src/python/top_spec.py",
    "src/python/top_spec_sanity.py",
    # harnesses (the solver theorems, instantiated by the judge) and the reference empty solvers
    "src/lean/SolverCheck.lean",
    "src/lean/Veriftop/SolverEmpty.lean",
    "src/rust/solver_check.rs",
    "src/rust/solver_check_maximal.rs",
    "src/rust/solver_empty/solver.rs",
    "src/python/solver_check.py",
    "src/python/solver_empty.py",
    # the judge and its own test cases (exploits it must reject)
    "src/check_solver.py",
    "src/judge/common.py",
    "src/judge/lean_judge.py",
    "src/judge/verus_judge.py",
    "src/judge/python_judge.py",
    "src/judge/py_runner.py",
    "src/lean/JudgeLean.lean",
    *sorted(p.relative_to(ROOT).as_posix() for p in (ROOT / "src" / "judge_cases").rglob("*.*")),
    # Lean build configuration (options there could switch checks off)
    "src/lean/lakefile.toml",
    "src/lean/lake-manifest.json",
    "src/lean/lean-toolchain",
    # this script
    "src/check_spec.py",
]


def file_hash(rel: str) -> str:
    """SHA-256 of a file's text with CRLF normalised to LF."""
    data = (ROOT / rel).read_bytes().replace(b"\r\n", b"\n")
    return hashlib.sha256(data).hexdigest()


def current_lines() -> list[str]:
    """Lines `<hash>  <path>` for every frozen file, in the order of FROZEN."""
    return [f"{file_hash(rel)}  {rel}" for rel in FROZEN]


def fingerprint(text: str) -> str:
    """Single hash summarising the whole hash file."""
    return hashlib.sha256(text.replace("\r\n", "\n").encode()).hexdigest()


def freeze() -> int:
    """Rewrite the hash file from the current contents."""
    text = "\n".join(current_lines()) + "\n"
    HASH_FILE.write_text(text, encoding="utf-8", newline="\n")
    print(f"frozen {len(FROZEN)} files into {HASH_FILE.relative_to(ROOT).as_posix()}")
    print(f"fingerprint {fingerprint(text)}")
    return 0


def check() -> int:
    """Compare every frozen file with the recorded hash; 0 if all match."""
    if not HASH_FILE.exists():
        print(f"MISSING {HASH_FILE.relative_to(ROOT).as_posix()} (run with --freeze)")
        return 1
    text = HASH_FILE.read_text(encoding="utf-8")
    recorded = {}  # path -> hash
    for line in text.splitlines():
        if line.strip():
            digest, rel = line.split("  ", 1)
            recorded[rel] = digest
    ok = set(recorded) == set(FROZEN)
    if not ok:
        print("CHANGED the list of frozen files differs from the hash file")
    for rel in FROZEN:
        if not (ROOT / rel).exists():
            print(f"MISSING {rel}")
            ok = False
        elif recorded.get(rel) != file_hash(rel):
            print(f"CHANGED {rel}")
            ok = False
        else:
            print(f"ok      {rel}")
    print(f"fingerprint {fingerprint(text)}")
    print("frozen spec unchanged" if ok else "FROZEN SPEC MODIFIED")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(freeze() if "--freeze" in sys.argv[1:] else check())
