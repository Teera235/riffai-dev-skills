#!/usr/bin/env python3
"""SessionStart hook: inject the riffai-dev iron laws and the repo's lesson index.

Prints Claude Code hook JSON on stdout. Never fails the session: any error
falls back to the rules without the lesson index.
"""
from __future__ import annotations

import json
import os
import re
from pathlib import Path

MAX_LESSONS = 25

RULES = """<riffai-dev>
This session has the riffai-dev plugin. For ANY software task (feature, fix, pipeline, refactor, migration):
1. Use the `riffai-dev` skill first and state `Size: S|M|L — <reason>` before writing code.
2. M/L: no code before the spec is approved (`riffai-dev-spec`).
3. No "done" without fresh evidence: a command run in this session and its observed output.
4. The author never has the last word: M/L changes get an independent review (`riffai-dev-review`).
5. No merge to main, production deploy, prod migration or data deletion without a human yes. A request to deploy is not the yes:
   first send the gate message (what changes, risk, rollback, verification) and wait. Never run the command to make the guard ask.
6. After a surprise or a caught defect, use `riffai-dev-learn` to make the lesson a test, lint rule or note.
Commands: /riffai-dev:dev /riffai-dev:spec /riffai-dev:build /riffai-dev:review /riffai-dev:ship /riffai-dev:learn /riffai-dev:autopilot
Set up once per machine: /riffai-dev:setup · new project: /riffai-dev:new-project
</riffai-dev>"""


def frontmatter(text: str) -> dict[str, str]:
    if not text.startswith("---"):
        return {}
    end = text.find("\n---", 3)
    if end == -1:
        return {}
    meta = {}
    for line in text[3:end].splitlines():
        if ":" in line:
            key, val = line.split(":", 1)
            meta[key.strip()] = val.strip()
    return meta


def lesson_index(project: Path) -> list[str]:
    lines: list[str] = []
    folder = project / "docs" / "lessons"
    if folder.is_dir():
        for path in sorted(folder.glob("*.md"), reverse=True)[:MAX_LESSONS]:
            try:
                text = path.read_text(encoding="utf-8", errors="replace")
            except OSError:
                continue
            meta = frontmatter(text)
            title = next((l.lstrip("# ").strip() for l in text.splitlines() if l.startswith("# ")), path.stem)
            when = meta.get("applies_when", "")
            lines.append(f"- {path.relative_to(project)}: {title}" + (f" (when: {when})" if when else ""))
    legacy = project / "docs" / "lessons.md"
    if legacy.is_file():
        entries = [l.strip() for l in legacy.read_text(encoding="utf-8", errors="replace").splitlines()
                   if re.match(r"^\s*[-*]?\s*\d{4}-\d{2}-\d{2}", l)]
        lines += [f"- docs/lessons.md: {e.lstrip('-* ')}" for e in entries[-10:]]
    return lines


def env_block(project: Path) -> str:
    """Stack check and toolbox from riffai-dev-env (auth results cached, so this stays fast)."""
    import importlib.util
    script = Path(__file__).resolve().parents[1] / "skills/riffai-dev-env/scripts/env_check.py"
    spec = importlib.util.spec_from_file_location("env_check", script)
    env_check = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(env_check)
    lines, ok = env_check.report(env_check.load_stack(), project)
    head = "Environment (fix problems marked MISSING / NOT LOGGED IN before the first task):" if not ok else "Environment:"
    return "\n<riffai-env>\n" + head + "\n" + "\n".join(lines[:40]) + "\n</riffai-env>"


def main() -> None:
    context = RULES
    try:
        project = Path(os.environ.get("CLAUDE_PROJECT_DIR") or os.getcwd())
        if os.environ.get("RIFFAI_DEV_ENV", "").lower() != "off":
            try:
                context += env_block(project)
            except Exception:  # noqa: BLE001 - the environment check must never break the session
                pass
        lessons = lesson_index(project)
        if lessons:
            context += ("\n<repo-lessons>\nLessons recorded in this repo. Read the full file when its "
                        "situation matches your task:\n" + "\n".join(lessons) + "\n</repo-lessons>")
    except Exception:  # noqa: BLE001 - a hook must never break the session
        pass
    print(json.dumps({"hookSpecificOutput": {"hookEventName": "SessionStart",
                                             "additionalContext": context}}))


if __name__ == "__main__":
    main()
