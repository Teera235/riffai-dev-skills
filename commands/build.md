---
description: Implement the next task(s) of an approved spec test-first, one task at a time, with scoped commits and fresh proof
argument-hint: <path to tasks.md or spec, or task id>
---

Use the `riffai-dev-build` skill for: $ARGUMENTS

Start with the session-start routine (git status, log, tasks, smoke check). Do one task at a time: red, green, prove, commit only that task's files, tick it. Stop and report if the same failure survives three attempts. When all tasks are ticked and the full suite is green, hand off to `/riffai-dev:review`.
