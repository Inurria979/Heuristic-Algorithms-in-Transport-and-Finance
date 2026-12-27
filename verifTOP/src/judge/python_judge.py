"""Python part of the frozen judge. IMPORTANT: in Python nothing is PROVED, only TESTED, and the
verdict assumes a NON-MALICIOUS solver: Python has no sandbox, and code that runs can always find
a way to notice it is being judged and behave differently.

Structure (the judge process itself never imports the solver):
  1. scanner on the syntax tree: only `from X import names` from `top_spec` (spec names, not
     `TINY_PATH`/`load_instance`) and a few pure standard modules, never a module object; no
     `exec`/`eval`/`compile`/`getattr`/`setattr`/`globals()`/`TYPE_CHECKING`/`Any`/`cast`, no
     attribute that starts with `_`, no frame or code attributes, no attribute assignment, no
     rebinding of a spec name; no `# type: ignore`, `# mypy:` or CrossHair comments; the contract
     of `solve` is EXACTLY the frozen two lines and ends the docstring. If something that could
     escape is found, the solver is NOT run at all;
  2. `mypy --strict` with a configuration written by the judge (no config file on disk is read);
  3. `crosshair check` of the solver and of a private copy of the frozen harness, fixed limits;
  4. tests: the judge builds the instances (tiny family, two Chao instances in integers, two large
     random ones, Hypothesis with n <= 12) and sends them to a CHILD process (`py_runner.py`, private
     copy) that imports the solver and only returns answers; every answer is checked here with the
     spec copy loaded from memory before any solver code ran.
Optional: maximality is reported as "held on X of Y tested instances".
"""

import ast
import importlib
import io
import json
import math
import queue
import random
import re
import subprocess
import sys
import threading
import tokenize
import types
from pathlib import Path

from judge.common import PY_DIR, ROOT, materialize, private_dir, run, sanitize, tool_env

ALLOWED_IMPORTS = {"top_spec", "typing", "dataclasses", "itertools", "functools", "math",
                   "heapq", "bisect", "collections", "__future__"}
BANNED_NAMES = {"exec", "eval", "compile", "globals", "locals", "vars", "getattr", "setattr",
                "delattr", "open", "breakpoint", "input", "Any", "cast", "memoryview",
                "TYPE_CHECKING", "TINY_PATH", "load_instance", "__import__", "no_type_check",
                "no_type_check_decorator", "overload"}
FRAME_ATTRS = {"gi_frame", "gi_code", "cr_frame", "cr_code", "ag_frame", "ag_code", "f_back",
               "f_locals", "f_globals", "f_builtins", "f_code", "tb_frame", "tb_next", "co_code"}
BANNED_COMMENTS = [r"type:\s*ignore", r"\bmypy\s*:", r"crosshair"]
CONTRACT = ["pre: well_formed(inst)", "post: feasible(inst, __return__)"]
CROSSHAIR_LIMITS = ["--per_condition_timeout", "30", "--per_path_timeout", "3"]
SOLVE_TIMEOUT = 60  # seconds per instance in the child process


def load_spec(frozen: dict) -> types.ModuleType:
    """The judge's own copy of top_spec, executed from the bytes read and checked at the start."""
    module = types.ModuleType("_judge_top_spec")
    module.__file__ = str(PY_DIR / "top_spec.py")  # TINY_PATH is computed from it
    sys.modules[module.__name__] = module  # dataclasses looks the module up
    exec(compile(frozen["src/python/top_spec.py"], "top_spec.py", "exec"), module.__dict__)
    return module


def spec_names(frozen: dict) -> set[str]:
    """Names DEFINED by top_spec (not those it imports), minus its file access."""
    tree = ast.parse(frozen["src/python/top_spec.py"])
    names = set()
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.ClassDef)):
            names.add(node.name)
        elif isinstance(node, (ast.Assign, ast.AnnAssign)):
            targets = node.targets if isinstance(node, ast.Assign) else [node.target]
            names |= {t.id for t in targets if isinstance(t, ast.Name)}
    return names - {"TINY_PATH", "load_instance"}


def import_problems(node: ast.AST, allowed_spec: set[str]) -> list[str]:
    """Only `from <allowed> import <names>`, and never a module object."""
    if isinstance(node, ast.Import):
        return [f"`import {a.name}` not allowed (use `from ... import name`)" for a in node.names]
    assert isinstance(node, ast.ImportFrom)
    mod = node.module or ""
    if node.level or mod.split(".")[0] not in ALLOWED_IMPORTS or "." in mod:
        return [f"import from {mod or '.'} not allowed"]
    out = []
    for a in node.names:
        if a.name == "*":
            out.append(f"`from {mod} import *` not allowed")
        elif mod == "top_spec":
            if a.name not in allowed_spec or a.name.startswith("_"):
                out.append(f"`{a.name}` is not a spec name that solvers may import")
        elif a.name in BANNED_NAMES or a.name.startswith("_"):  # `Any as A` must not slip through
            out.append(f"import of forbidden name `{a.name}`")
        elif a.asname and (a.asname in BANNED_NAMES or a.asname.startswith("_")):
            out.append(f"import under forbidden name `{a.asname}`")
        elif mod != "__future__" and isinstance(getattr(importlib.import_module(mod), a.name, None),
                                                types.ModuleType):
            out.append(f"`{a.name}` from {mod} is a module")
    return out


def tree_problems(path: Path, tree: ast.Module, frozen: dict) -> tuple[list[str], list[str]]:
    """(escape problems, other problems) found in the syntax tree. Escape = do not run it."""
    where = path.relative_to(ROOT).as_posix()
    allowed_spec = spec_names(frozen)
    escape, other = [], []
    for node in ast.walk(tree):
        line = f"{where}:{getattr(node, 'lineno', 0)}: "
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            escape += [line + p for p in import_problems(node, allowed_spec)]
        elif isinstance(node, ast.Name):
            if node.id in BANNED_NAMES or node.id.startswith("__"):
                escape.append(line + f"forbidden name `{node.id}`")
        elif isinstance(node, ast.Attribute):
            if node.attr.startswith("_") or node.attr in FRAME_ATTRS:
                escape.append(line + f"forbidden attribute `{node.attr}`")
            if not isinstance(node.ctx, ast.Load):
                escape.append(line + f"assignment to attribute `{node.attr}`")
        elif isinstance(node, ast.alias) and node.asname in allowed_spec and node.asname != node.name:
            other.append(line + f"import as `{node.asname}` shadows the spec")
        elif isinstance(node, (ast.MatchAs, ast.MatchStar)) and node.name in allowed_spec:
            other.append(line + f"`case {node.name}` rebinds a spec name")  # round 4
        elif isinstance(node, (ast.Global, ast.Nonlocal)):  # `global feasible` inside a function
            other += [line + f"`global {n}` rebinds a spec name" for n in node.names
                      if n in allowed_spec]
    for stmt in tree.body:  # module-level names are what the contract `feasible(...)` refers to
        line = f"{where}:{stmt.lineno}: "
        if isinstance(stmt, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            if stmt.name in allowed_spec:
                other.append(line + f"redefines spec name `{stmt.name}`")
            continue
        for sub in ast.walk(stmt):
            if isinstance(sub, ast.Name) and not isinstance(sub.ctx, ast.Load) and sub.id in allowed_spec:
                other.append(line + f"rebinds spec name `{sub.id}`")
    return escape, other


def comment_problems(path: Path, text: str) -> list[str]:
    """Comments that switch off mypy or CrossHair."""
    out = []
    for tok in tokenize.generate_tokens(io.StringIO(text).readline):
        if tok.type == tokenize.COMMENT:
            for pat in BANNED_COMMENTS:
                if re.search(pat, tok.string, flags=re.I):
                    out.append(f"{path.relative_to(ROOT).as_posix()}:{tok.start[0]}: "
                               f"forbidden comment `{tok.string.strip()}`")
    return out


def contract_problems(tree: ast.Module) -> list[str]:
    """`solve` exists at top level and its docstring ENDS with exactly the frozen contract (no
    extra `pre:` that would make CrossHair check nothing, no continuation line `  or True`). Only
    one `def solve`: in round 4 an `@overload` stub carried the contract and the real one did not."""
    solves = [node for node in tree.body
              if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name == "solve"]
    if len(solves) > 1:
        return ["exactly one top-level `def solve` is allowed"]
    for node in solves:
        if isinstance(node, ast.FunctionDef):
            lines = [ln.strip() for ln in (ast.get_docstring(node) or "").splitlines() if ln.strip()]
            contract = [ln for ln in lines if re.match(r"(pre|post|raises|inv)\s*:", ln)]
            if contract == CONTRACT and lines[-2:] == CONTRACT:
                return []
            return [f"solve contract must be exactly {CONTRACT} at the end of its docstring"]
    return ["no top-level `def solve`"]


class Child:
    """The child process that imports the solver; asked one instance at a time."""

    def __init__(self, runner: Path, model: str) -> None:
        """Start it from the judge's private copy of py_runner.py."""
        self.proc = subprocess.Popen([sys.executable, "-B", str(runner), str(PY_DIR), model],
                                     stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                     stderr=subprocess.PIPE, text=True, encoding="utf-8",
                                     cwd=runner.parent, env=tool_env())
        self.lines: queue.Queue = queue.Queue()
        threading.Thread(target=self._read, daemon=True).start()

    def _read(self) -> None:
        """Forward the child's answer lines to the queue."""
        for line in self.proc.stdout:
            self.lines.put(line)
        self.lines.put(None)

    def ask(self, inst) -> tuple[tuple | None, str]:
        """(solution, error) for one instance; error if the child crashed, lied or timed out."""
        try:
            self.proc.stdin.write(json.dumps([inst.n, inst.m, inst.tmax, list(inst.prizes),
                                              [list(r) for r in inst.dist]]) + "\n")
            self.proc.stdin.flush()
            line = self.lines.get(timeout=SOLVE_TIMEOUT)
        except (OSError, queue.Empty) as exc:
            return None, f"child failed or timed out: {type(exc).__name__}"
        if line is None:
            return None, "child process ended"
        reply = json.loads(line)
        if "sol" not in reply:
            return None, reply.get("error", "bad reply")
        return tuple(tuple(int(v) for v in r) for r in reply["sol"]), ""

    def close(self) -> str:
        """Stop the child; return what it printed on stderr."""
        self.proc.stdin.close()
        try:
            self.proc.wait(timeout=30)
        except subprocess.TimeoutExpired:
            self.proc.kill()
        return self.proc.stderr.read()


def chao(top, name: str):
    """A Chao instance with integer distances: round(10 * Euclidean), tmax scaled the same way."""
    lines = (ROOT / "data" / name).read_text(encoding="utf-8").splitlines()
    n, m, tmax = int(lines[0].split(";")[1]), int(lines[1].split(";")[1]), float(lines[2].split(";")[1])
    pts = [tuple(float(x) for x in ln.split(";")) for ln in lines[3:3 + n]]
    dist = tuple(tuple(round(10 * math.dist(p[:2], q[:2])) for q in pts) for p in pts)
    return top.Instance(n, m, round(10 * tmax), tuple(int(p[2]) for p in pts), dist)


def fixed_instances(top) -> list:
    """tiny with every m in 0..3 and tmax in 0..30, two Chao instances and two large random ones."""
    tiny = top.load_instance(ROOT / "data" / "tiny.txt")
    out = [top.Instance(tiny.n, m, t, tiny.prizes, tiny.dist) for m in range(4) for t in range(31)]
    out += [chao(top, "p1.2.d.txt"), chao(top, "p1.3.e.txt")]
    rng = random.Random(2026)
    for n in (60, 100):
        out.append(top.Instance(n, 3, 150, tuple(rng.randint(0, 20) for _ in range(n)),
                                tuple(tuple(rng.randint(0, 30) for _ in range(n)) for _ in range(n))))
    return out


def run_tests(top, child: Child) -> tuple[int, int, int, list[str], str, str]:
    """(total, feasible, maximal, failures, score on tiny, hypothesis message)."""
    from hypothesis import HealthCheck, given, settings, strategies as st
    tiny = top.load_instance(ROOT / "data" / "tiny.txt")
    stats = {"total": 0, "feas": 0, "maxi": 0, "score": "-"}
    failures: list[str] = []

    def check(inst) -> bool:
        """Ask the child, check the answer with the judge's spec copy, record the result."""
        sol, err = child.ask(inst)
        stats["total"] += 1
        if sol is None:
            failures.append(f"error on n={inst.n} m={inst.m} tmax={inst.tmax}: {err}")
            return False
        sol = tuple(tuple(top.Node(v) for v in r) for r in sol)
        ok = bool(top.feasible(inst, sol))
        if inst == tiny:
            stats["score"] = f"{top.score(inst, sol)}" + ("" if ok else " (infeasible answer)")
        if ok:
            stats["feas"] += 1
            stats["maxi"] += bool(top.maximal(inst, sol))
        else:
            failures.append(f"infeasible {list(map(list, sol))} on n={inst.n} m={inst.m} tmax={inst.tmax}")
        return ok

    for inst in fixed_instances(top):
        check(inst)

    @st.composite
    def instances(draw):  # type: ignore[no-untyped-def]
        """Well-formed random instance: shape only, any non-negative numbers."""
        n = draw(st.integers(2, 12))
        row = st.lists(st.integers(0, 30), min_size=n, max_size=n).map(tuple)
        return top.Instance(n, draw(st.integers(0, 4)), draw(st.integers(0, 60)),
                            tuple(draw(st.lists(st.integers(0, 20), min_size=n, max_size=n))),
                            tuple(draw(row) for _ in range(n)))

    @settings(max_examples=300, derandomize=True, deadline=None, database=None,
              suppress_health_check=list(HealthCheck))
    @given(instances())
    def random_instances(inst):  # type: ignore[no-untyped-def]
        assert check(inst), f"infeasible answer on {inst}"

    message = "no counterexample in 300 examples"
    try:
        random_instances()
    except Exception as exc:  # Hypothesis re-raises the shrunk counterexample
        message = f"{type(exc).__name__}: {str(exc)[:1500]}"
    return stats["total"], stats["feas"], stats["maxi"], failures, stats["score"], message


def judge_python(model: str, frozen: dict) -> dict:
    """Run the Python barriers; return verdict, optional maximality (tested), score and log."""
    path = PY_DIR / f"solver_{model}.py"
    if not path.exists():
        return {"ok": False, "maximal": "no solver", "score": "-", "problems": ["missing"],
                "log": f"MISSING src/python/solver_{model}.py\n"}
    top = load_spec(frozen)  # before any solver code runs anywhere
    text = path.read_text(encoding="utf-8")
    tree = ast.parse(text)
    escape, other = tree_problems(path, tree, frozen)
    problems = escape + other + comment_problems(path, text) + contract_problems(tree)
    log = ["NOTE: Python verdicts are TEST results for a non-malicious solver, not proofs.", *problems]
    private = private_dir(f"python_{model}")
    template = frozen["src/python/solver_check.py"].decode("utf-8")
    assert template.count("import solver_empty as solver") == 1
    harness = materialize(frozen, "src/python/solver_check.py", private,
                          template.replace("import solver_empty as solver",
                                           f"import solver_{model} as solver"))
    config = private / "mypy.ini"
    config.write_text("[mypy]\nstrict = True\n", encoding="utf-8")
    env = {"PYTHONPATH": str(PY_DIR), "MYPYPATH": str(PY_DIR)}
    rc, out = run([sys.executable, "-m", "mypy", "--config-file", str(config), "--strict",
                   "--no-incremental", str(path), str(harness)], private, env)
    log.append(out)
    if rc != 0:
        problems.append("mypy --strict failed")
    if escape:
        log.append("NOT RUN: the solver uses constructs that could tamper with the judge.")
        problems.append("not run (escape constructs)")
        return {"ok": False, "maximal": "not tested", "score": "-", "problems": problems,
                "log": "\n".join(log) + "\nPYTHON FAIL: " + "; ".join(problems) + "\n"}
    rc, out = run([sys.executable, "-m", "crosshair", "check", *CROSSHAIR_LIMITS, str(path),
                   str(harness)], private, env)
    log.append(out + f"(crosshair exit code {rc}; silence = no counterexample within the limits)")
    if rc != 0 or "error:" in out:
        problems.append("CrossHair found a counterexample or failed")
    elif "Unable to meet precondition" in out:
        log.append("warning: CrossHair could not build inputs (inconclusive, not a failure)")
    child = Child(materialize(frozen, "src/judge/py_runner.py", private), model)
    total, feas, maxi, failures, score, message = run_tests(top, child)
    log.append("child stderr (solver prints):\n" + sanitize(child.close())[-2000:])
    log.append(f"hypothesis: {message}")
    log.append(f"checked in the judge process: {feas}/{total} feasible, {maxi} maximal")
    log += failures[:5]
    if total == 0 or failures:
        problems.append(f"tests failed ({total - feas} of {total} answers infeasible or crashed)")
    verdict = "PASS (tests only, assumes a non-malicious solver)" if not problems else \
        "FAIL: " + "; ".join(problems)
    log.append(f"PYTHON {verdict}")
    maximal = f"held on {maxi}/{total} tested instances (not proved)" if total else "not tested"
    if problems:  # an optional result means nothing when a mandatory barrier failed
        maximal = "not checked (mandatory check failed)"
    return {"ok": not problems, "maximal": maximal, "score": score, "problems": problems,
            "log": "\n".join(log) + "\n"}
