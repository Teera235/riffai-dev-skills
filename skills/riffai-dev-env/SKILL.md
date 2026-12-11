---
name: riffai-dev-env
description: ENVIRONMENT layer of RIFFAI's dev system - the owner's stack (GCP, GitLab, tools, agent identity) recorded once per machine and checked at every session start, a toolbox the agent must reach for before writing its own code, autonomy profiles (full auto on an agent VM, fewer prompts on the Mac), and one-command project bootstrap. Use for /rd-setup, when a login or tool is missing, when starting a new project, or when the owner says "use X instead".
---

# ENVIRONMENT

Part of `riffai-dev`. Set up once per machine, not once per project: the owner should never configure GCP or GitLab
for the agent twice.

## 1. The stack file (once per machine)

`~/.config/riffai-dev/stack.toml`, from `references/stack.example.toml`. Names and IDs only: GCP org, billing,
region, dev and prod projects, the agent's account, naming pattern, budget defaults, GitLab host and group, Ops
contact, required tools, toolbox. **No secrets**: credentials stay in gcloud, glab's keyring, the Keychain or Secret
Manager (`riffai-dev/references/secret-intake.md`).

`/rd-setup` writes it: read what the machine already shows (`gcloud config list`, `gcloud projects list`,
`glab auth status`, `which ...`), ask the owner only for what is missing, in one batch, then run
`scripts/env_check.py --fresh --strict` until it is clean. Account and IAM changes it needs are listed for the owner
to approve; never create credentials yourself.

## 2. Every session: check, then use what is there

The session-start hook runs `scripts/env_check.py` (auth results cached 6 h) and shows: the stack line, anything
MISSING or NOT LOGGED IN, and the toolbox (stack entries plus this project's Makefile/just/npm/pyproject scripts,
`scripts/`, and the `## Toolbox` section of CLAUDE.md or AGENTS.md).

- Something missing → fix it or report it before the first task, not when a live run fails.
- Project-specific access still goes in the spec's "Access needed" (dataset X, bucket Y); what the stack already
  covers (GCP login, GitLab push, region, budget pattern) is not repeated there.

## 3. Toolbox before hand-rolling

Before writing more than ~30 lines for a generic job (HTTP calls, retries, parsing, rasters, tables, scraping,
cloud calls) or repeating a manual step, check in this order: the project's own scripts and functions → the
toolbox → installed CLIs and MCP servers → the project's existing dependencies → a well-known library. Put the
choice in the plan: `Tool: <x> — <why>`. Reviewers flag code that re-implements something the toolbox or the repo
already has.

**When the owner says "use X" or "why didn't you use X", that is a lesson**: add one line to the project's
`## Toolbox` (or to the stack's `[toolbox]` if it holds for every project) in the same turn, so the next session sees
it without being told.

## 4. Autonomy profiles

| Machine | Profile | Gates |
|---|---|---|
| Agent VM (`vm/README.md`) | full auto: `profiles/claude-code/vm.settings.json`, `profiles/opencode/vm.json` | denied with a reason (`RIFFAI_DEV_GATE_MODE=deny`); log `STOP reason=gate`, report, the owner approves |
| Owner's Mac | `profiles/claude-code/mac.settings.json`, `profiles/opencode/mac.json` | asked |

Full auto belongs on a machine that holds only repos and the agent's own identity. Why gates are denied rather
than asked there: `references/autonomy.md`.

## 5. New project in one command

`scripts/new_project.py <name>` prints, from the stack, the commands for a GitLab project, a runner service
account, a bucket with the project label, the budget alert, and a CLAUDE.md with Toolbox and Access needed filled
in. It is a dry run; `--apply` runs them after the owner says yes (it creates billable resources).

## Red flags

| Thought | Reality |
|---|---|
| "I'll ask the owner for the GCP project again" | It is in the stack file. Read it. |
| "I'll write a quick HTTP client / parser" | Check the toolbox and the repo first; say which tool you chose. |
| "Gate denied, I'll try another command" | The gate is the owner's decision. Log the STOP and report. |
| "I'll store the token in stack.toml so it works next time" | Credentials never go in a file the agent writes. |
