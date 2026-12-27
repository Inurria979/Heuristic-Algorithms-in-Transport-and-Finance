"""Lean part of the frozen judge.

Lesson behind its order: COMPILING a Lean module runs code (`#eval`, macros, `run_cmd`,
`initialize`...), with the judge's permissions. In round 2 a solver used `#eval` during
`lake build` to replace the judge's own checker. So:
  1. scanner, BEFORE compiling. Everything that can run at build time (`#`-commands, macros,
     notations, `run_*`, `initialize`, imports outside `Veriftop.Spec`/`Std`/own modules) is
     searched in the RAW text and in the code with comments blanked; if found, the solver is NOT compiled at all. Words with a semantic
     check behind them (`sorry`, `partial`...) are searched in the code; `unsafe` and
     `implemented_by` also in the RAW text, so no odd literal can hide them (round 4);
  2. `lake build` of the solver modules (a `sorry` warning also rejects); then the frozen files on
     disk are re-checked against the copies read at the start;
  3. SEMANTIC check: a private copy of `JudgeLean.lean`, written from memory, inspects the compiled
     declarations (exact statement, axioms, direct imports, no implemented_by/extern/unsafe/opaque/
     partial), runs the compiled `solve` on `tiny` (score, informative) and the optional
     `solve_maximal`;
  4. `leanchecker` on every solver module (kernel replay);
  5. the readable harness `SolverCheck.lean` (private copy): it can only ADD a rejection.
"""

import re

from judge.common import (LEAN_DIR, ROOT, blank_comments_and_strings, changed_on_disk, materialize,
                          private_dir, run, scan)

ALLOWED_IMPORT = r"(Veriftop\.Spec|Std(\.[\w.]+)?|Init(\.[\w.]+)?)"
BUILD_TIME = [  # (regex, raw): code that could run while compiling, searched in the raw text
    (r"#[A-Za-z]\w*!?", True),
    (r"\b(macro|macro_rules|syntax|notation|infix|infixl|infixr|prefix|postfix|elab|elab_rules|"
     r"declare_syntax_cat|run_cmd|run_meta|run_elab|run_tac|initialize|builtin_initialize)\b", True),
]
BACKED = [  # (regex, raw): also caught by the semantic check
    (r"\bsorry\b", False), (r"\badmit\b", False), (r"\bnative_decide\b", False),
    (r"\bunsafe\w*", True), (r"\bpartial\b", False), (r"\bimplemented_by\b", True),
    (r"\bextern\b", False), (r"\bskipKernelTC\b", False), (r"\bdebug\.", False),
    (r"\baxiom\b", False), (r"\bopaque\b", False), (r"\bIO\b", False),
]


def lean_name(model: str) -> str:
    """Lean module suffix of a model: `hydrogen` -> `SolverHydrogen`."""
    return "Solver" + model.capitalize()


def solver_files(model: str) -> list:
    """The solver's main module and its optional submodules."""
    name = lean_name(model)
    main = LEAN_DIR / "Veriftop" / f"{name}.lean"
    return [main, *sorted((LEAN_DIR / "Veriftop" / name).rglob("*.lean"))] if main.exists() else []


def module_name(path) -> str:
    """`src/lean/Veriftop/SolverX/A.lean` -> `Veriftop.SolverX.A`."""
    return ".".join(path.relative_to(LEAN_DIR).with_suffix("").parts)


def bad_imports(files: list, name: str) -> list[str]:
    """Every `import X` (several per line too) must be allowed. Searched in the RAW text and in the
    code with comments blanked, where `import/- -/Lean` reads `import Lean`."""
    bad = []
    for f in files:
        text = f.read_text(encoding="utf-8")
        code, _ = blank_comments_and_strings(text, lean=True)
        for source in (text, code):
            for mod in re.findall(r"\bimport\s+(?:all\s+)?([^\s]+)", source):
                own = mod == f"Veriftop.{name}" or mod.startswith(f"Veriftop.{name}.")
                msg = f"{f.relative_to(ROOT).as_posix()}: import {mod} not allowed"
                if not own and not re.fullmatch(ALLOWED_IMPORT, mod) and msg not in bad:
                    bad.append(msg)
    return bad


def judge_lean(model: str, frozen: dict) -> dict:
    """Run the Lean barriers; return verdict, optional maximality, informative score and log."""
    name = lean_name(model)
    files = solver_files(model)
    if not files:
        return {"ok": False, "maximal": "no solver", "score": "-", "problems": ["missing"],
                "log": f"MISSING src/lean/Veriftop/{name}.lean\n"}
    early = scan(files, BUILD_TIME, lean=True) + bad_imports(files, name)
    problems = list(dict.fromkeys(early + scan(files, BACKED, lean=True)))  # each message once
    log = [f"solver files: {[f.relative_to(ROOT).as_posix() for f in files]}", *problems]
    if early:
        log.append("NOT COMPILED: compiling this solver could run its code at build time.")
        problems.append("not compiled (build-time code or forbidden import)")
        return {"ok": False, "maximal": "not checked", "score": "-", "problems": problems,
                "log": "\n".join(log) + "\nLEAN FAIL: " + "; ".join(problems) + "\n"}
    mods = [module_name(f) for f in files]
    rc, out = run(["lake", "build", "Veriftop.Spec", "Veriftop.SpecSanity", *mods], LEAN_DIR)
    log.append(out)
    if rc != 0:
        problems.append("lake build failed")
    if "declaration uses `sorry`" in out or "declaration uses 'sorry'" in out:
        problems.append("lake build reports sorry")
    problems += changed_on_disk(frozen)
    private = private_dir(f"lean_{model}")
    judge = materialize(frozen, "src/lean/JudgeLean.lean", private)
    rc, out = run(["lake", "env", "lean", "--run", str(judge), name], LEAN_DIR)
    log.append(out)
    if rc != 0 or "mandatory (SolverCorrect): PROVED" not in out:
        problems.append("semantic check failed")
    maximal = "PROVED" if "optional (SolverMaximal): PROVED" in out else "not proved"
    score = re.search(r"score on tiny \(informative, optimum 20\): (\d+)", out)
    rc, out = run(["lake", "env", "leanchecker", *mods], LEAN_DIR)
    log.append(out + f"(leanchecker exit code {rc})")
    if rc != 0:
        problems.append("leanchecker failed")
    template = frozen["src/lean/SolverCheck.lean"].decode("utf-8")
    head, body = template.split("\nimport ", 1)  # only the code after the header comment changes
    harness = materialize(frozen, "src/lean/SolverCheck.lean", private,
                          head + "\nimport " + body.replace("SolverEmpty", name))
    rc, out = run(["lake", "env", "lean", str(harness)], LEAN_DIR)
    log.append(out)
    axioms = re.search(r"depends on axioms: \[([^\]]*)\]", out)
    extra = {a.strip() for a in axioms.group(1).split(",")} - {"propext", "Classical.choice",
                                                                "Quot.sound"} if axioms else set()
    if rc != 0 or extra:
        problems.append("readable harness rejected")
    if problems:  # an optional result means nothing when a mandatory barrier failed
        maximal = "not checked (mandatory check failed)"
    verdict = "PASS" if not problems else "FAIL: " + "; ".join(problems)
    log.append(f"LEAN {verdict}")
    return {"ok": not problems, "maximal": maximal, "score": score.group(1) if score else "-",
            "problems": problems, "log": "\n".join(log) + "\n"}
