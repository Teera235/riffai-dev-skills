# Changelog

## 0.2.0 — 2026-12-05
- Ships as a Claude Code plugin: `.claude-plugin/` manifest and marketplace, install with two commands.
- 7 slash commands: `/riffai-dev:dev`, `spec`, `build`, `review`, `ship`, `learn`, `autopilot`.
- 6 subagents: explorer, spec analyst, compliance, quality, security and data/geo reviewers (read-only).
- Hooks: SessionStart injects the iron laws and the repo's lesson index; PreToolUse guard asks a human
  before pushes to main, force pushes, prod deploys, terraform apply/destroy, destructive SQL and bucket deletes.
- New skill `riffai-dev-learn`: durable bar, cheapest form ladder (test → lint → CLAUDE.md → lesson), refresh mode.
- SPEC: clarify pass, AC IDs, consistency analysis with a traceability table before the gate.
- BUILD: iron law and red flags, scoped commits, resumable runs with run_id, worktrees for parallel tasks.
- REVIEW: size-based reviewer roster, parallel specialist lenses for L tasks, calibration rules.
- Evals: 10 behaviour scenarios on a fixture repo, plugin vs baseline, deterministic grading.
- Tests (structure, hooks, grader) and GitHub Actions CI.

## 0.1.0 — 2026-12-05
- First release: five skills (`riffai-dev`, `riffai-dev-spec`, `riffai-dev-build`, `riffai-dev-review`, `riffai-dev-ship`).
- S/M/L task sizing with 1/2/3 human gates.
- Agent loop harness (features.json, progress.md, init.sh, PROMPT.md, run.sh).
- Two-stage fresh-reviewer review; GitLab DEV → STAGING → PROD flow; lessons + ADR step.
- Figures and `docs/scripts/draw_figures.py` to regenerate them.
