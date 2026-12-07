"""Run an agent of .claude/agents/ as a sub-agent of another model family (Gemini via headless `agy`).

The orchestrator launches it with Bash (in the background) instead of the Agent tool:

  uv run --quiet --directory .claude/mcp/segunda-opinion agente.py --agent code-reviewer \
      --model gemini-4-hydrogen-high --project GRASP --prompt-file GRASP/ignore/code_loop/t/prompt_revisor_r1.md \
      --expect GRASP/ignore/code_loop/t/revision_r1.md

The agent's instructions (body of .claude/agents/<agent>.md), the repo rules (CLAUDE.md) and the task are
sent as one prompt; the agent works in the repository with its own tools and its final message is printed.
Exit code: 0 if it finished (and wrote --expect, when given), 1 otherwise, so the caller can fall back to Claude.
"""

import argparse
import asyncio
import re
import sys
import time
from datetime import datetime
from pathlib import Path

from agy import AgyError, run_agy, summarise_steps

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
AGENTS = REPO / ".claude" / "agents"

HEADER = """# Execution context

You are a sub-agent launched by an orchestrator that runs in Claude Code. You run through the Antigravity
CLI in headless mode: nobody can answer questions, so work autonomously until the task is done.

- Working directory: the repository root ({repo}). Paths in the task are relative to it.
- The instructions below were written for Claude Code agents. Tool names such as Read, Grep, Glob, Write,
  Edit or Bash mean your own equivalent tools. Tools whose name starts with `mcp__` are NOT available to
  you: skip the steps that need them and write in your report "no disponible: agente externo ({model})".
- Agents named in the instructions (code-writer, paper-reviewer...) are not reachable from here.
- Never commit, push, or change files your instructions do not allow you to change.
- Your final message is returned to the orchestrator: follow the final-message format of your instructions.
"""


def agent_body(name):
    """Instructions of a Claude Code agent definition, without its YAML frontmatter."""
    path = AGENTS / f"{name}.md"
    if not re.fullmatch(r"[a-z][a-z0-9-]*", name) or not path.is_file():
        known = ", ".join(sorted(p.stem for p in AGENTS.glob("*.md")))
        raise SystemExit(f"unknown agent {name!r}; known: {known}")
    text = path.read_text(encoding="utf-8")
    return re.sub(r"\A---\n.*?\n---\n", "", text, count=1, flags=re.S).strip()


def project_rules(project):
    """Root CLAUDE.md plus the project's own CLAUDE.md, if any."""
    parts = [("CLAUDE.md", REPO / "CLAUDE.md"), (f"{project}/CLAUDE.md", REPO / project / "CLAUDE.md")]
    return "\n\n".join(f"## {label}\n\n{p.read_text(encoding='utf-8')}" for label, p in parts if p.is_file())


def build_prompt(agent, model, project, task):
    """Full prompt: execution context, repo rules, agent instructions and the task."""
    return "\n\n".join([
        HEADER.format(repo=REPO.as_posix(), model=model),
        "# Repository rules\n\n" + project_rules(project),
        f"# Your role: {agent}\n\n" + agent_body(agent),
        "# Task\n\n" + task,
    ])


def resolve(path):
    """Repo-relative or absolute path."""
    p = Path(path)
    return p if p.is_absolute() else REPO / p


def main():
    """Parse arguments, run the agent and print a short report."""
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--agent", required=True, help="name of a file in .claude/agents/ (without .md)")
    ap.add_argument("--model", required=True, help="agy model slug, e.g. gemini-4-hydrogen-high, gemini-4-neon-medium")
    ap.add_argument("--project", required=True, help="project folder (logs go to <project>/ignore/agentes_externos/)")
    src = ap.add_mutually_exclusive_group(required=True)
    src.add_argument("--prompt", help="task text")
    src.add_argument("--prompt-file", help="file with the task text (repo-relative or absolute)")
    ap.add_argument("--expect", help="file the agent must write (e.g. its report); missing = failure")
    ap.add_argument("--timeout", type=int, default=1800, help="seconds (default 1800)")
    ap.add_argument("--mode", help="agy --mode (auto, accept-edits, plan); default: agy's own")
    args = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

    if not re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]*", args.project) or not (REPO / args.project).is_dir():
        raise SystemExit(f"unknown project folder: {args.project}")
    task = args.prompt if args.prompt is not None else resolve(args.prompt_file).read_text(encoding="utf-8")
    prompt = build_prompt(args.agent, args.model, args.project, task)

    log_dir = REPO / args.project / "ignore" / "agentes_externos"
    log_dir.mkdir(parents=True, exist_ok=True)
    stem = f"{datetime.now():%Y%m%d-%H%M%S}_{args.agent}_{args.model}"
    (log_dir / f"{stem}_prompt.md").write_text(prompt, encoding="utf-8")
    events_path = log_dir / f"{stem}_events.jsonl"
    expect = resolve(args.expect) if args.expect else None
    t0 = time.time()

    try:
        result, events, stderr = asyncio.run(run_agy(prompt, args.model, REPO, args.timeout, args.mode,
                                                     events_path=events_path))
    except AgyError as exc:
        print(f"FAILED: {exc}\nlog: {events_path.relative_to(REPO).as_posix()}")
        return 1

    status = result.get("status")
    wrote = expect is not None and expect.is_file() and expect.stat().st_mtime >= t0 - 1
    ok = status == "SUCCESS" and (expect is None or wrote)
    usage = result.get("usage") or {}
    tools = summarise_steps(events)
    denied = [ln for ln in stderr.splitlines() if re.search(r"denied|permission", ln, re.I)]
    print(f"{'OK' if ok else 'FAILED'}: {args.agent} on {args.model}, status {status}, "
          f"{result.get('duration_seconds', '?')} s, {result.get('num_turns', '?')} turns, "
          f"tokens in/out/thinking {usage.get('input_tokens')}/{usage.get('output_tokens')}/{usage.get('thinking_tokens')}")
    if expect is not None:
        print(f"expected file {args.expect}: {'written' if wrote else 'NOT WRITTEN'}")
    if tools:
        print("tools: " + ", ".join(f"{k}×{v}" for k, v in sorted(tools.items())))
    if denied:
        print("permission notices (soft-denied tools):\n  " + "\n  ".join(denied[:10]))
    if result.get("error"):
        print(f"error: {result['error']}")
    print(f"log: {events_path.relative_to(REPO).as_posix()}  (conversation {result.get('conversation_id')})")
    print("\n--- final message ---\n" + (result.get("response") or "(empty)"))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
