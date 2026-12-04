---
description: Prove the change by running it, then run the independent two-stage review with the right reviewer agents for the task size
argument-hint: <base branch or MR, default main>
---

Use the `riffai-dev-review` skill. Base branch or MR: $ARGUMENTS (use main if empty).

1. Write the verification log by running the change for real (UI, API, pipeline, migration, regression test as applicable).
2. Collect the diff with `git diff <base>...HEAD` and the spec's acceptance criteria.
3. Dispatch `riffai-compliance-reviewer`. If stage 1 fails, stop and list what to fix.
4. Dispatch `riffai-quality-reviewer`; for L tasks, also `riffai-security-reviewer` and `riffai-data-reviewer` in parallel.
5. Consolidate findings by severity, verify each against the code, fix BLOCKER/MAJOR, re-verify, and report the verdict.
