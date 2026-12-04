---
description: Start any software task through the RIFFAI dev pipeline (size, spec, build, review, ship, learn)
argument-hint: <what you want built or fixed>
---

Use the `riffai-dev` skill for this task: $ARGUMENTS

1. Read CLAUDE.md, matching docs/lessons/ entries and related ADRs. Name the lessons you will apply.
2. State `Size: S|M|L — <reason>` as your first line of output.
3. Follow the path for that size: S goes straight to `riffai-dev-build` with a one-line plan; M and L go to `riffai-dev-spec` and stop at the spec gate.
4. Track the stages as a todo list and report in the `riffai-dev` format.
