---
description: Run an approved L spec as a resumable autonomous build loop until done, a human gate, the budget, or a repeated failure
argument-hint: <path to approved spec folder>
---

Use the `riffai-dev-build` skill in loop mode for the approved spec at: $ARGUMENTS

1. Confirm the spec is approved (both L gates). If not, stop and say which gate is missing.
2. If `harness/` exists with a run_id for this spec, resume it. Otherwise create it from `references/harness.md`: features.json from the ACs, progress.md with a run_id, init.sh, budget.md (ask for the budget if none is set).
3. Work one feature per iteration: fresh read of progress, smoke check, test first, prove, scoped commit, append progress.
4. After every 3 features, dispatch `riffai-compliance-reviewer` on the accumulated diff.
5. Stop with harness/STOP.md on: same feature failing 3 times, a human gate next, budget reached, or a spec contradiction. Stop with harness/DONE.md when all features pass, then run `/riffai-dev:review`.
Never deploy to production or merge to main from autopilot.
