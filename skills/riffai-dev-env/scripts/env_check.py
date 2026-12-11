#!/usr/bin/env python3
"""Check this machine against the owner's stack and list the tools a task should reach for first.

    python3 env_check.py [--fresh] [--strict] [--project DIR] [--stack PATH]

Reads the stack file (default ~/.config/riffai-dev/stack.toml; see references/stack.example.toml):
- tools: which required CLIs are missing;
- auth: gcloud account, application-default credentials, gcloud access to the first dev project, glab and gh
  login. Only exit codes are read; no token is printed. Results are cached for 6 hours
  (~/.cache/riffai-dev/env.json) so the session-start hook stays fast; --fresh re-checks;
- toolbox: the stack's [toolbox] entries plus this project's own entry points (Makefile, justfile,
  package.json scripts, pyproject scripts, scripts/, a "## Toolbox" section in CLAUDE.md or AGENTS.md).

Exit 0, or with --strict 1 when a tool or a login is missing.
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

STACK = Path(os.environ.get("RIFFAI_DEV_STACK", Path.home() / ".config/riffai-dev/stack.toml"))
CACHE = Path(os.environ.get("RIFFAI_DEV_CACHE", Path.home() / ".cache/riffai-dev/env.json"))
CACHE_SECONDS = 6 * 3600
TIMEOUT = 6


# ---------- stack file: a small TOML subset (sections, strings, numbers, booleans, string arrays) ----------

def parse_toml(text: str) -> dict:
    data: dict = {}
    section = data
    for raw in text.splitlines():
        line = raw.split(" #", 1)[0].strip() if not raw.strip().startswith("#") else ""
        if not line:
            continue
        m = re.fullmatch(r"\[([A-Za-z0-9_.-]+)\]", line)
        if m:
            section = data
            for part in m.group(1).split("."):
                section = section.setdefault(part, {})
            continue
        if "=" not in line:
            continue
        key, val = (s.strip() for s in line.split("=", 1))
        key = key.strip('"')
        section[key] = _value(val)
    return data


def _value(val: str):
    if val.startswith("[") and val.endswith("]"):
        return [_value(v.strip()) for v in re.findall(r'"[^"]*"|[^,\s][^,]*', val[1:-1]) if v.strip()]
    if len(val) >= 2 and val[0] == val[-1] == '"':
        return val[1:-1]
    if val in ("true", "false"):
        return val == "true"
    try:
        return int(val)
    except ValueError:
        try:
            return float(val)
        except ValueError:
            return val


def load_stack(path: Path = STACK) -> dict:
    try:
        return parse_toml(path.read_text(encoding="utf-8"))
    except OSError:
        return {}


# ---------- checks ----------

def run(cmd: list[str]) -> tuple[int, str]:
    if not shutil.which(cmd[0]):
        return 127, ""
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=TIMEOUT)
        return p.returncode, p.stdout.strip()
    except (subprocess.TimeoutExpired, OSError):
        return 124, ""


def missing_tools(stack: dict) -> list[str]:
    return [t for t in stack.get("tools", {}).get("required", []) if not shutil.which(t)]


def auth_checks(stack: dict) -> list[tuple[str, bool, str]]:
    """(name, ok, detail). Never prints or returns a credential."""
    out = []
    gcp, agent = stack.get("gcp", {}), stack.get("agent", {})
    if gcp:
        rc, acct = run(["gcloud", "auth", "list", "--filter=status:ACTIVE", "--format=value(account)"])
        want = gcp.get("agent_account") if agent.get("runs_on") == "vm" else stack.get("owner", {}).get("work_account")
        ok = rc == 0 and bool(acct) and (not want or acct.splitlines()[0] == want)
        out.append(("gcloud account", ok, (acct.splitlines()[0] if acct else "none") + (f" (want {want})" if want and not ok else "")))
        rc, _ = run(["gcloud", "auth", "application-default", "print-access-token"])
        out.append(("application-default credentials", rc == 0, "" if rc == 0 else "run: gcloud auth application-default login"))
        dev = (gcp.get("dev_projects") or [None])[0]
        if dev:
            rc, _ = run(["gcloud", "projects", "describe", dev, "--format=value(projectId)"])
            out.append((f"gcloud access to {dev}", rc == 0, ""))
    gl = stack.get("gitlab", {})
    if gl.get("host"):
        rc, _ = run(["glab", "auth", "status", "--hostname", gl["host"]])
        out.append((f"glab login {gl['host']}", rc == 0, "" if rc == 0 else f"run: glab auth login --hostname {gl['host']}"))
    if stack.get("github", {}).get("check", False):
        rc, _ = run(["gh", "auth", "status"])
        out.append(("gh login", rc == 0, ""))
    return out


def cached_auth(stack: dict, fresh: bool) -> list[tuple[str, bool, str]]:
    key = json.dumps(stack, sort_keys=True, default=str)
    if not fresh:
        try:
            c = json.loads(CACHE.read_text())
            if c.get("key") == key and time.time() - c.get("at", 0) < CACHE_SECONDS:
                return [tuple(x) for x in c["auth"]]
        except (OSError, ValueError, KeyError):
            pass
    res = auth_checks(stack)
    try:
        CACHE.parent.mkdir(parents=True, exist_ok=True)
        CACHE.write_text(json.dumps({"key": key, "at": time.time(), "auth": res}))
    except OSError:
        pass
    return res


# ---------- toolbox ----------

def project_tools(project: Path) -> list[str]:
    tools: list[str] = []
    mk = project / "Makefile"
    if mk.is_file():
        targets = [t for t in re.findall(r"^([A-Za-z0-9][\w.-]*)\s*:(?!=)", mk.read_text(errors="replace"), re.M)
                   if not t.startswith(".")]
        if targets:
            tools.append("make " + " | ".join(dict.fromkeys(targets[:12])))
    jf = project / "justfile"
    if jf.is_file():
        recipes = re.findall(r"^([A-Za-z][\w-]*)\s*(?:[^:\n]*)?:", jf.read_text(errors="replace"), re.M)
        if recipes:
            tools.append("just " + " | ".join(dict.fromkeys(recipes[:12])))
    pj = project / "package.json"
    if pj.is_file():
        try:
            scripts = json.loads(pj.read_text()).get("scripts", {})
            if scripts:
                tools.append("npm run " + " | ".join(list(scripts)[:12]))
        except ValueError:
            pass
    pp = project / "pyproject.toml"
    if pp.is_file():
        data = parse_toml(pp.read_text(errors="replace"))
        names = list(data.get("project", {}).get("scripts", {})) + list(data.get("tool", {}).get("poe", {}).get("tasks", {}))
        if names:
            tools.append("pyproject scripts: " + ", ".join(names[:12]))
    for d in ("scripts", "bin", "tools"):
        folder = project / d
        if folder.is_dir():
            files = sorted(p.name for p in folder.iterdir() if p.is_file() and not p.name.startswith("."))
            if files:
                tools.append(f"{d}/: " + ", ".join(files[:15]) + (" ..." if len(files) > 15 else ""))
    for doc in ("CLAUDE.md", "AGENTS.md"):
        path = project / doc
        if path.is_file():
            m = re.search(r"^## Toolbox\s*\n(.*?)(?=^## |\Z)", path.read_text(errors="replace"), re.M | re.S)
            if m:
                tools += [ln.strip().lstrip("-* ").strip() for ln in m.group(1).splitlines() if ln.strip().startswith(("-", "*"))]
    return tools


def report(stack: dict, project: Path, fresh: bool = False) -> tuple[list[str], bool]:
    lines, ok = [], True
    if not stack:
        return [f"No stack file at {STACK}. Run /rd-setup once to record GCP, GitLab, tools and the agent identity."], False
    agent, gcp, gl = stack.get("agent", {}), stack.get("gcp", {}), stack.get("gitlab", {})
    lines.append("stack: runs on " + agent.get("runs_on", "?")
                 + (f" · GCP dev {', '.join(gcp.get('dev_projects', []))} ({gcp.get('default_region', '?')})" if gcp else "")
                 + (f" · GitLab {gl.get('host')}/{gl.get('group', '')}" if gl else "")
                 + (f" · heavy work: {agent['heavy_compute']}" if agent.get("heavy_compute") else ""))
    miss = missing_tools(stack)
    if miss:
        ok = False
        lines.append("MISSING tools: " + ", ".join(miss))
    bad = [(n, d) for n, good, d in cached_auth(stack, fresh) if not good]
    if bad:
        ok = False
        lines += [f"NOT LOGGED IN / NO ACCESS: {n}" + (f" ({d})" if d else "") for n, d in bad]
    box = [f"{k}: {v}" for k, v in stack.get("toolbox", {}).items()]
    here = project_tools(project)
    if box or here:
        lines.append("toolbox (use these before writing your own):")
        lines += [f"- {t}" for t in box + here]
    return lines, ok


def main(argv: list[str]) -> int:
    fresh, strict = "--fresh" in argv, "--strict" in argv
    project = Path(argv[argv.index("--project") + 1]) if "--project" in argv else Path.cwd()
    stack = load_stack(Path(argv[argv.index("--stack") + 1])) if "--stack" in argv else load_stack()
    lines, ok = report(stack, project, fresh)
    print("\n".join(lines))
    return 1 if strict and not ok else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
