#!/usr/bin/env python3
"""PreToolUse hook for Bash: ask a human before commands that cross a riffai-dev gate.

Gates: push to main/master, force push, production deploys, infrastructure apply/destroy,
destructive SQL, recursive bucket deletion. Returns permissionDecision "ask" with a reason;
everything else passes through silently. Disable with RIFFAI_DEV_GUARD=off.
"""
from __future__ import annotations

import json
import os
import re
import sys

RULES: list[tuple[str, str]] = [
    (r"\bgit\s+push\b[^|;&]*\s(?:\S+:)?(?:refs/heads/)?(main|master)\b", "push to main/master (merge gate)"),
    (r"\bgit\s+push\b[^|;&]*\s(--force\b|--force-with-lease\b|-f\b)", "force push rewrites shared history"),
    (r"\bgcloud\s+run\s+(deploy|services\s+(update|replace)|jobs\s+(deploy|update))\b[^|;&]*prod",
     "Cloud Run change targeting production"),
    (r"\b(gcloud\s+(app|functions)\s+deploy)\b[^|;&]*prod", "production deploy"),
    (r"\bterraform\s+(apply|destroy)\b", "infrastructure apply/destroy"),
    (r"\bkubectl\b(?=[^|;&]*\b(apply|delete|rollout|scale)\b)(?=[^|;&]*prod)", "Kubernetes change in production"),
    (r"\b(DROP\s+(TABLE|DATABASE|SCHEMA)|TRUNCATE\s+TABLE?)\b", "destructive SQL (data deletion gate)"),
    (r"\bDELETE\s+FROM\s+\w+\s*(;|$|\")", "DELETE without WHERE (data deletion gate)"),
    (r"\b(gsutil\s+(-m\s+)?rm\s+-r|gcloud\s+storage\s+rm\s+(-r|--recursive))\b", "recursive bucket deletion"),
    (r"(?=[^|;&]*prod)[^|;&]*\b(alembic|prisma\s+migrate|knex\s+migrate|django-admin\s+migrate|manage\.py\s+migrate)\b",
     "production migration"),
]


def check(command: str) -> str | None:
    for pattern, reason in RULES:
        if re.search(pattern, command, flags=re.IGNORECASE):
            return reason
    return None


def main() -> None:
    if os.environ.get("RIFFAI_DEV_GUARD", "").lower() == "off":
        return
    try:
        payload = json.load(sys.stdin)
    except (json.JSONDecodeError, ValueError):
        return
    if payload.get("tool_name") != "Bash":
        return
    command = (payload.get("tool_input") or {}).get("command", "")
    reason = check(command)
    if reason:
        print(json.dumps({"hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": "ask",
            "permissionDecisionReason": f"riffai-dev gate: {reason}. A human must approve this command.",
        }}))


if __name__ == "__main__":
    main()
