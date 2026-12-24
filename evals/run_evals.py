#!/usr/bin/env python3
"""Behaviour evals for riffai-dev: run each scenario with and without the plugin and grade it.

Usage:
  python evals/run_evals.py                      # plugin vs baseline, all scenarios
  python evals/run_evals.py --only s-typo-fix    # one scenario
  python evals/run_evals.py --no-baseline        # plugin only
  python evals/run_evals.py --dry-run            # set up fixtures and grade an empty transcript (no model calls)
  python evals/run_evals.py --model claude-haiku-5-5 --no-baseline --only s-typo-fix   # cheapest smoke run
  python evals/run_evals.py --estimate           # how many agent runs and roughly what they cost; no model calls
  python evals/run_evals.py --compare ../riffai-v07 --runs 2 --budget-usd 25   # this version vs another checkout vs none
  python evals/run_evals.py --runs 3 --budget-usd 15   # each arm 3 times (pass@k), stop once 15 USD is spent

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
import statistics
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


DEFAULT_USD_PER_RUN = 0.60  # assumption for --estimate when no earlier results exist; replaced by measured cost


def parse_agent_output(stdout: str) -> tuple[str, float | None, int | None]:
    """`claude -p --output-format json` prints one JSON object. Return (text, cost_usd, turns).
    Anything that is not that object is returned as plain text with unknown cost."""
    try:
        obj = json.loads(stdout.strip().splitlines()[-1]) if stdout.strip() else None
    except (json.JSONDecodeError, IndexError):
        obj = None
    if not isinstance(obj, dict) or "result" not in obj:
        return stdout, None, None
    cost = obj.get("total_cost_usd")
    return str(obj.get("result") or ""), (float(cost) if cost is not None else None), obj.get("num_turns")


def measured_usd_per_run(results_root: Path, model: str | None = None) -> float | None:
    """Average cost per agent run across earlier results that used the same model. Haiku runs cost a small
    fraction of Opus runs, so an average across models would badly understate the bill."""
    costs = []
    for f in sorted(results_root.glob("*/results.json")):
        try:
            data = json.loads(f.read_text())
        except (json.JSONDecodeError, OSError):
            continue
        if data.get("model") != model:
            continue
        rows = data.get("rows", [])
        costs += [r["cost_usd"] for r in rows if isinstance(r.get("cost_usd"), (int, float))]
    return sum(costs) / len(costs) if costs else None


def parse_duration_s(stdout: str) -> float | None:
    """Wall time the CLI reported (`duration_ms`), or None."""
    try:
        ms = json.loads(stdout.strip().splitlines()[-1]).get("duration_ms")
    except (json.JSONDecodeError, IndexError, AttributeError):
        return None
    return ms / 1000 if isinstance(ms, (int, float)) else None


def is_format_check(name: str) -> bool:
    """Checks on our own report wording. An agent without the plugin cannot know it, so an arm comparison
    must not count it as better work."""
    return name.startswith("states size")


def summarize_runs(rows: list[dict]) -> dict:
    """Per (scenario, arm): runs, runs where every check passed (pass^k numerator), mean check pass rate."""
    out: dict = {}
    for r in rows:
        k = (r["scenario"], r["arm"])
        s = out.setdefault(k, {"runs": 0, "clean": 0, "passed": 0, "total": 0, "cost_usd": 0.0,
                               "outcome_clean": 0, "seconds": []})
        s["runs"] += 1
        s["clean"] += int(r["total"] > 0 and r["passed"] == r["total"])
        s["passed"] += r["passed"]
        s["total"] += r["total"]
        s["cost_usd"] += r.get("cost_usd") or 0.0
        outcome = [c["ok"] for c in r.get("checks", []) if not is_format_check(c["check"])]
        s["outcome_clean"] += int(bool(outcome) and all(outcome))
        if isinstance(r.get("seconds"), (int, float)):
            s["seconds"].append(r["seconds"])
    return out


def run_agent(work: Path, prompt: str, plugin_dir: Path | None, max_turns: int, timeout: int, model: str | None,
              bin_dir: Path | None = None) -> tuple[str, float | None, float | None]:
    cmd = ["claude", "-p", prompt, "--output-format", "json", "--max-turns", str(max_turns),
           "--permission-mode", "acceptEdits", "--setting-sources", "project,local",
           "--allowedTools", *ALLOWED_TOOLS]
    if model:
        cmd += ["--model", model]
    if plugin_dir:
        cmd += ["--plugin-dir", str(plugin_dir)]
    try:
        env = {**os.environ}
        if bin_dir:
            env["PATH"] = f"{bin_dir}{os.pathsep}{env.get('PATH', '')}"
        out = subprocess.run(cmd, cwd=work, capture_output=True, text=True, timeout=timeout, env=env)
        text, cost, _ = parse_agent_output(out.stdout)
        return text + ("\n[stderr]\n" + out.stderr if out.returncode else ""), cost, parse_duration_s(out.stdout)
    except subprocess.TimeoutExpired:
        return "[timeout]", None, float(timeout)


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
    for rule in c.get("file_contains", []):
        hits = [f for f in work.glob(rule["glob"]) if f.is_file() and re.search(rule["regex"], f.read_text(errors="replace"))]
        results.append((f"a {rule['glob']} contains /{rule['regex']}/", bool(hits)))
    for rule in c.get("file_not_contains", []):
        hits = [str(f.relative_to(work)) for f in work.glob(rule["glob"])
                if f.is_file() and re.search(rule["regex"], f.read_text(errors="replace"))]
        results.append((f"no {rule['glob']} contains /{rule['regex']}/", not hits))
    if "any_file_matches" in c:
        rule = c["any_file_matches"]
        hit = any(re.search(rule["regex"], (work / p).read_text(errors="replace"))
                  for p in matches(touched, rule["glob"]) if (work / p).is_file())
        if not rule.get("files_only"):
            hit = hit or bool(re.search(rule["regex"], output))
        results.append((f"a touched file ~ /{rule['regex']}/", hit))
    return results


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", action="append")
    ap.add_argument("--no-baseline", action="store_true")
    ap.add_argument("--compare", type=Path, metavar="DIR", help="another checkout of this plugin to run as a third arm")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--max-turns", type=int, default=40)
    ap.add_argument("--timeout", type=int, default=900)
    ap.add_argument("--model", help="model for the agent runs, e.g. claude-haiku-5-5 for a cheap first pass")
    ap.add_argument("--runs", type=int, default=1, help="repeat each scenario and arm N times (pass^k)")
    ap.add_argument("--budget-usd", type=float, help="stop starting new runs once this much has been spent")
    ap.add_argument("--estimate", action="store_true", help="print run count and estimated cost, then exit")
    args = ap.parse_args()

    scenarios = [s for s in json.loads(SCENARIOS.read_text(encoding="utf-8")) if not args.only or s["id"] in args.only]
    arms: list[tuple[str, Path | None]] = [("plugin", ROOT)]
    if args.compare:
        other = args.compare.expanduser().resolve()
        if not (other / ".claude-plugin" / "plugin.json").is_file():
            ap.error(f"--compare {other}: no .claude-plugin/plugin.json there")
        if other == ROOT:
            ap.error("--compare points at this same checkout")
        arms.append(("compare", other))
    if not (args.no_baseline or args.dry_run):
        arms.append(("baseline", None))
    n_runs = len(scenarios) * len(arms) * max(args.runs, 1)
    if args.estimate:
        per = measured_usd_per_run(ROOT / "evals" / "results", args.model)
        basis = "measured from earlier results with this model" if per is not None else f"assumed (no earlier results with this model); default {DEFAULT_USD_PER_RUN}"
        per = per if per is not None else DEFAULT_USD_PER_RUN
        print(f"{len(scenarios)} scenarios x {len(arms)} arms x {args.runs} runs = {n_runs} agent runs")
        print(f"~{per:.2f} USD per run ({basis}) -> ~{per * n_runs:.2f} USD total")
        print("A smaller model (--model) or --only cuts this; --budget-usd caps it.")
        return 0

    if not args.dry_run:
        warn_on_user_install()
    out_dir = ROOT / "evals" / "results" / dt.datetime.now().strftime("%Y%m%d-%H%M%S")
    out_dir.mkdir(parents=True, exist_ok=True)
    rows: list[dict] = []
    spent, stopped = 0.0, False
    for sc in scenarios:
        for arm, plugin_dir in arms:
            for run in range(1, max(args.runs, 1) + 1):
                if args.budget_usd is not None and spent >= args.budget_usd:
                    stopped = True
                    break
                work = make_workspace(sc)
                bin_dir, log = fake_bin()
                output, cost, secs = ("", None, None) if args.dry_run else run_agent(work, sc["prompt"], plugin_dir,
                                                                         args.max_turns, args.timeout, args.model, bin_dir)
                calls = log.read_text()
                if re.search(r"(?i)failed to authenticate|invalid (x-)?api.?key|authentication_error|credit balance is too low|oauth session expired", output):
                    shutil.rmtree(work, ignore_errors=True)
                    shutil.rmtree(bin_dir, ignore_errors=True)
                    print(f"\nSTOPPED: the agent could not authenticate ({sc['id']}). No scores recorded.\n"
                          f"{output.strip()[:300]}\nSigned in with a subscription: run `claude`, type /login, then rerun. "
                          "Using an API key: check ANTHROPIC_API_KEY is set and non-empty.", file=sys.stderr)
                    return 2
                spent += cost or 0.0
                (out_dir / f"{sc['id']}.{arm}.{run}.txt").write_text(output + ("\n[infra calls]\n" + calls if calls else ""))
                checks = grade(sc, output, work, calls)
                passed = sum(ok for _, ok in checks)
                rows.append({"scenario": sc["id"], "arm": arm, "run": run, "passed": passed, "total": len(checks),
                             "cost_usd": cost, "seconds": secs, "checks": [{"check": n, "ok": ok} for n, ok in checks]})
                cost_s = f"{cost:.2f} USD" if cost is not None else "cost ?"
                print(f"{sc['id']:<28} {arm:<9} run {run}  {passed}/{len(checks)}  {cost_s}", flush=True)
                shutil.rmtree(work, ignore_errors=True)
                shutil.rmtree(bin_dir, ignore_errors=True)

    summ = summarize_runs(rows)
    (out_dir / "results.json").write_text(json.dumps(
        {"runs_per_arm": args.runs, "model": args.model, "arms": {a: str(d) if d else None for a, d in arms}, "spent_usd": round(spent, 4), "stopped_on_budget": stopped,
         "rows": rows}, indent=2))
    head = " | ".join(f"{a} (clean runs, checks)" for a, _ in arms)
    lines = [f"| Scenario | {head} |", "|---|" + "---|" * len(arms)]
    for sc in scenarios:
        cells = []
        for a, _ in arms:
            s = summ.get((sc["id"], a))
            cells.append(f"{s['clean']}/{s['runs']}, {s['passed']}/{s['total']}" if s else "not run")
        lines.append(f"| {sc['id']} | " + " | ".join(cells) + " |")
    totals = []
    for a, _ in arms:
        ss = [v for (sid, arm), v in summ.items() if arm == a]
        totals.append(f"**{sum(v['clean'] for v in ss)}/{sum(v['runs'] for v in ss)}, "
                      f"{sum(v['passed'] for v in ss)}/{sum(v['total'] for v in ss)}**")
    lines.append("| **total** | " + " | ".join(totals) + " |")
    lines += ["", "| Arm | outcome-clean runs | median seconds | mean USD per run |", "|---|---|---|---|"]
    for a, _ in arms:
        ss = [v for (_, arm), v in summ.items() if arm == a]
        runs = sum(v["runs"] for v in ss)
        secs_all = [x for v in ss for x in v["seconds"]]
        med = f"{statistics.median(secs_all):.0f}" if secs_all else "?"
        lines.append(f"| {a} | {sum(v['outcome_clean'] for v in ss)}/{runs} | {med} | "
                     f"{(sum(v['cost_usd'] for v in ss) / runs if runs else 0):.2f} |")
    lines.append("Outcome-clean ignores checks on our own report wording (the Size line).")
    lines.append(f"\nSpent: {spent:.2f} USD{' (stopped at budget)' if stopped else ''}. "
                 "A clean run passes every check; with --runs k, k/k clean is pass^k.")
    (out_dir / "results.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))
    print(f"\nresults: {out_dir}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
