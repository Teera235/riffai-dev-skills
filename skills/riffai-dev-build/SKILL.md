---
name: riffai-dev-build
description: BUILD stage of RIFFAI's dev system - implement an approved spec one task at a time, test first, small commits that name only the task's files; debug systematically; run L work as a resumable autonomous agent loop (features.json, progress log, run id, stop conditions); parallelize only independent tasks in separate worktrees.
---

# BUILD

Part of `riffai-dev`. Input: approved spec/tasks (or a one-line plan for S). Output: working code on a feature branch, every task proven.

## 1. Session start (every time, including after a context reset or compaction)

1. `git status`, `git log --oneline -10`, read `tasks.md` (or `harness/progress.md`).
2. Run the start + smoke check (CLAUDE.md or `harness/init.sh`). Broken → fixing it is the first task.
3. Pick the next unchecked task. Exactly one. If T0 (preflight) is unchecked, it goes first and no other task
   starts until it is ticked. `scripts/check_tasks.py <tasks.md>` must print `ok` (it fails on tasks ticked before T0
   and on ticked tasks whose note says the proof was not run; use `[~]` for code done, proof pending).
4. Every M/L task keeps a `progress.md` next to its spec (or `harness/progress.md`): one line per finished task (time,
   task, result, cost so far) plus the event lines (`STOP`, `CAUGHT`). It is how the owner and the next session
   follow the work, and where cost and stop reasons are read from.
5. The spec is frozen during a run. Changes arrive as the next instruction (`--continue "..."`), then re-read.

## 2. Task loop

1. **Red**: write the failing test from the acceptance criterion; run it; see it fail for the right reason.
   No sensible automated test (pure styling, infra or config, a one-off script)? Say so in one line, name the
   proof that replaces it (screenshot at 375 px, `terraform plan` output, a dry run), and never write a test that only asserts the code exists.
2. **Green**: smallest change that passes, following existing patterns.
3. **Prove**: run the task's proof command and the related suite. Read the output, check the exit code, and
   A proof that cannot run in CI (no runner, browser tests not in the pipeline) may run locally: paste the command
   and its output into the task note, marked `local`. **Count the tests that ran**: an exit code of 0 after 0 tests is not proof. Skipped, deselected or uncollected
   tests did not run. The task's own new tests must be among those that ran (`pytest -rs` lists skip reasons).
   Unsure? Pipe the output to `scripts/count_tests.py --min <tests this task added>`; exit 1 means not a pass,
   exit 2 means the runner gave no summary, so re-run verbosely. Log the count, e.g. `pytest tests/test_area.py: 4 passed`.
4. **Size check**: `git diff --stat`. Past the task's size (S: ~3 files / ~150 lines, or any schema, API, dependency
   or infra file) → stop and re-size (riffai-dev §1) before committing.
5. **Commit** one task, only its files (several tasks or a redesign in one commit cannot be reviewed or reverted;
   past ~400 changed lines, say why in the commit message): `git add <files>` then `git commit -m "<type>(<scope>): <what> [T3]"`. Never `git add -A` / bare `git commit` over a dirty tree you didn't create.
6. Tick the task; log anything surprising (it may become a lesson) and any `CAUGHT`/`STOP` event (`riffai-dev/references/event-log.md`).

## 3. Iron law

```
NO TICKED TASK WITHOUT FRESH PROOF FROM THIS SESSION
```

| Thought | Reality |
|---|---|
| "Should work" / "probably fine" | Run it. Those words mean you haven't. |
| "Test is hard to write, skip it" | Hard to test = hard to use. Simplify the design. |
| "I'll clean up later" | Later never comes; clean before commit. |
| "Subagent said it passed" | Check the diff and rerun the proof yourself. |
| "Exit 0, tests pass" | How many ran? 0 ran, or the new test was skipped, is not a pass. |
| "Just one more change before testing" | One change, one check. |

## 4. Code rules

- English only; type hints / TS strict; config in env or YAML; no hard-coded project IDs, keys or paths.
- Geo: explicit CRS on every layer; store EPSG:4326, measure in UTM; document nodata, scale, offset; unit-test geo functions on tiny synthetic inputs.
- Pipelines idempotent; write to temp then swap; log row counts; fail loudly on empty output.
- One source of truth for a rule two components enforce (a cost cap, a time limit, a CLI contract): import or call
  the owner's function, or add a contract test that feeds both the same inputs. Two copies drift (first platform:
  three escaped defects, one per copy).
- New dependency → reason in the commit message. Never commit data, notebook outputs, `.env`, client AOIs.
- Speed or cost work (faster, cheaper, less memory): follow `references/perf.md`. Measure first, cut work before
  speeding it up, prove the output is unchanged by running old and new on the same inputs, benchmark ≥5 runs.
  Time old and new on the same input size; if the old code is too slow at full size, time both at a size where it
  finishes, and mark any full-size figure for the old code as an estimate.
  M/L: commit the old-vs-new test under `tests/` (old code kept as `_reference`). S: the comparison may stay
  outside the repo, but the report names the cases and the result. Report
  `PERF before=<median> after=<median> runs=<n> diff_test=pass n=<cases> tol=<exact|1e-6>`; no PERF line, no speed claim.

## 5. Debugging protocol

1. Reproduce with the smallest input; capture it as a failing test.
2. Read the whole error and logs; check recent changes (`git log -p`, `git bisect` if the window is unclear).
3. One hypothesis, one change, observe.
4. Fix the root cause; keep the regression test.
5. Three failed attempts on the same bug → stop; write what you tried, what you saw, and your best hypothesis; escalate.

## 6. L tasks: resumable agent loop

Set up `harness/` once (templates: `references/harness.md`): `features.json` (ACs, `passes:false`; agents only flip `passes`), `progress.md` (append-only), `init.sh`, `PROMPT.md`, `budget.md`, `run.sh`, and a `run_id` (`<date>-<feature>`) written at the top of `progress.md`.

- Each iteration: fresh context, ONE feature, proof, commit, log, exit.
- **Resume**: a new session reads `run_id` + last progress lines and continues; it never redoes a feature marked passing, never re-plans, never starts a second run for the same feature.
- **Stop** (write `harness/STOP.md` with reason, attempts, evidence): same feature failed 3 iterations · next step hits a human gate · budget reached · spec contradiction that changes behaviour. All pass → `harness/DONE.md`.
- Runs in a cloud sandbox with DEV credentials only.

## 7. Parallel work

Only for tasks with disjoint files and no shared state. Each gets its own `git worktree` and a packet: task text, files it may edit, proof command, done criteria. The orchestrator merges, reruns the full suite, and makes the canonical commits.

## 8. Simplify, then hand off

All tasks ticked + full suite green → one simplify pass over `git diff <base>` before `riffai-dev-review`, so the
reviewer reads less and finds more. "Hand off to review" starts here, not at the review. Remove what this change added and nothing needs: code nothing calls, a flag or
parameter with one value, an abstraction with one user, debug prints, comments that restate the code, tests that only
assert something exists or repeat another test. Delete those in this pass without asking: removing what the change
itself added is part of the task. Keep every test that covers an acceptance criterion. Change no
behaviour: rerun the full suite and count the tests (§2.3). Commit `refactor: simplify [hand-off]`; report
`SIMPLIFY removed=<lines> files=<n>` (`removed=0` is a fine answer). Then `riffai-dev-review`.

## Proof commands fail loudly
Chain proof and commit steps with `&&` (or `set -euo pipefail` in scripts), never `;`: a `;` lets a commit land after a
failed test. Push after every finished task so the remote is never far behind the laptop.
