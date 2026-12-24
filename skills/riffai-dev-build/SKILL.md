---
name: riffai-dev-build
description: BUILD stage of RIFFAI's dev system - implement an approved spec one task at a time, test first, small commits that name only the task's files; debug systematically; run L work as a resumable autonomous agent loop (features.json, progress log, run id, stop conditions); parallelize only independent tasks in separate worktrees.
---
# BUILD

Part of `riffai-dev`. In: an approved spec (or a one-line plan for S). Out: working code on a feature branch, each task
proven. Choose your own method; the points below are what the owner and the next session rely on.

## Before the first task

Know the state: git status and log, `tasks.md` or `harness/progress.md`, and that the app starts. Task T0 (access
preflight) comes before any other task, because missing IAM found mid-run has cost whole rounds.
`scripts/check_tasks.py <tasks.md>` must print `ok`. The spec is frozen during a run; if it is wrong, stop and say so.

## Each task

- New behaviour has a test that would fail without it. Where no useful automated test exists (styling, infra, a one-off
  script), name the proof that replaces it. A test that only asserts the code exists is not a proof.
- A task is ticked only with proof from this session. Count the tests that ran: 0 ran, or the new test was skipped, is
  not a pass (`scripts/count_tests.py --min <n>` checks this). Proof that can only run locally is marked `local`.
- A subagent's "it passed" is a claim: check the diff and the proof before ticking.
- One commit per task with only its files: `<type>(<scope>): <what> [T3]`. Never sweep up changes you did not make.
  Join proof and commit with `&&`, so a failed test cannot be followed by a commit. Push the feature branch after each task.
- M/L: one line per finished task in `progress.md` (time, task, result, cost), plus `STOP` and `CAUGHT` events.

**How much to test:** run the tests for what you changed, once, and the full suite once at the end, after simplifying.
Do not re-run passing tests. Check as much as you need for a migration, data deletion, money, auth, or a bug that is
hard to reproduce.

## RIFFAI code rules

- Geo: explicit CRS on every layer; store EPSG:4326, measure in UTM; handle nodata, scale and offset; unit-test geo
  functions on small synthetic inputs.
- Pipelines: idempotent, write to temp then swap, log row counts, fail loudly on empty output.
- A rule two components enforce has one source, or a contract test feeding both the same inputs. Copies drift: that
  caused three escaped defects on our first platform.
- Config in env or YAML, no hard-coded project IDs. New dependency: reason in the commit message. Never commit data,
  notebook outputs, `.env` or client AOIs.
- Speed or cost work follows `references/perf.md`: old and new give the same output on the same inputs, timed at the
  same size. No `PERF` line, no speed claim.

## When stuck

Fix root causes and keep a regression test. After three failed attempts on the same bug, stop and report what you tried,
what you saw and your best hypothesis.

## Simplify before review

Read the whole diff once and delete what this change added and nothing needs: uncalled code, one-value flags, single-use
abstractions, debug prints, tests that only assert existence. No need to ask, it is part of the task. Keep tests that
cover acceptance criteria. Then run the full suite, commit, report `SIMPLIFY removed=<lines> files=<n>` and go to
`riffai-dev-review`.

## Long L runs and parallel work

- A run that spans sessions uses `harness/` from `references/harness.md` (feature list, progress log, `run_id`, budget,
  stop file), so a new session resumes instead of re-planning. It runs in a cloud sandbox with DEV credentials only.
- Stop and write `harness/STOP.md` when the same feature fails 3 times, a human gate is next, the budget is reached, or
  the spec contradicts itself.
- Parallelise only tasks with disjoint files, each in its own `git worktree`. Whoever merges reruns the full suite.
