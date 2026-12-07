#!/usr/bin/env bash
# Install the riffai-dev system for OpenCode (https://opencode.ai) on this machine.
# Generates OpenCode commands and subagents from this repo's commands/ and agents/, copies skills,
# house rules, permission config and launchers. Re-run after `git pull` to update.
set -euo pipefail
REPO="$(cd "$(dirname "$0")/.." && pwd)"
CFG="${OPENCODE_CONFIG_DIR:-$HOME/.config/opencode}"
BIN="${BIN_DIR:-$HOME/.local/bin}"
mkdir -p "$CFG"/{skills,command,agent,riffai} "$BIN"

# Skills: real copies (symlinks are not reliably followed).
for d in "$REPO"/skills/riffai-dev*/; do
  n="$(basename "$d")"; [ -L "$CFG/skills/$n" ] && rm "$CFG/skills/$n"
  rsync -a --delete "$d" "$CFG/skills/$n/"
done

# Commands (/rd-<name>) and read-only subagents, generated from the Claude Code sources.
python3 - "$REPO" "$CFG" <<'PY'
import json, pathlib, re, sys
repo, cfg = map(pathlib.Path, sys.argv[1:])
fix = lambda t: re.sub(r"/riffai-dev:(\w+)", r"/rd-\1", t)
def front(t):
    _, fm, body = t.split("---", 2)
    return fm, body
for f in (repo/"commands").glob("*.md"):
    fm, body = front(f.read_text())
    desc = re.search(r"^description:\s*(.*)$", fm, re.M).group(1).strip().strip('"')
    (cfg/"command"/f"rd-{f.stem}.md").write_text(f"---\ndescription: {json.dumps(desc, ensure_ascii=False)}\n---{fix(body)}")
models = {"riffai-explorer": "anthropic/claude-haiku-5-5"}
for f in (repo/"agents").glob("*.md"):
    fm, body = front(f.read_text())
    desc = re.search(r"^description:\s*(.*)$", fm, re.M).group(1).strip().strip('"')
    m = models.get(f.stem, "anthropic/claude-sonnet-5-5")
    (cfg/"agent"/f"{f.stem}.md").write_text(
        f"---\ndescription: {json.dumps(desc, ensure_ascii=False)}\nmode: subagent\nmodel: {m}\n"
        "tools:\n  write: false\n  edit: false\npermission:\n  edit: deny\n---" + fix(body))
print("commands and agents generated")
PY

cp "$REPO/opencode/autopilot.md" "$CFG/agent/autopilot.md"
cp "$REPO/opencode/run.sh" "$CFG/riffai/run.sh"
cp "$REPO/opencode/AGENTS.md" "$CFG/AGENTS.md"
# Merge model, provider and permission settings into the user's config; keep everything else (MCP servers etc.).
[ -f "$CFG/opencode.json" ] && cp "$CFG/opencode.json" "$CFG/opencode.json.bak.$(date +%Y%m%d%H%M%S)"
python3 - "$REPO/opencode/opencode.json" "$CFG/opencode.json" <<'PY2'
import json, pathlib, sys
src, dst = map(pathlib.Path, sys.argv[1:])
ours = json.loads(src.read_text())
cfg = json.loads(dst.read_text()) if dst.exists() else {}
for k in ("$schema", "model", "small_model", "share", "permission"):
    cfg[k] = ours[k]
cfg.setdefault("provider", {}).setdefault("anthropic", {})
for k, v in ours["provider"]["anthropic"].items():
    if isinstance(v, dict):
        cfg["provider"]["anthropic"].setdefault(k, {}).update(v)
    else:
        cfg["provider"]["anthropic"][k] = v
dst.write_text(json.dumps(cfg, indent=2, ensure_ascii=False) + "\n")
print("opencode.json merged (other settings kept)")
PY2
install -m 755 "$REPO/opencode/oc" "$BIN/oc"
install -m 755 "$REPO/opencode/oc-loop" "$BIN/oc-loop"
echo "Installed. Make sure $BIN is on PATH, then run: oc"
