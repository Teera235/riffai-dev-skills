# Agent loop harness

## harness/features.json
```json
[
  {"id": "AC-1", "description": "Upload plot boundary GeoJSON and see it on the map",
   "steps": ["POST /plots with sample.geojson", "GET /plots/{id} returns polygon in EPSG:4326", "Map page shows the plot"],
   "passes": false}
]
```

## harness/progress.md (header)
```markdown
run_id: 2026-12-05-plot-ndvi-api
spec: docs/specs/plot-ndvi/
started: 2026-12-05
---
2026-12-05 | AC-1 | add POST /plots | pytest tests/test_plots.py: 6 passed | next AC-2
2026-12-05 | STOP | reason=gate | spec v2 needs approval | unblock=owner approves docs/specs/plot-ndvi/spec.md
```
Event lines (`CAUGHT`, `STOP`, `RESUME`) go in the same file; format in `riffai-dev/references/event-log.md`.
The proof column always carries the number of tests that ran. "tests pass" with no count is not a proof line.

## harness/budget.md
```markdown
Max iterations: 30
Cost cap: <x> (cloud + API)
Environment: DEV only; no production credentials
Human gates: merge to main, prod deploy, prod migration, paid resources
```

## harness/init.sh
```bash
#!/usr/bin/env bash
set -euo pipefail
docker compose up -d db redis
uvicorn app.main:app --port 8000 &   # adjust to the project
sleep 3
curl -fsS localhost:8000/health
pytest -q tests/smoke
```

## harness/PROMPT.md
```markdown
You are one iteration of the build loop for <PROJECT>. You have no memory of earlier iterations.

Orient
1. Read the run_id and the last 30 lines of harness/progress.md, `git log --oneline -10`, harness/features.json, CLAUDE.md.
2. Run ./harness/init.sh. If it fails, fixing it is your only task this iteration.

Work
3. Choose ONE feature with "passes": false (first in file order).
4. Write a failing test from its steps, implement, make it pass. Follow CLAUDE.md rules
   (English only, no secrets, no client data).
5. Verify the feature end to end exactly as its steps say. Record the commands and what you saw.

Close
6. Set "passes": true only with that evidence. Never edit or delete other entries.
7. Commit only the files this feature touched: git add <files>; git commit -m "feat(<scope>): <summary> [<feature id>]".
8. Append to harness/progress.md: date | feature | change | evidence | next.
9. If something surprised you or cost an iteration, add one line under "Lesson candidates" in
   harness/progress.md. Do not edit CLAUDE.md; candidates go through riffai-dev-learn after the run.

Stop
- All features pass → write harness/DONE.md (summary) and stop.
- Same feature failed in the last 3 iterations, a human gate is next, the budget is reached,
  or the spec contradicts itself → write harness/STOP.md (reason, what you tried, what you saw) and stop.
```

## harness/run.sh
```bash
#!/usr/bin/env bash
# Runs the loop in a cloud sandbox with DEV-only credentials.
# Assumes: Claude Code CLI installed and authenticated; the riffai-dev plugin installed (guard hook active).
# Headless runs cannot answer permission prompts, so tools are pre-approved here and pushes are denied:
# the loop commits locally; a human pushes and opens the MR.
set -euo pipefail
MAX=${MAX:-30}                    # iterations
MAX_FAILS=${MAX_FAILS:-3}         # consecutive CLI errors before giving up
# One tool rule per array item (rules contain spaces). Edit to match this project's commands.
ALLOWED=(Read Edit Write Glob Grep Agent Task "Bash(git status:*)" "Bash(git diff:*)" "Bash(git log:*)"
         "Bash(git add:*)" "Bash(git commit:*)" "Bash(./harness/init.sh)" "Bash(pytest:*)"
         "Bash(python:*)" "Bash(python3:*)" "Bash(npm:*)" "Bash(npx:*)" "Bash(curl:*)")
fails=0
for i in $(seq 1 "$MAX"); do
  [[ -f harness/STOP.md || -f harness/DONE.md ]] && break
  echo "== iteration $i =="
  if claude -p "$(cat harness/PROMPT.md)" --max-turns 80 \
       --permission-mode acceptEdits --allowedTools "${ALLOWED[@]}" \
       --disallowedTools "Bash(git push:*)"; then
    fails=0
  else
    fails=$((fails + 1))
    echo "iteration $i failed ($fails/$MAX_FAILS)"
    if (( fails >= MAX_FAILS )); then
      printf '# STOP\nreason: claude CLI failed %s times in a row (auth, quota or tool permissions)\n' "$fails" > harness/STOP.md
      break
    fi
  fi
done
```
Edit the `ALLOWED` array to the project's real test and build commands. Anything not listed is refused in headless mode, and the agent records the refusal in progress.md; check it after the first iteration rather than after thirty.

## OpenCode
`opencode/install.sh` in this repo installs an `autopilot` agent (push, deploy, cloud spend, deletes and secret reads
are denied, not asked, because nobody is there to answer) and `~/.config/opencode/riffai/run.sh`, which loops
`opencode run --agent autopilot` and prints `opencode stats` every iteration. Copy it to `harness/run.sh`; the owner
starts it with `oc-loop` in a separate terminal. A denied command is a human gate: the agent writes harness/STOP.md.

## Billing note
Promotional API credit (e.g. a Team plan's monthly API credit) may cover the API and Agent SDK but not interactive
Claude Code. Headless `claude -p` runs drew from it in practice; interactive sessions failed with "credit balance
too low". Check the credit's "Applies to" list in the Console before planning a long run.
