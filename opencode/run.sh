#!/usr/bin/env bash
# OpenCode build loop for riffai-dev autopilot. Copy to harness/run.sh in the project.
# Run from the project root:  ANTHROPIC_API_KEY=... harness/run.sh   (or: oc-loop, see below)
# The `autopilot` agent denies push, deploy, cloud spend and deletes; the loop commits locally only.
set -euo pipefail
MAX=${MAX:-30}                                   # iterations
MAX_FAILS=${MAX_FAILS:-3}                         # consecutive CLI errors before giving up
MODEL=${MODEL:-anthropic/claude-sonnet-5-5}       # build iterations; spec/review use the bigger model
fails=0
for i in $(seq 1 "$MAX"); do
  [[ -f harness/STOP.md || -f harness/DONE.md ]] && break
  echo "== iteration $i ($(date '+%H:%M')) =="
  opencode stats 2>/dev/null | grep -iE "cost|total" | head -3 || true
  if opencode run --agent autopilot --model "$MODEL" "$(cat harness/PROMPT.md)"; then
    fails=0
  else
    fails=$((fails + 1)); echo "iteration $i failed ($fails/$MAX_FAILS)"
    if (( fails >= MAX_FAILS )); then
      printf '# STOP\nreason: opencode run failed %s times in a row (auth, quota or model)\n' "$fails" > harness/STOP.md
      break
    fi
  fi
done
opencode stats 2>/dev/null | tail -20 || true
