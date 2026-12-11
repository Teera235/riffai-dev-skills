---
name: riffai-dev-learn
description: LEARN stage of RIFFAI's dev system - turn one solved, verified problem into its cheapest durable form (a test, then a lint rule, then a CLAUDE.md rule, then a lesson file) so the next task cannot repeat it; or refresh old lessons against the current code. Use after a fix that corrected a wrong belief, a defect a review caught, a repeated review finding, or a surprise during shipping; not for work that went as planned.
---

# LEARN

Part of `riffai-dev`. Goal: every task makes the next one easier. A lesson only counts when the next agent will actually hit it.

## 1. Does it qualify? (the durable bar)

Ask: **without a record, would a future engineer working from the current code repeat this mistake or redo substantial investigation?**
- Yes → continue. No → write nothing and say why in one line.
- Must be solved and verified. Effort, diff size or "it was annoying" do not qualify a lesson.
- An existing lesson that is now wrong qualifies: update it instead of adding a new one.
- An escaped defect (`CAUGHT at=escaped` in the event log) always qualifies: ask which gate should have caught it.
- The owner pointing to a tool ("use X", "why not X") always qualifies; its cheapest form is one line in the
  project's `## Toolbox` (or the stack's `[toolbox]`), which the session-start hook shows every time.

One lesson per run. Several lessons → several runs.

## 2. Choose the cheapest form that stops the repeat

Climb only as far as needed:

| Rank | Form | Use when | Example |
|---|---|---|---|
| 1 | **Test** | the mistake is a behaviour a test can catch | regression test: empty tile list returns 422, not 500 |
| 2 | **Lint / CI check** | it is a pattern in code or config | ruff rule, a grep check in CI for `gcloud run deploy` without `--region` |
| 3 | **CLAUDE.md rule** | it changes how every task in this repo is done | "Cloud Run jobs: always set --task-timeout for backfills" |
| 4 | **Lesson file** | context a check cannot hold: why, trade-offs, how it was found | `docs/lessons/2026-12-05-sentinel2-offset.md` |

A rank 1–3 form beats a document because it works without anyone reading it. If you write rank 1–3, add a one-line lesson file only when the *why* would otherwise be lost.

## 3. Lesson file format (`docs/lessons/<YYYY-MM-DD>-<slug>.md`)

```markdown
---
area: <module or domain, e.g. ingest/sentinel2>
tags: [cloud-run, timeout]
applies_when: <the situation in which a future agent must remember this>
enforced_by: <test path | lint rule | CLAUDE.md line | none>
---
# <rule in one line, imperative>
**What happened:** 2–3 lines, with the error or symptom.
**Why:** root cause.
**Do instead:** the rule, concrete.
**Evidence:** commit, MR, or run id.
```
`applies_when` is what the session-start hook and SPEC use to surface it. Write it as the trigger, not the topic.

## 4. Write and validate

1. Write the chosen form; for a test or lint rule, run it and show it fails on the old pattern and passes now.
2. Check for an existing lesson on the same subject (`grep -ril <keyword> docs/lessons`); merge rather than duplicate.
3. Commit: `chore(learn): <rule>`.
4. Report: form chosen, why that rank, where it lives.

## 5. Refresh mode ("refresh lessons", monthly, or when a lesson misled someone)

For each lesson in scope: still true against the current code? still needed (now enforced by a test/lint)? duplicated? Then keep, update, merge, or delete. A wrong lesson is worse than none. Report a table: lesson → action → reason.

## Red flags

| Thought | Reality |
|---|---|
| "I'll note it in the chat summary" | Chat dies with the session. Write the form. |
| "Write a long postmortem" | One rule, cheapest form. Postmortems are for incidents. |
| "Everything we learned today" | One lesson per run, each must pass the bar. |
