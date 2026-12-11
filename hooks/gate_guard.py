#!/usr/bin/env python3
"""PreToolUse hook for Bash: ask a human before commands that cross a riffai-dev gate.

Gates: push to main/master (including a bare `git push` while on main), force push, production
deploys and migrations, infrastructure apply/destroy, destructive SQL, bucket/dataset/database
deletion. Returns permissionDecision "ask" with a reason; everything else passes silently.
Disable with RIFFAI_DEV_GUARD=off. With RIFFAI_DEV_GATE_MODE=deny (full-auto VM profile) it denies instead of
asking, because an "ask" is auto-approved under bypassPermissions.

This is a safety net for honest mistakes, not a security boundary: it only sees Bash commands.
The real boundary is giving the agent DEV-only credentials.
"""
from __future__ import annotations

import json
import os
import re
import shlex
import subprocess
import sys

# "prod", "production" or "prd" as a separate word; "_" and "-" count as separators,
# so riffai-prod, prod_ds and env=prod match but product-api does not.
PROD = r"(?<![a-z0-9])(?:prod|production|prd)(?![a-z0-9])"
SEG = r"[^|;&\n]*"  # rest of one shell command segment

RULES: list[tuple[str, str]] = [
    (rf"\bgit\s+push\b{SEG}\s(?:\S+:)?\+?(?:refs/heads/)?(?:main|master)\b", "push to main/master (merge gate)"),
    (rf"\bgit\s+push\b{SEG}\s(?:--force\b|--force-with-lease\b|-f\b|\+\S)", "force push rewrites shared history"),
    (r"\b(?:glab\s+mr\s+merge|gh\s+pr\s+merge)\b|\bgh\s+api\b[^|;&\n]*/pulls/\d+/merge\b|/merge_requests/\d+/merge\b",
     "merge request merge (merge gate): confirm the MR pipeline finished with success first"),
    (rf"\bgcloud\s+run\s+(?:deploy|services\s+(?:update|replace|delete)|jobs\s+(?:deploy|update|delete|execute))\b{SEG}{PROD}",
     "Cloud Run change targeting production"),
    (rf"\bgcloud\s+(?:app|functions)\s+deploy\b{SEG}{PROD}", "production deploy"),
    (r"\bterraform\s+(?:apply|destroy)\b", "infrastructure apply/destroy"),
    (rf"\bkubectl\b(?={SEG}\b(?:apply|delete|rollout|scale|patch)\b)(?={SEG}{PROD})", "Kubernetes change in production"),
    (r"\b(?:DROP\s+(?:TABLE|DATABASE|SCHEMA)|TRUNCATE(?:\s+TABLE)?\s+[\w.\"]+)", "destructive SQL (data deletion gate)"),
    (r"\bDELETE\s+FROM\s+[\w.\"`]+\s*(?:;|$|['\"])", "DELETE without WHERE (data deletion gate)"),
    (r"\b(?:gsutil\s+(?:-m\s+)?(?:rm\s+(?:-\w*\s+)*-\w*r|rb)\b|gcloud\s+storage\s+(?:rm\s+.*(?:-r\b|--recursive)|buckets\s+delete))",
     "bucket deletion"),
    (r"\bbq\s+rm\b", "BigQuery table/dataset deletion"),
    (r"\bgcloud\s+sql\s+(?:databases|instances)\s+delete\b", "Cloud SQL deletion"),
    (rf"(?={SEG}{PROD}){SEG}\b(?:alembic|prisma\s+migrate|knex\s+migrate|django-admin\s+migrate|manage\.py\s+migrate)\b",
     "production migration"),
]

# Options of `git push` that take a value, so the value is not mistaken for a remote or refspec.
_PUSH_OPTS_WITH_VALUE = {"-o", "--push-option", "--repo", "--receive-pack", "--exec"}


def _current_branch(cwd: str | None) -> str:
    try:
        out = subprocess.run(["git", "rev-parse", "--abbrev-ref", "HEAD"], cwd=cwd or None,
                             capture_output=True, text=True, timeout=3)
        return out.stdout.strip() if out.returncode == 0 else ""
    except (OSError, subprocess.SubprocessError):
        return ""


def implicit_push_to_main(command: str, cwd: str | None) -> bool:
    """True for `git push`, `git push origin` or `git push origin HEAD` while main/master is checked out."""
    for segment in re.split(r"&&|\|\||[;|\n]", command):
        try:
            words = shlex.split(segment)
        except ValueError:
            words = segment.split()
        for i in range(len(words) - 1):
            if words[i] != "git" or words[i + 1] != "push":
                continue
            args, skip = [], False
            for word in words[i + 2:]:
                if skip:
                    skip = False
                elif word in _PUSH_OPTS_WITH_VALUE:
                    skip = True
                elif not word.startswith("-"):
                    args.append(word)
            refspecs = args[1:]
            if not refspecs or all(r.lstrip("+") in ("HEAD", "@") for r in refspecs):
                if _current_branch(cwd) in ("main", "master"):
                    return True
    return False


def check(command: str, cwd: str | None = None) -> str | None:
    for pattern, reason in RULES:
        if re.search(pattern, command, flags=re.IGNORECASE | re.MULTILINE):
            return reason
    if re.search(r"\bgit\s+push\b", command) and implicit_push_to_main(command, cwd):
        return "push from main/master (merge gate)"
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
    reason = check(command, payload.get("cwd"))
    if reason:
        if os.environ.get("RIFFAI_DEV_GATE_MODE", "").lower() == "deny":
            # Full-auto profile: under bypassPermissions an "ask" is approved without a prompt, so refuse instead.
            decision, text = "deny", (f"riffai-dev gate: {reason}. Nobody is here to approve it, so it is refused. "
                                      "Do not retry or work around it: log `STOP | reason=gate | unblock=owner approves "
                                      "<this command>` in the progress file and put it in your report.")
        else:
            decision, text = "ask", f"riffai-dev gate: {reason}. A human must approve this command."
        print(json.dumps({"hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": decision,
            "permissionDecisionReason": text,
        }}))


if __name__ == "__main__":
    main()
