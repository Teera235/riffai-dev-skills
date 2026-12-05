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

## 5. Red flags: you are about to skip the system

| Thought | Reality |
|---|---|
| "It's tiny, no need to size it" | Sizing takes one line. Say `Size: S`. |
| "I'll write the spec after I see the code" | Read the code, then spec. Code first = building the wrong thing well. |
| "Tests pass, so it works" | Run it like a user. Tests check what you thought of. |
| "I reviewed it while writing it" | The author never has the last word (M/L). |
| "This lesson is obvious" | Then the test or lint rule is cheap. Write it. |
| "The user is waiting, ship now" | Gates protect the user. Ask once, clearly. |

## 6. Definition of Done (checked in REVIEW)

- [ ] Every acceptance criterion demonstrated (command + observed result).
- [ ] Tests for new logic; full suite green.
- [ ] Ran it for real: UI at 375 px and desktop / API called / pipeline on smoke data, output opened.
- [ ] No secrets, client data or debug leftovers.
- [ ] Docs: CLAUDE.md if run steps changed; ADR if a decision was made.

## 7. Reporting

Thai, status first, short:
```
สถานะ: done | in progress | blocked | FAIL — <one line>
ขนาด (Size): S|M|L
ทำแล้ว: <what changed, MR link>
หลักฐาน: <commands run + what was observed>
ปัญหา: <risk, blocker, cost so far>
ต่อไป: <next> | ต้องการจากพี่: <gate decision or nothing>
```
One recommendation when there are options: trade-off table, then the pick and why.
