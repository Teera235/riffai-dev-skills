#!/usr/bin/env python3
"""PostToolUse hook for Bash: a green test command that ran nothing is not proof.

After a test command (pytest, unittest, jest, vitest, mocha, go test, cargo test, bun test, npm/yarn/pnpm test)
it reads the runner's summary:
- 0 tests ran (all skipped, none collected, filter matched nothing): block with a reason, so the agent
  cannot log it as a pass.
- some tests skipped: add a note that the skipped ones did not run and must not be this task's tests.
Anything else, or output it cannot read, passes silently. Disable with RIFFAI_DEV_TESTCOUNT=off.
"""
from __future__ import annotations

import importlib.util
import json
import os
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def load_counter():
    spec = importlib.util.spec_from_file_location("count_tests", ROOT / "skills/riffai-dev-build/scripts/count_tests.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules["count_tests"] = module  # dataclasses look the module up by name
    spec.loader.exec_module(module)
    return module

TEST_CMD = re.compile(
    r"(?:^|[\s;&|(])(?:pytest|py\.test|python3?\s+-m\s+(?:pytest|unittest)|go\s+test|cargo\s+test|bun\s+test"
    r"|(?:npx\s+|bunx\s+)?(?:jest|vitest|mocha)|(?:npm|yarn|pnpm)\s+(?:run\s+)?test)\b")


def output_text(resp) -> str:
    if isinstance(resp, str):
        return resp
    if isinstance(resp, dict):
        parts = [resp.get(k) for k in ("stdout", "stderr", "output", "content")]
        return "\n".join(p for p in parts if isinstance(p, str))
    return ""


def main() -> int:
    if os.environ.get("RIFFAI_DEV_TESTCOUNT", "").lower() == "off":
        return 0
    try:
        data = json.load(sys.stdin)
    except (json.JSONDecodeError, ValueError):
        return 0
    if data.get("tool_name") != "Bash":
        return 0
    command = (data.get("tool_input") or {}).get("command", "")
    if not TEST_CMD.search(command):
        return 0
    try:
        c = load_counter().count(output_text(data.get("tool_response")))
    except Exception:  # a broken counter must never break the session
        return 0
    if c is None:
        return 0
    if c.ran == 0:
        reason = (f"riffai-dev: {c.line()}. A test command that ran 0 tests is not proof, whatever its exit code. "
                  "Find out why (skipped, not collected, filter matched nothing, missing dependency), make the "
                  "task's tests run, and do not log this as a pass.")
        print(json.dumps({"decision": "block", "reason": reason}))
    elif c.skipped:
        note = (f"riffai-dev: {c.line()}. {c.skipped} test(s) were skipped and did not run. Check that none of "
                "them is this task's test before logging a pass (pytest -rs lists skip reasons).")
        print(json.dumps({"hookSpecificOutput": {"hookEventName": "PostToolUse", "additionalContext": note}}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
