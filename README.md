<p align="center">
  <img src="docs/images/hero.png" alt="riffai-dev: SPEC, BUILD, REVIEW, SHIP, LEARN" width="100%">
</p>

<p align="center">
  <a href="LICENSE"><img alt="License: MIT" src="https://img.shields.io/badge/license-MIT-222222?style=flat-square"></a>
  <img alt="Skills: 5" src="https://img.shields.io/badge/skills-5-222222?style=flat-square">
  <img alt="Works with Claude Code" src="https://img.shields.io/badge/works%20with-Claude%20Code-222222?style=flat-square">
  <img alt="Agent Skills format" src="https://img.shields.io/badge/format-Agent%20Skills-222222?style=flat-square">
</p>

<p align="center">
  <b>Five Agent Skills that turn an AI coding agent into a disciplined engineering team.</b><br>
  Spec before code. One task at a time. A reviewer that didn't write the code. Two human sign-offs, not twenty.
</p>

---

## Why this exists

AI coding agents are fast and confident. On anything bigger than a small fix they fail in predictable ways:

- they **start coding before the problem is pinned down**, then build the wrong thing well;
- they **try to do everything at once** and leave a half-working codebase;
- they **grade their own work** and call it done ("should work");
- they **over-build**: approval workflows, role hierarchies and services a small team will never use;
- they **forget** what went wrong last week and repeat it.

`riffai-dev` is the operating procedure I use at [RIFFAI](https://riffai.org) (geospatial AI) so agents ship production software without me babysitting every step. It packages patterns that have held up in practice (spec-driven development, test-first loops, long-running agent harnesses, independent review, compounding lessons) into five small skills that load only when needed.

## The pipeline

<p align="center"><img src="docs/images/pipeline.png" alt="SPEC, approve, BUILD, REVIEW, SHIP, approve prod, LEARN" width="100%"></p>

| Stage | Skill | What the agent does | Output |
|---|---|---|---|
| 0 | [`riffai-dev`](skills/riffai-dev/SKILL.md) | Sizes the task (S/M/L), applies team rules, routes to the right stage | a plan the size of the risk |
| 1 | [`riffai-dev-spec`](skills/riffai-dev-spec/SKILL.md) | Reads the existing code, writes EARS acceptance criteria, design, testable tasks, cuts over-engineering | `spec.md` or `requirements.md` + `design.md` + `tasks.md` |
| 2 | [`riffai-dev-build`](skills/riffai-dev-build/SKILL.md) | One task at a time, test first, small commits; systematic debugging; optional overnight agent loop | working branch, progress log |
| 3 | [`riffai-dev-review`](skills/riffai-dev-review/SKILL.md) | Runs it for real, then a fresh reviewer checks spec compliance and code quality | verification log, verdict |
| 4 | [`riffai-dev-ship`](skills/riffai-dev-ship/SKILL.md) | GitLab MR, CI, DEV → STAGING → PROD with gates, rollback, then writes lessons + ADRs | deployed change, `docs/lessons.md` |

## Size first, then decide how much process

<p align="center"><img src="docs/images/sizing.png" alt="decision flow for S, M and L tasks" width="100%"></p>

A typo fix and a new data platform should not get the same ceremony. The entry skill sizes every task first, and the size sets how many documents get written and how many times a human has to sign.

<p align="center"><img src="docs/images/ceremony.png" alt="spec documents and human gates by task size" width="70%"></p>

| Size | Signal | Documents | Review | Human gates |
|---|---|---|---|---|
| **S** | < half a day, no schema/API change | one-line plan | self-verify with evidence | prod deploy |
| **M** | 1–5 days | `spec.md` | one fresh reviewer at the end | spec, prod |
| **L** | > 1 week or several people | requirements, design, tasks | fresh reviewer per task | requirements, design, prod |

Gates exist only where a mistake is expensive to undo: the spec, production, data deletion, money. Everything else the agent decides, does and reports.

## Build: the agent loop

<p align="center"><img src="docs/images/build-loop.png" alt="iteration: orient, init, pick one feature, test first, verify, commit, exit" width="100%"></p>

For L tasks, `riffai-dev-build` can run as an autonomous loop in a cloud sandbox. Every iteration starts with an **empty context** and rebuilds its picture of the work from files:

```
harness/
  features.json   every acceptance criterion, "passes": false; agents may only flip it
  progress.md     append-only log: date | feature | change | evidence | next
  init.sh         start the app + smoke check, run first every iteration
  PROMPT.md       the iteration prompt
  budget.md       max iterations, cost cap, stop conditions
  run.sh          the loop runner
```

The loop stops on its own and writes `STOP.md` with a diagnosis when the same feature fails three times, a human gate comes next, the budget runs out, or the spec contradicts itself. Templates: [`references/harness.md`](skills/riffai-dev-build/references/harness.md).

## Review: the author never has the last word

<p align="center"><img src="docs/images/review.png" alt="author verifies, fresh reviewer runs stage 1 and stage 2, verdict" width="100%"></p>

Agents rate their own output too kindly. So the author first **proves** the change by running it (UI at 375 px and desktop, every endpoint called, pipeline output opened, migration applied and rolled back). Then a reviewer that sees only the spec, the diff and the verification log checks it in two passes:

1. **Spec compliance**: is every acceptance criterion met, with evidence? Was anything built that nobody asked for?
2. **Code quality**: correctness, security, data/geo correctness, performance, tests, simplicity.

Findings come back as `BLOCKER / MAJOR / MINOR / NIT`, each with a failure scenario.

## Ship: one image, three rooms

<p align="center"><img src="docs/images/ship.png" alt="MR, image tagged by commit, DEV, STAGING, approve PROD, rollback" width="100%"></p>

The image is built once, tagged with the commit SHA, and promoted unchanged. Migrations follow expand → migrate → contract and ship with a tested down step. Every MR carries its rollback commands ([MR template](skills/riffai-dev-ship/references/mr-template.md)).

## Learn: the next task starts smarter

<p align="center"><img src="docs/images/skill-graph.png" alt="skills and the repo files they read and write" width="100%"></p>

Every stage leaves a file the next stage reads. After shipping, the agent spends five minutes writing down what cost time (`docs/lessons.md`), what was decided (`docs/adr/`), and anything that changes how to run the project (`CLAUDE.md`). The next spec starts by reading them, so the same mistake doesn't come back.

## Install

**Claude Code: all projects**
```bash
git clone https://github.com/Teera235/riffai-dev-skills.git
cd riffai-dev-skills && bash install.sh
```

**Claude Code: one repository (share with your team)**
```bash
cd your-project
bash /path/to/riffai-dev-skills/install.sh --project
git add .claude/skills && git commit -m "chore: add riffai-dev skills"
```

**Claude app**: run `bash install.sh --package`, then upload each `dist/*.skill` file in the app's Skills settings (if your plan and organization allow custom skills).

## Use

Start any software task with the entry skill:

```text
use riffai-dev to add an endpoint that returns the NDVI time series for a plot
use riffai-dev to fix: the drought classifier reports confidence > 1
use riffai-dev to build the weather ingestion service from docs/specs/weather/
```

What happens next:

1. The agent states the size (S/M/L) and why.
2. M/L: you get a spec summary (scope, acceptance criteria, risks, estimate) to approve.
3. The agent builds, verifies, gets an independent review, opens the MR.
4. Before production you get one message: what changes, the risk, the rollback, and how it will be verified.
5. You get a short status report with evidence. Lessons are already written down.

## Repository layout

```
skills/
  riffai-dev/            entry: sizing, gates, rules, Definition of Done, reporting
  riffai-dev-spec/       SPEC   + references/templates.md (spec, requirements, design, ADR)
  riffai-dev-build/      BUILD  + references/harness.md (agent loop files)
  riffai-dev-review/     REVIEW
  riffai-dev-ship/       SHIP + LEARN + references/mr-template.md
docs/
  images/                figures used in this README
  scripts/draw_figures.py  regenerates every figure
install.sh               install globally, per project, or package for the Claude app
```

## Defaults you may want to change

The skills ship with the stack and rules we run at RIFFAI. Edit them in `skills/riffai-dev/SKILL.md` §4:

- Next.js · FastAPI / NestJS · PostgreSQL + PostGIS · Redis · Cloud Run on GCP · GitLab CI/CD
- Code and commits in English; no secrets or client data in prompts; heavy jobs in the cloud
- Right-sized for small teams: no approval chains, role hierarchies or extra services unless a requirement forces them

## Design principles

1. **Ceremony scales with risk; approval never disappears.** Small tasks move fast, but nothing reaches production without a person saying yes.
2. **Evidence over claims.** "Done" means a command was run and the result was observed.
3. **Separate the maker from the checker.** A fresh reviewer with only the spec and the diff.
4. **Fresh context, persistent files.** Long work survives context resets because state lives in the repo, not in the chat.
5. **Every unit of work makes the next one easier.** Lessons and decisions are written where the next run will read them.

## Credits

This system stands on ideas from people who published their work:

- [Superpowers](https://github.com/obra/superpowers) by Jesse Vincent: brainstorm → plan → subagent execution with two-stage review, human approval before implementation.
- Anthropic Engineering: [Effective harnesses for long-running agents](https://www.anthropic.com/engineering/effective-harnesses-for-long-running-agents) (feature list, progress file, init script, one feature per session) and [Harness design for long-running application development](https://www.anthropic.com/engineering/harness-design-long-running-apps) (separate, skeptical evaluator).
- [The Ralph loop](https://ghuntley.com/ralph/) by Geoffrey Huntley: a fixed prompt, a fresh context each iteration, convergence on a spec.
- [Compound Engineering](https://every.to/p/compound-engineering) by Every: plan, work, review, compound.
- Spec-driven development as popularized by [Kiro](https://kiro.dev) (requirements → design → tasks, EARS notation).

## License

[MIT](LICENSE) © 2026 Teerathap Yaisungnoen
