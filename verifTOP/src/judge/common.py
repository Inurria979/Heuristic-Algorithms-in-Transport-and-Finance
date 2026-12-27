"""Shared pieces of the frozen judge: paths, tools, frozen files kept in memory, source scanner.

Threat model (see src/check_solver.py): honest mistakes and CHEAP tricks of an AI writing a
solver, not a determined attacker with arbitrary code execution (that needs a sandbox).
Two structural defences live here:
  * `load_frozen` reads every frozen file ONCE, before any solver code can run, and checks it
    against src/frozen_spec.sha256; the judge then runs private copies written from memory into
    a fresh directory (`private_dir`), and `changed_on_disk` re-checks the disk at the end;
  * the scanner is only the FIRST barrier. Words with no semantic check behind them are searched
    in the RAW text (comments included), so no literal or comment trick can hide them; the others
    are searched in the code with comments and literals blanked, so explanations may mention them.
This file is frozen (hashed) like the spec.
"""

import hashlib
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
TOOLS = ROOT / "ignore" / "tools"
LEAN_DIR = ROOT / "src" / "lean"
RUST_DIR = ROOT / "src" / "rust"
PY_DIR = ROOT / "src" / "python"
GEN_DIR = ROOT / "ignore" / "generated"
HASH_FILE = ROOT / "src" / "frozen_spec.sha256"
RUST_TOOLCHAIN = "1.100.1-x86_64-pc-windows-msvc"  # keep in sync with src/install_tools.ps1


def _digest(data: bytes) -> str:
    """SHA-256 of a text with CRLF normalised to LF (same rule as check_spec.py)."""
    return hashlib.sha256(data.replace(b"\r\n", b"\n")).hexdigest()


def load_frozen() -> tuple[dict[str, bytes], list[str]]:
    """Read every frozen file once (LF endings) and compare with the hash file; (contents, problems)."""
    contents, problems = {}, []
    if not HASH_FILE.exists():
        return contents, ["missing src/frozen_spec.sha256"]
    for line in HASH_FILE.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        digest, rel = line.split("  ", 1)
        path = ROOT / rel
        data = path.read_bytes().replace(b"\r\n", b"\n") if path.exists() else b""
        contents[rel] = data
        if _digest(data) != digest:
            problems.append(f"frozen file changed or missing: {rel}")
    contents["src/frozen_spec.sha256"] = HASH_FILE.read_bytes().replace(b"\r\n", b"\n")
    return contents, problems


def changed_on_disk(frozen: dict[str, bytes]) -> list[str]:
    """Frozen files whose disk content no longer matches the copy read at the start."""
    out = []
    for rel, data in frozen.items():
        path = ROOT / rel
        if not path.exists() or path.read_bytes().replace(b"\r\n", b"\n") != data:
            out.append(f"frozen file changed during the judgement: {rel}")
    return out


def private_dir(name: str) -> Path:
    """A fresh directory for the judge's private copies (emptied if it exists)."""
    folder = GEN_DIR / name
    shutil.rmtree(folder, ignore_errors=True)
    folder.mkdir(parents=True)
    return folder


def materialize(frozen: dict[str, bytes], rel: str, folder: Path, text: str | None = None) -> Path:
    """Write the in-memory copy of a frozen file (or a text derived from it) into `folder`."""
    out = folder / Path(rel).name
    out.write_bytes(text.encode("utf-8") if text is not None else frozen[rel])
    return out


def tool_env() -> dict[str, str]:
    """Environment with the isolated toolchains of ignore/tools first in PATH (like src/env.sh)."""
    env = dict(os.environ)
    env["ELAN_HOME"] = str(TOOLS / "elan")
    env["RUSTUP_HOME"] = str(TOOLS / "rustup")
    env["CARGO_HOME"] = str(TOOLS / "cargo")
    env["RUSTUP_TOOLCHAIN"] = RUST_TOOLCHAIN
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    extra = [TOOLS / "elan" / "bin", TOOLS / "cargo" / "bin", TOOLS / "verus" / "verus-x86-win"]
    env["PATH"] = os.pathsep.join([str(p) for p in extra] + [env.get("PATH", "")])
    return env


def sanitize(text: str) -> str:
    """Replace the absolute project path by `<verifTOP>` in tool output."""
    for root in sorted({str(ROOT), ROOT.as_posix(), str(ROOT).lower(), ROOT.as_posix().lower()},
                       key=len, reverse=True):
        text = text.replace(root, "<verifTOP>")
    return text


def run(cmd: list[str], cwd: Path, extra_env: dict[str, str] | None = None,
        timeout: float = 900) -> tuple[int, str]:
    """Run a command with the isolated tools; return (exit code, sanitized stdout+stderr)."""
    env = tool_env() | (extra_env or {})
    exe = shutil.which(cmd[0], path=env["PATH"]) or cmd[0]
    try:
        proc = subprocess.run([exe, *cmd[1:]], cwd=cwd, env=env, capture_output=True, text=True,
                              encoding="utf-8", errors="replace", timeout=timeout)
        code, out = proc.returncode, proc.stdout + proc.stderr
    except subprocess.TimeoutExpired:
        code, out = 124, f"TIMEOUT after {timeout} s\n"
    shown = " ".join(Path(c).name if os.sep in c or "/" in c else c for c in cmd)
    return code, sanitize(f"$ {shown}\n{out}")


def _ident(ch: str) -> bool:
    """Character that can belong to an identifier."""
    return ch.isalnum() or ch == "_"


def blank_comments_and_strings(text: str, lean: bool) -> tuple[str, bool]:
    """One left-to-right pass that blanks comments (nested too) and string/char literals,
    keeping newlines so that line numbers stay right. Handles Rust byte/C literals (`b'"'`,
    `b"…"`, `c"…"`, `br#"…"#`, `cr#"…"#`) and Lean names in guillemets (`«"»`). Returns the
    blanked text and whether a comment or literal was left open (then the file is rejected)."""
    line_c, open_c, close_c = ("--", "/-", "-/") if lean else ("//", "/*", "*/")
    out, i, n, unclosed = list(text), 0, len(text), False

    def wipe(a: int, b: int) -> None:
        for k in range(a, min(b, n)):
            if out[k] != "\n":
                out[k] = " "

    def literal_start(k: int) -> bool:
        """No identifier glued before position k, except a Rust prefix letter b/c/r on its own."""
        before = text[k - 1] if k else " "
        if not _ident(before):
            return True
        if lean or before not in "bcr":
            return False
        k2 = k - 1
        while k2 > 0 and text[k2 - 1] in "bcr" and k - k2 < 2:
            k2 -= 1
        return k2 == 0 or not _ident(text[k2 - 1])

    def string_end(j: int, interpolated: bool) -> int:
        """Index just after the closing quote of a string whose body starts at j (n + 1 if
        unclosed). In Lean `s!"…{term}…"` the term may hold its own literals (`'"'`, `"…"`)."""
        while j < n:
            if text[j] == "\\":
                j += 2
            elif text[j] == '"':
                return j + 1
            elif interpolated and text[j] == "{":
                depth, j = 1, j + 1
                while j < n and depth:
                    if text[j] in "{}":
                        depth += 1 if text[j] == "{" else -1
                        j += 1
                    elif text.startswith("--", j):  # comments inside the term (round 4)
                        end = text.find("\n", j)
                        j = n if end < 0 else end
                    elif text.startswith("/-", j):
                        end = text.find("-/", j + 2)
                        j = n if end < 0 else end + 2
                    elif text[j] == '"':
                        j = string_end(j + 1, text[j - 1] == "!")
                    elif text[j] == "'" and j + 2 < n and text[j + 2] == "'":
                        j += 3
                    elif text[j] == "'" and text.startswith("\\", j + 1):
                        end = text.find("'", j + 3)
                        j = j + 1 if end < 0 else end + 1
                    else:
                        j += 1
            else:
                j += 1
        return n + 1

    while i < n:
        raw = re.match(r'r(#*)"', text[i:]) if text[i] == "r" else None  # Lean has r#"…"# too
        if lean and text[i] == "«":
            end = text.find("»", i)
            unclosed |= end < 0
            i = n if end < 0 else end + 1  # a name, kept as code
            continue
        if text.startswith(line_c, i):
            j = text.find("\n", i)
            j = n if j < 0 else j
        elif text.startswith(open_c, i):
            depth, j = 1, i + 2
            while j < n and depth:
                if text.startswith(open_c, j):
                    depth, j = depth + 1, j + 2
                elif text.startswith(close_c, j):
                    depth, j = depth - 1, j + 2
                else:
                    j += 1
            unclosed |= depth > 0
        elif raw and literal_start(i):
            end = text.find('"' + raw.group(1), i + len(raw.group(0)))
            unclosed |= end < 0
            j = n if end < 0 else end + 1 + len(raw.group(1))
        elif text[i] == '"' and (literal_start(i) or lean):
            j = string_end(i + 1, lean and i > 0 and text[i - 1] == "!")
            unclosed |= j > n
        elif text[i] == "'" and literal_start(i):
            if text.startswith("\\", i + 1):
                end = text.find("'", i + 3)
                j = i + 1 if end < 0 else end + 1
            elif i + 2 < n and text[i + 2] == "'":
                j = i + 3
            else:  # Rust lifetime or Lean name quote: not a literal
                i += 1
                continue
        else:
            i += 1
            continue
        wipe(i, j)
        i = j
    return "".join(out), unclosed


def scan(files: list[Path], patterns: list[tuple[str, bool]], lean: bool) -> list[str]:
    """`file:line: forbidden token` for every pattern found, each (file, line, pattern) once.
    Each pattern is (regex, raw). Non-raw ones are searched in the code with comments and literals
    blanked. Raw ones are searched in BOTH texts: the raw text (no odd literal can hide them) and
    the blanked code (a comment between two tokens, `#[/**/cfg` or `import/- -/Lean`, cannot split
    them there: blanked, the comment becomes spaces)."""
    hits: dict[tuple, str] = {}
    for f in files:
        text = f.read_text(encoding="utf-8")
        code, unclosed = blank_comments_and_strings(text, lean)
        where = f.relative_to(ROOT).as_posix()
        if unclosed:
            hits[(where, 0, "")] = f"{where}: unterminated comment or literal"
        for pat, raw in patterns:
            for source in (text, code) if raw else (code,):
                for match in re.finditer(pat, source, flags=re.M):
                    line = source.count("\n", 0, match.start()) + 1
                    token = " ".join(match.group(0).split())
                    hits.setdefault((where, line, pat), f"{where}:{line}: forbidden `{token}`")
    return list(hits.values())
