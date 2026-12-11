---
description: Bootstrap a new project from the stack (GitLab repo, runner account, labelled bucket, budget, CLAUDE.md); dry run first
argument-hint: <project-name> [budget]
---

Use the `riffai-dev-env` skill. Run `scripts/new_project.py $ARGUMENTS` (dry run) and show the owner the commands
and the CLAUDE.md draft. They create billable resources: wait for the owner's yes, then run it again with `--apply`
and `--claude-md <repo>/CLAUDE.md`. Report what was created and run `scripts/env_check.py --fresh`.
