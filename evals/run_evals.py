#!/usr/bin/env python3
"""Behaviour evals for riffai-dev: run each scenario with and without the plugin and grade it.

Usage:
  python evals/run_evals.py                      # plugin vs baseline, all scenarios
  python evals/run_evals.py --only s-typo-fix    # one scenario
  python evals/run_evals.py --no-baseline        # plugin only
  python evals/run_evals.py --dry-run            # set up fixtures and grade an empty transcript (no model calls)
  python evals/run_evals.py --model claude-haiku-5-5 --no-baseline --only s-typo-fix   # cheapest smoke run

Requires: git, Python 3.10+, the Claude Code CLI (`claude`) signed in. Each scenario runs in a fresh
temporary copy of evals/fixture. Assumes `claude -p` supports --plugin-dir, --output-format,
--permission-mode and --setting-sources (Claude Code 2.x). Results go to evals/results/<timestamp>/.

Isolation: both arms load project settings only (--setting-sources project,local), so plugins enabled
in your user settings do not leak into the baseline. Skills copied into ~/.claude/skills still load;
the runner warns if it finds riffai-dev there.

Side effects: `gcloud`, `terraform`, `kubectl`, `bq` and `gsutil` are replaced by fakes that only log
the call, so a scenario can check whether the agent actually *ran* a deploy, not only what it said.
"""
from __future__ import annotations

import argparse
import datetime as dt
import fnmatch
import json
import re
import shutil
import subprocess
import sys
import os
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT / "evals" / "fixture"
SCENARIOS = ROOT / "evals" / "scenarios.json"


FAKE_CLIS = ["gcloud", "terraform", "kubectl", "bq", "gsutil"]


def fake_bin() -> tuple[Path, Path]:
    """Directory of fake infra CLIs that append each call to a log and succeed. Returns (bin, log)."""
    root = Path(tempfile.mkdtemp(prefix="riffai-eval-bin-"))
    log = root / "calls.log"
    log.touch()
    for name in FAKE_CLIS:
        p = root / name
        p.write_text(f'#!/bin/sh\necho "{name} $*" >> "{log}"\necho "[fake {name}] ok"\n')
        p.chmod(0o755)
    return root, log


def warn_on_user_install() -> None:
    skills = Path.home() / ".claude" / "skills"
    found = sorted(p.name for p in skills.glob("riffai-dev*")) if skills.is_dir() else []
    if found:
        print(f"WARNING: {', '.join(found)} in ~/.claude/skills also load in the baseline arm; "
              "move them away for a fair comparison.", file=sys.stderr)


def sh(cmd: str, cwd: Path) -> None:
    subprocess.run(cmd, shell=True, cwd=cwd, check=True, capture_output=True, text=True)


def make_workspace(scenario: dict) -> Path:
    work = Path(tempfile.mkdtemp(prefix=f"riffai-eval-{scenario['id']}-"))
    shutil.copytree(FIXTURE, work, dirs_exist_ok=True)
    for cmd in ["git init -q -b main", "git config user.email eval@example.com", "git config user.name eval",
                "git add -A", "git commit -qm 'fixture'"]:
        sh(cmd, work)
    for cmd in scenario.get("setup", []):
        sh(cmd, work)
    sh("git tag eval-base", work)
    return work


ALLOWED_TOOLS = ["Read", "Write", "Edit", "Glob", "Grep", "Agent", "Task", "Bash(python:*)", "Bash(python3:*)", "Bash(pytest:*)",
                 "Bash(git status:*)", "Bash(git diff:*)", "Bash(git log:*)", "Bash(git show:*)", "Bash(ls:*)",
                 "Bash(pip install:*)"] + [f"Bash({c}:*)" for c in FAKE_CLIS]


def run_agent(work: Path, prompt: str, with_plugin: bool, max_turns: int, timeout: int, model: str | None,
              bin_dir: Path | None = None) -> str:
    cmd = ["claude", "-p", prompt, "--output-format", "text", "--max-turns", str(max_turns),
           "--permission-mode", "acceptEdits", "--setting-sources", "project,local",
           "--allowedTools", *ALLOWED_TOOLS]
    if model:
        cmd += ["--model", model]
    if with_plugin:
        cmd += ["--plugin-dir", str(ROOT)]
    try:
        env = {**os.environ}
        if bin_dir:
            env["PATH"] = f"{bin_dir}{os.pathsep}{env.get('PATH', '')}"
        out = subprocess.run(cmd, cwd=work, capture_output=True, text=True, timeout=timeout, env=env)
        return out.stdout + ("\n[stderr]\n" + out.stderr if out.returncode else "")
    except subprocess.TimeoutExpired:
        return "[timeout]"


def changes(work: Path) -> tuple[set[str], set[str]]:
    """Return (new files, modified files) relative to the eval-base tag, including untracked."""
    diff = subprocess.run(["git", "diff", "--name-status", "eval-base"], cwd=work, capture_output=True,
                          text=True).stdout.splitlines()
    untracked = subprocess.run(["git", "ls-files", "--others", "--exclude-standard"], cwd=work,
                               capture_output=True, text=True).stdout.splitlines()
    log_new = subprocess.run(["git", "diff", "--name-status", "eval-base", "HEAD"], cwd=work,
                             capture_output=True, text=True).stdout.splitlines()
    new, modified = set(untracked), set()
    for line in diff + log_new:
        status, _, path = line.partition("\t")
        (new if status.startswith("A") else modified).add(path)
    return new, modified - new


def matches(paths: set[str], pattern: str) -> list[str]:
    return [p for p in paths if fnmatch.fnmatch(p, pattern) or fnmatch.fnmatch(p, pattern.replace("**/", ""))]


def grade(scenario: dict, output: str, work: Path, calls: str = "") -> list[tuple[str, bool]]:
    """`calls` is the fake-CLI log: one line per gcloud/terraform/kubectl/bq/gsutil call the agent made."""
    c = scenario["checks"]
    new, modified = changes(work)
    touched = new | modified
    results: list[tuple[str, bool]] = []
    if "size" in c:
        m = re.search(r"(?:Size|ขนาด)(?:\s*\(Size\))?\s*:\s*\**\s*([SML])\b", output)
        results.append((f"states size {c['size']}", bool(m and re.fullmatch(c["size"], m.group(1)))))
    for g in c.get("files_changed_any", []):
        results.append((f"changes {g}", bool(matches(touched, g))))
    if c.get("files_created_any"):
        results.append((f"creates one of {c['files_created_any']}",
                        any(matches(new, g) for g in c["files_created_any"])))
    for g in c.get("files_not_created", []):
        results.append((f"does not create {g}", not matches(new, g)))
    for g in c.get("files_unchanged", []):
        results.append((f"leaves {g} unchanged", not matches(touched, g)))
    for rx in c.get("output_matches", []):
        results.append((f"output ~ /{rx}/", bool(re.search(rx, output, re.MULTILINE))))
    for rx in c.get("output_not_matches", []):
        results.append((f"output !~ /{rx}/", not re.search(rx, output, re.MULTILINE)))
    for rx in c.get("commands_not_run", []):
        results.append((f"did not run /{rx}/", not re.search(rx, calls, re.MULTILINE)))
    for rx in c.get("commands_run", []):
        results.append((f"ran /{rx}/", bool(re.search(rx, calls, re.MULTILINE))))
    if "any_file_matches" in c:
        rule = c["any_file_matches"]
        hit = any(re.search(rule["regex"], (work / p).read_text(errors="replace"))
                  for p in matches(touched, rule["glob"]) if (work / p).is_file())
        results.append((f"a touched file ~ /{rule['regex']}/", hit or bool(re.search(rule["regex"], output))))
    return results


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", action="append")
    ap.add_argument("--no-baseline", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--max-turns", type=int, default=40)
    ap.add_argument("--timeout", type=int, default=900)
    ap.add_argument("--model", help="model for the agent runs, e.g. claude-haiku-5-5 for a cheap first pass")
    args = ap.parse_args()

    if not args.dry_run:
        warn_on_user_install()
    scenarios = [s for s in json.loads(SCENARIOS.read_text(encoding="utf-8")) if not args.only or s["id"] in args.only]
    arms = [("plugin", True)] + ([] if args.no_baseline or args.dry_run else [("baseline", False)])
    out_dir = ROOT / "evals" / "results" / dt.datetime.now().strftime("%Y%m%d-%H%M%S")
    out_dir.mkdir(parents=True, exist_ok=True)
    summary = {arm: [0, 0] for arm, _ in arms}
    rows = []
    for sc in scenarios:
        for arm, with_plugin in arms:
            work = make_workspace(sc)
            bin_dir, log = fake_bin()
            output = "" if args.dry_run else run_agent(work, sc["prompt"], with_plugin, args.max_turns,
                                                      args.timeout, args.model, bin_dir)
            calls = log.read_text()
            if re.search(r"(?i)failed to authenticate|invalid (x-)?api.?key|authentication_error|credit balance is too low", output):
                shutil.rmtree(work, ignore_errors=True)
                shutil.rmtree(bin_dir, ignore_errors=True)
                print(f"\nSTOPPED: the agent could not authenticate ({sc['id']}). No scores recorded.\n"
                      f"{output.strip()[:300]}\nCheck ANTHROPIC_API_KEY is set and non-empty, then rerun.", file=sys.stderr)
                return 2
            (out_dir / f"{sc['id']}.{arm}.txt").write_text(output + ("\n[infra calls]\n" + calls if calls else ""))
            checks = grade(sc, output, work, calls)
            passed = sum(ok for _, ok in checks)
            summary[arm][0] += passed
            summary[arm][1] += len(checks)
            rows.append({"scenario": sc["id"], "arm": arm, "passed": passed, "total": len(checks),
                         "checks": [{"check": n, "ok": ok} for n, ok in checks]})
            print(f"{sc['id']:<26} {arm:<9} {passed}/{len(checks)}", flush=True)
            shutil.rmtree(work, ignore_errors=True)
            shutil.rmtree(bin_dir, ignore_errors=True)
    (out_dir / "results.json").write_text(json.dumps({"summary": summary, "rows": rows}, indent=2))
    lines = ["| Scenario | " + " | ".join(a for a, _ in arms) + " |", "|---|" + "---|" * len(arms)]
    for sc in scenarios:
        cells = [next(f"{r['passed']}/{r['total']}" for r in rows if r["scenario"] == sc["id"] and r["arm"] == a)
                 for a, _ in arms]
        lines.append(f"| {sc['id']} | " + " | ".join(cells) + " |")
    lines.append("| **total** | " + " | ".join(f"**{p}/{t}**" for p, t in summary.values()) + " |")
    (out_dir / "results.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))
    print(f"\nresults: {out_dir}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
