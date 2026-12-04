---
name: riffai-dev-build
description: BUILD stage of RIFFAI's dev system - implement an approved spec one task at a time with tests first, small commits and a progress log; debug systematically; run long builds as an autonomous agent loop (harness with features.json, progress log, init script, stop conditions); fan out subagents only for independent tasks.
---

# BUILD

Part of `riffai-dev`. Input: approved spec/tasks. Output: working code on a feature branch, each task proven.

## 1. Session start (every time, including after a context reset)

1. `git status`, `git log --oneline -10`, read `tasks.md` (or `harness/progress.md` for loops).
2. Run the project's start + smoke check (from CLAUDE.md or `harness/init.sh`). If it is broken, fixing it is the first task.
3. Pick the next unchecked task. Exactly one.

## 2. Task loop

1. **Test first** for logic: write the failing test from the acceptance criterion, run it, see it fail for the right reason.
2. Implement the smallest change that passes. Follow existing patterns in the repo.
3. Run the task's proof command + the related test suite.
4. Commit: `<type>(<scope>): <what>` (feat, fix, refactor, test, docs, chore) referencing the task ID.
5. Tick the task; note anything surprising in the progress log.

No task is ticked on "should work". Proof is a command that was run and what it showed.

## 3. Code rules

- English only; type hints / TypeScript strict; config via env or YAML; no hard-coded project IDs, keys, or paths.
- Geo code: explicit CRS on every layer; store EPSG:4326, measure in UTM; document nodata and scale/offset; unit test geo functions on small synthetic inputs.
- Pipelines idempotent; write to a temp location then swap; log row counts; fail loudly on empty output.
- No new dependency without a reason in the commit message.
- Never commit data files, notebooks with outputs, `.env`, or client AOIs.

## 4. Debugging protocol

1. Reproduce with the smallest input; write it as a failing test.
2. Read the actual error and logs fully; check what changed recently (`git log -p`, `git bisect` when the regression window is unclear).
3. One hypothesis at a time; change one thing; observe.
4. Fix the root cause, not the symptom; keep the regression test.
5. Three failed fix attempts on the same bug → stop, write what was tried and what was observed, and escalate.

## 5. Long builds: agent loop (L tasks)

Set up `harness/` once (templates in `references/harness.md`):
- `features.json` — every acceptance criterion as `{id, description, steps, passes:false}`. Agents only flip `passes`, never edit or delete entries.
- `progress.md` — append-only: date | task | change | evidence | next.
- `init.sh` — start the app/pipeline + smoke check.
- `PROMPT.md` — the iteration prompt. `budget.md` — max iterations, cost cap, stop conditions.

Each iteration starts with a fresh context, does ONE feature, proves it, commits, logs, exits. The loop runs in a cloud sandbox with dev credentials only.

Stop conditions (write `harness/STOP.md` with the reason): all features pass (`DONE.md` instead) · same feature failed 3 iterations · next step hits a human gate · budget reached · spec contradiction that changes behaviour.

## 6. Parallel subagents

Only for tasks that touch different files and share no state. Each subagent gets: task text, files it may edit, proof command, done criteria. Merge and run the full suite in the main thread. Shared-state work stays sequential.

## 7. Hand-off

All tasks ticked + full suite green → `riffai-dev-review`.
