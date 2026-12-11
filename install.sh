#!/usr/bin/env bash
# Install riffai-dev without the plugin system (the plugin install in README is preferred:
# it adds slash commands, reviewer agents and hooks).
#   bash install.sh            -> skills + agents into ~/.claude (all projects)
#   bash install.sh --project  -> skills + agents into ./.claude and a rule block in ./CLAUDE.md
#   bash install.sh --package  -> dist/*.skill zips for uploading to the Claude app
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SKILLS=(riffai-dev riffai-dev-spec riffai-dev-build riffai-dev-review riffai-dev-ship riffai-dev-learn riffai-dev-env)
MARK="<!-- riffai-dev -->"

case "${1:-}" in
  --project) DEST="$PWD/.claude" ;;
  --package)
    mkdir -p "$ROOT/dist"
    for s in "${SKILLS[@]}"; do
      (cd "$ROOT/skills" && rm -f "$ROOT/dist/$s.skill" && zip -qr "$ROOT/dist/$s.skill" "$s")
      echo "packaged dist/$s.skill"
    done
    exit 0 ;;
  ""|--global) DEST="$HOME/.claude" ;;
  *) echo "usage: $0 [--global|--project|--package]" >&2; exit 2 ;;
esac

mkdir -p "$DEST/skills" "$DEST/agents"
for s in "${SKILLS[@]}"; do
  rm -rf "${DEST:?}/skills/$s"
  cp -R "$ROOT/skills/$s" "$DEST/skills/$s"
  echo "installed skill $s"
done
cp "$ROOT"/agents/*.md "$DEST/agents/"
echo "installed $(ls "$ROOT"/agents/*.md | wc -l | tr -d ' ') reviewer agents"

if [[ "${1:-}" == "--project" ]] && ! grep -qF "$MARK" CLAUDE.md 2>/dev/null; then
  cat >> CLAUDE.md <<RULES

$MARK
## Development system
Every software task goes through the \`riffai-dev\` skill: state \`Size: S|M|L\` first; M/L need an
approved spec before code; no "done" without fresh evidence; independent review for M/L; no merge to
main, prod deploy, prod migration or data deletion without a human yes; turn surprises into a test,
lint rule or \`docs/lessons/\` entry with \`riffai-dev-learn\`.
RULES
  echo "added the riffai-dev rule block to CLAUDE.md"
fi
echo "done. start a task with: use riffai-dev to <what you want built>"
