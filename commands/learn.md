---
description: Turn one solved problem into its cheapest durable form (test, lint rule, CLAUDE.md rule, or lesson file), or refresh old lessons
argument-hint: <what happened, or "refresh [area]">
---

Use the `riffai-dev-learn` skill for: $ARGUMENTS

Apply the durable bar first; if it fails, write nothing and say why. Otherwise climb test → lint/CI check → CLAUDE.md rule → lesson file only as far as needed, validate the form (show it catches the old mistake), check for an existing lesson to merge with, and commit as `chore(learn): <rule>`. If the argument starts with "refresh", run refresh mode instead.
