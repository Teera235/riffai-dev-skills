#!/usr/bin/env python3
"""Bootstrap a project from the stack: GitLab repo, runner service account, labelled bucket, budget, CLAUDE.md.

    python3 new_project.py <name> [--budget N] [--apply] [--claude-md PATH]

Dry run by default: prints the commands. --apply runs them in order and stops at the first failure; it creates
billable resources, so the owner says yes first. Re-running is safe: "already exists" counts as done.
"""
from __future__ import annotations

import importlib.util
import re
import shlex
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
_spec = importlib.util.spec_from_file_location("env_check", HERE / "env_check.py")
env_check = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(env_check)


def names(stack: dict, project: str) -> dict:
    gcp = stack.get("gcp", {})
    pattern = gcp.get("name_pattern", "{company}-{project}-{purpose}")
    company = stack.get("owner", {}).get("company", "dev")
    fill = lambda purpose: pattern.format(company=company, project=project, purpose=purpose).strip("-")
    dev = (gcp.get("dev_projects") or ["<dev-project>"])[0]
    sa_id = f"{project}-runner"[:30]
    return {"dev": dev, "region": gcp.get("default_region", "asia-southeast1"), "bucket": fill("data"),
            "sa_id": sa_id, "sa": f"{sa_id}@{dev}.iam.gserviceaccount.com"}


def plan(stack: dict, project: str, budget: int | None = None) -> list[list[str]]:
    if not re.fullmatch(r"[a-z][a-z0-9-]{2,28}", project):
        raise SystemExit("project name: 3-29 chars, lowercase letters, digits and hyphens, starting with a letter")
    n, gcp, gl = names(stack, project), stack.get("gcp", {}), stack.get("gitlab", {})
    cmds = []
    if gl.get("host") and gl.get("group"):
        cmds.append(["glab", "repo", "create", f"{gl['group']}/{project}", "--private"])
    cmds += [
        ["gcloud", "iam", "service-accounts", "create", n["sa_id"], f"--project={n['dev']}", f"--display-name={project} runner"],
        ["gcloud", "storage", "buckets", "create", f"gs://{n['bucket']}", f"--project={n['dev']}", f"--location={n['region']}",
         "--uniform-bucket-level-access", "--public-access-prevention"],
        ["gcloud", "storage", "buckets", "update", f"gs://{n['bucket']}", f"--update-labels=project={project}"],
        ["gcloud", "storage", "buckets", "add-iam-policy-binding", f"gs://{n['bucket']}",
         f"--member=serviceAccount:{n['sa']}", "--role=roles/storage.objectAdmin"],
    ]
    if gcp.get("billing_account"):
        amount = budget or gcp.get("default_budget", 3500)
        cmd = ["gcloud", "billing", "budgets", "create", f"--billing-account={gcp['billing_account']}",
               f"--display-name={project}-monthly", f"--budget-amount={amount}{gcp.get('budget_currency', 'USD')}",
               f"--filter-labels=project={project}"]
        cmd += [f"--threshold-rule=percent={p / 100:g}" for p in gcp.get("budget_alerts", [30, 90, 100])]
        cmds.append(cmd)
    return cmds


def claude_md(stack: dict, project: str) -> str:
    n, gl = names(stack, project), stack.get("gitlab", {})
    return f"""# {project}

## Stack
- Code: {gl.get('host', '<gitlab>')}/{gl.get('group', '<group>')}/{project} (company code stays on GitLab)
- GCP dev project: {n['dev']} · region {n['region']} · bucket gs://{n['bucket']} · runner {n['sa']}
- Resources carry the label project={project}; the budget alert filters on it (the label must appear in billing
  data once before the filter matches).

## Toolbox
- <project scripts the agent should use first, one line each: command — what for>

## Access needed (project-specific; the stack file covers GCP login, GitLab push and region)
| What (identity → action → resource) | Who grants it | Checked by |
|---|---|---|
| {n['sa']} → read/write objects → gs://{n['bucket']} | created by new_project.py | `gcloud storage ls gs://{n['bucket']}` in T0 |
"""


def main(argv: list[str]) -> int:
    if not argv or argv[0].startswith("-"):
        print(__doc__.strip())
        return 2
    project, apply = argv[0], "--apply" in argv
    budget = int(argv[argv.index("--budget") + 1]) if "--budget" in argv else None
    stack = env_check.load_stack()
    if not stack:
        print(f"No stack file at {env_check.STACK}; run /rd-setup first.")
        return 2
    cmds = plan(stack, project, budget)
    for cmd in cmds:
        line = shlex.join(cmd)
        if not apply:
            print(line)
            continue
        print("+", line)
        p = subprocess.run(cmd, capture_output=True, text=True)
        if p.returncode and "already exists" not in (p.stderr + p.stdout).lower():
            print(p.stderr.strip() or p.stdout.strip())
            print("STOPPED: fix the error above, then re-run (finished steps are skipped as 'already exists').")
            return 1
    md = claude_md(stack, project)
    if "--claude-md" in argv:
        Path(argv[argv.index("--claude-md") + 1]).write_text(md, encoding="utf-8")
    elif not apply:
        print("\n# CLAUDE.md draft:\n" + md)
    if not apply:
        print("# dry run: nothing created. --apply after the owner approves (bucket and budget are billable).")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
