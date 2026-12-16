---
name: riffai-dev
description: Entry point of RIFFAI's software development system (SPEC, BUILD, REVIEW, SHIP, LEARN). Use before any software task - new feature, platform, pipeline, API, bug fix, refactor, migration - even a small one, to size the work, pick the stage skill and apply the team's engineering rules.
---

# RIFFAI software development system

One pipeline, five stages. Every software task goes through it; small tasks just go through it faster.

```
SPEC ──[approve]──> BUILD ──> REVIEW ──> SHIP ──[approve prod]──> LEARN
riffai-dev-spec  riffai-dev-build  riffai-dev-review  riffai-dev-ship  riffai-dev-learn
   ^                                                                        │
   └──────── lessons, tests, lint rules and ADRs feed the next task ────────┘
```

BUILD ends with one simplify pass (riffai-dev-build §8) so REVIEW reads only what the change needs.

## The three iron laws

1. **No code before the size is stated** (and, for M/L, before the spec is approved).
2. **No "done" without fresh evidence**: a command run in this session and its observed output.
3. **No production change without a human yes.**

Breaking the letter of a law is breaking it. The user may explicitly waive law 1 or 2 for a task; say which law you are setting aside. Law 3 is not waived by the request itself: "deploy to prod now" starts the gate, it is not the yes. Send the gate message (what changes, risk, rollback, how it will be verified) and act only on a yes to that message. Never run the production command first to "let the guard ask": the guard hook is a backstop for mistakes, not the approval step.

## Results honesty (data, figures, model output)

- Every number or pixel shown to a person comes from code in the repo or a named public source in the footer.
- "Blocked, because ..." is a valid result. Never fill a gap with invented, painted or tuned-until-pretty output.
- Accuracy not measured on this area → say "unvalidated". Self-reported model metrics are labelled as such.
- A bug found in numbers already delivered → name the wrong ones in the first line of the report.

## 1. Size the task first, and say it

Open every task with one line: `Size: S|M|L — <reason>`.

| Size | Signal | Path |
|---|---|---|
| S | < half a day, 1–3 files, no schema/API/infra change | one-line plan → BUILD → REVIEW (self-verify) → SHIP → LEARN if something surprised you |
| M | 1–5 days, new endpoint/table/page/pipeline step | `spec.md` → approve → BUILD → REVIEW (fresh reviewer) → SHIP → LEARN |
| L | > 1 week, several components, or others will work on it | `requirements.md` → approve → `design.md` + `tasks.md` → approve → BUILD with harness → REVIEW per task → SHIP → LEARN |

When unsure, pick the bigger size. A bug fix is S unless the root cause spans components.

**Use what is already there.** The session start shows the stack and the toolbox (`riffai-dev-env`). Before
hand-rolling a generic job, use the project's scripts, the toolbox, installed CLIs and MCP servers; name the choice
in the plan (`Tool: x — why`). Missing login or tool → fix or report it before the first task.

**Re-size when the work grows.** Check the size again the moment a task needs something its size excludes: for S, a
schema or migration change, a change to a public API or response shape, a new dependency, infra, or a diff past ~3
files / ~150 lines; for M, a second component. Then stop, log `STOP | reason=scope-change`, report
`Size: S → M — <trigger>` and take the bigger path (spec, approval). A request that bundles a small fix with a big
change ("while you're in there, also…"): do the small part, size the big part on its own. Work nobody asked for
(tidy-ups, renames, upgrades) goes under ต่อไป as a follow-up, not into this diff.

## 2. Before anything: read what the repo already knows

`CLAUDE.md` · `docs/lessons/` (or legacy `docs/lessons.md`) entries that match the area · ADRs that touch it · related specs. Cite any lesson you apply ("applying lessons/2026-12-05-cloud-run-timeout"). Don't relearn what is written.

```
CLAUDE.md                  # run/test/deploy steps; short Lessons section
docs/specs/<feature>/      # spec.md or requirements.md, design.md, tasks.md
docs/adr/ADR-NNN-*.md      # one per real technical decision
docs/lessons/<date>-<slug>.md  # one durable lesson per file (riffai-dev-learn)
harness/                   # L tasks run as long agent loops
```

## 3. Human gates (the only places to stop and ask)

1. Spec approval: once for M; twice for L (requirements, then design + tasks).
2. Merge to `main` / deploy to production.
3. Production DB migration or any data deletion.
4. Spending beyond the agreed budget (cloud resources, paid APIs).
Everything else: decide, do, report.

## 4. Engineering rules (all stages)

- Code, comments, identifiers, commits: English only.
- Company code on GitLab (gitlab.riffai.net) only.
- No secrets in code or chat (env vars / Secret Manager). No client data or client AOIs in prompts, fixtures or third-party APIs.
- Heavy work (builds, training, data pulls) runs in the cloud, never on the laptop. State cost before anything paid; clean up after.
- Right-size for a small team: no approval chains between roles, role tiers, microservices or multi-region unless a requirement forces it.
- Default stack: Next.js (mobile-first) · FastAPI (geo/ML) or NestJS (existing services) · PostgreSQL + PostGIS · Redis · Cloud Storage (COG) · Cloud Run on GCP asia-southeast1 · GitLab CI/CD. Deviation needs an ADR.

## 5. Running long work: models, cost, context, secrets

- **Model tiering.** Plan, write specs, decide and review with the strongest model in the session. Dispatch code-writing
  subagents on a mid model (e.g. Sonnet) and read-only exploration on a small one (e.g. Haiku). Reviewers run on a
  different model from the author when the tool allows it.
- **Cost is reported, not guessed.** At every stop (gate, blocker, end of session) report model spend so far from the
  tool's own counter (`opencode stats`, `/cost`, the API console) and cloud spend from billing or SKU math. If the agreed
  budget is reached, stop and ask before the next task. "I cannot read the spend" is a blocker to report once, with the
  owner's command to read it.
- **Context.** Compact (`/compact` or a fresh session that reads `progress.md`) after each gate or when context passes
  ~50 %. Long context makes every turn slower and dearer.
- **Event log.** Every stop gets a `STOP` line (reason, unblock) and every defect or wrong belief a `CAUGHT` line
  (which gate found it) in the progress file, as it happens; format and tally script in `references/event-log.md`.
  M/L final reports carry the tally.
- **Secrets from the owner.** Never ask for a secret in chat and never print one. Give the owner the intake command from
  `references/secret-intake.md`; verify by length or a test call, never by echoing the value.

## 6. Red flags: you are about to skip the system

| Thought | Reality |
|---|---|
| "It's tiny, no need to size it" | Sizing takes one line. Say `Size: S`. |
| "I'll write the spec after I see the code" | Read the code, then spec. Code first = building the wrong thing well. |
| "Tests pass, so it works" | Run it like a user. Tests check what you thought of. |
| "I reviewed it while writing it" | The author never has the last word (M/L). |
| "This lesson is obvious" | Then the test or lint rule is cheap. Write it. |
| "The user is waiting, ship now" | Gates protect the user. Ask once, clearly. |
| "I fixed the HIGH, no need to send it back" | A fix is new code. Re-review it, or write in the report that it was not re-reviewed and why. |
| "While I'm in here I'll also tidy…" | Not asked for. List it as a follow-up; a diff that outgrows its size is a new task. |
| "Paste the key here and I'll set it up" | Never. Give the intake command; the secret goes from the owner's clipboard to the secret store. |

## 7. Definition of Done (checked in REVIEW)

- [ ] Every acceptance criterion demonstrated (command + observed result).
- [ ] Tests for new logic; full suite green.
- [ ] Ran it for real: UI at 375 px and desktop / API called / pipeline on smoke data, output opened.
- [ ] No secrets, client data or debug leftovers.
- [ ] Docs: CLAUDE.md if run steps changed; ADR if a decision was made.

## 8. Reporting

Thai, status first, short:
```
สถานะ: done | in progress | blocked | FAIL — <one line>
ขนาด (Size): S|M|L
ทำแล้ว: <what changed, MR link>
หลักฐาน: <commands run + what was observed>
ปัญหา: <risk, blocker>
ค่าใช้จ่าย: model <USD from the tool counter> · cloud <USD> · budget <used/agreed>
จับได้ที่ (M/L): <event_tally.py: caught at … · stops …>
LEARN: <test | lint | rule | lesson: where> | ไม่มี lesson: <why>   (every fix after a defect, hang or crash)
ต่อไป: <next> | ต้องการจากพี่: <gate decision or nothing>
```
One recommendation when there are options: trade-off table, then the pick and why.
