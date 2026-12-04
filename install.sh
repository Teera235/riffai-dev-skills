#!/usr/bin/env bash
# Install riffai-dev skills.
#   ./install.sh            -> ~/.claude/skills (all projects)
#   ./install.sh --project  -> ./.claude/skills in the current directory (commit it for your team)
#   ./install.sh --package  -> dist/*.skill zips for uploading to the Claude app
set -euo pipefail

SRC="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/skills"
SKILLS=(riffai-dev riffai-dev-spec riffai-dev-build riffai-dev-review riffai-dev-ship)

case "${1:-}" in
  --project) DEST="$PWD/.claude/skills" ;;
  --package)
    OUT="$(dirname "$SRC")/dist"
    mkdir -p "$OUT"
    for s in "${SKILLS[@]}"; do
      (cd "$SRC" && rm -f "$OUT/$s.skill" && zip -qr "$OUT/$s.skill" "$s")
      echo "packaged dist/$s.skill"
    done
    exit 0 ;;
  ""|--global) DEST="$HOME/.claude/skills" ;;
  *) echo "usage: $0 [--global|--project|--package]" >&2; exit 2 ;;
esac

mkdir -p "$DEST"
for s in "${SKILLS[@]}"; do
  rm -rf "${DEST:?}/$s"
  cp -R "$SRC/$s" "$DEST/$s"
  echo "installed $s -> $DEST/$s"
done
echo "done. start a task with: use riffai-dev to <what you want built>"
