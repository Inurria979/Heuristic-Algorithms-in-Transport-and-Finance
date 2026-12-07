"""Run the Antigravity CLI (`agy`) headless: one prompt in, the result envelope out.

Uses the Google AI Pro subscription through the credentials cached by an interactive `agy` login.
The prompt goes through stdin as stream-json, so its length is not bound by the command line.
"""

import asyncio
import json
import os
import shutil
from pathlib import Path


class AgyError(Exception):
    """agy is missing, failed or returned no result."""


def agy_path():
    """Locate the agy executable: AGY_BIN, PATH or the default Windows install folder."""
    if os.environ.get("AGY_BIN"):
        return os.environ["AGY_BIN"]
    found = shutil.which("agy")
    if found:
        return found
    default = Path(os.environ.get("LOCALAPPDATA", "")) / "agy" / "bin" / "agy.exe"
    return str(default) if default.is_file() else None


def summarise_steps(events):
    """Count the tools the agent used, from the stream-json step updates."""
    tools = {}
    for ev in events:
        step = ev.get("step_update") or {}
        if step.get("step_type") == "tool" and step.get("state") == "DONE":
            name = step.get("tool_name") or (step.get("tool_info") or {}).get("name") or "?"
            tools[name] = tools.get(name, 0) + 1
    return tools


async def run_agy(prompt, model, cwd, timeout_s=1800, mode=None, add_dirs=(), events_path=None):
    """Run one headless turn; returns (result_envelope, events, stderr_text)."""
    exe = agy_path()
    if not exe:
        raise AgyError("agy not found: install the Antigravity CLI and run `agy` once to sign in")
    args = [exe, "--model", model, "--input-format", "stream-json", "--output-format", "stream-json",
            "--print-timeout", f"{int(timeout_s)}s", "--disable-slash-commands"]
    if mode:
        args += ["--mode", mode]
    for d in add_dirs:
        args += ["--add-dir", str(d)]
    env = {k: v for k, v in os.environ.items() if k != "VIRTUAL_ENV"}   # this server's venv is not the agent's
    proc = await asyncio.create_subprocess_exec(
        *args, cwd=str(cwd), env=env, stdin=asyncio.subprocess.PIPE,
        stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE)
    message = json.dumps({"event": "user", "message": {"content": prompt}}, ensure_ascii=False) + "\n"
    proc.stdin.write(message.encode("utf-8"))
    await proc.stdin.drain()
    proc.stdin.close()

    events, result = [], None
    log = open(events_path, "w", encoding="utf-8") if events_path else None

    async def read_stdout():
        nonlocal result
        async for raw in proc.stdout:
            line = raw.decode("utf-8", errors="replace").strip()
            if not line:
                continue
            if log:
                log.write(line + "\n")
                log.flush()
            try:
                ev = json.loads(line)
            except json.JSONDecodeError:
                continue
            events.append(ev)
            if ev.get("event") == "result":
                result = ev.get("result") or ev

    try:
        async with asyncio.timeout(timeout_s + 120):
            _, err = await asyncio.gather(read_stdout(), proc.stderr.read())
            await proc.wait()
    except TimeoutError:
        proc.kill()
        raise AgyError(f"agy did not finish in {timeout_s + 120} s") from None
    finally:
        if log:
            log.close()
    stderr = err.decode("utf-8", errors="replace").strip()
    if result is None:
        raise AgyError(f"agy exited {proc.returncode} without a result: {stderr[-800:] or '(no stderr)'}")
    return result, events, stderr


async def list_models():
    """Output of `agy models` (text), used by the checks."""
    exe = agy_path()
    if not exe:
        raise AgyError("agy not found")
    proc = await asyncio.create_subprocess_exec(exe, "models", stdout=asyncio.subprocess.PIPE,
                                                stderr=asyncio.subprocess.PIPE)
    out, err = await asyncio.wait_for(proc.communicate(), 120)
    if proc.returncode:
        raise AgyError(err.decode("utf-8", errors="replace").strip()[-500:])
    return out.decode("utf-8", errors="replace")
