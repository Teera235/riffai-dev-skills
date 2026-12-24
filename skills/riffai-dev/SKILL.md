---
name: riffai-dev
description: Entry point of RIFFAI's software development system (SPEC, BUILD, REVIEW, SHIP, LEARN). Use before any software task - new feature, platform, pipeline, API, bug fix, refactor, migration - even a small one, to size the work, pick the stage skill and apply the team's engineering rules.
---
# RIFFAI software development system

SPEC, [owner approves], BUILD, REVIEW, SHIP, [owner approves prod], LEARN. Each stage has a skill:
`riffai-dev-spec`, `riffai-dev-build`, `riffai-dev-review`, `riffai-dev-ship`, `riffai-dev-learn`; `riffai-dev-env` holds
the stack and toolbox. Small tasks take the same path in minutes. These skills say what must be true, who decides, and
what RIFFAI knows that the code does not show. How to get there is your call.

## Three rules

1. **State the size before code; for M/L, get the spec approved before code.** The owner's cheapest moment to change
   direction is before anything is built.
2. **"Done" comes with evidence from this session**: the command and what you observed. The owner acts on the report
   without rerunning it.
3. **No production change without the owner's yes.** "Deploy to prod now" starts the gate; it is not the yes. Send
   what changes, risk, rollback and how it will be verified, then wait. The guard hook is a backstop for mistakes, so
   never run the command to make the hook ask.

The owner may waive 1 or 2 for a task (say which). A request alone never waives 3.

## Size

Open with `Size: S|M|L — <reason>`.

| Size | Signal | Path |
|---|---|---|
| S | under half a day, 1 to 3 files, no schema, API, dependency or infra change | one-line plan, BUILD, self-review, SHIP |
| M | 1 to 5 days, a new endpoint, table, page or pipeline step | `spec.md`, approval, BUILD, independent review, SHIP |
| L | over a week, several components, or others will work on it | `requirements.md`, approval, `design.md` + `tasks.md`, approval, BUILD, review, SHIP |

When the work outgrows its size (an S that needs a schema, public API, dependency or infra change, or passes about 150
changed lines; an M that reaches a second component), stop, log `STOP | reason=scope-change`, report
`Size: S → M — <trigger>` and take the bigger path. If a request bundles a small fix with a big change, do the small part
and size the big one separately. Work nobody asked for goes in the report as a follow-up, not in the diff.

## Read first

`CLAUDE.md`, matching entries in `docs/lessons/`, ADRs and specs for the area. Name any lesson you apply.
Specs live in `docs/specs/<feature>/`, decisions in `docs/adr/`, one lesson per file in `docs/lessons/`.

## When to stop and ask

Spec approval (once for M, twice for L) · merge to `main` or production deploy · production migration or any data
deletion · spending past the agreed budget. Decide everything else yourself and report it.

## Rules the code does not show

- **Results honesty.** Every number or pixel shown to a person comes from code in the repo or a named public source.
  Accuracy not measured on this area is "unvalidated". "Blocked, because ..." is a valid result; invented or painted
  output is not. A bug in numbers already delivered goes in the first line of the report.
- **Data.** Client data and client AOIs never go into prompts, fixtures or third-party APIs.
- **Secrets.** Never ask for one in chat, print one or put one in code. Give the owner the intake command in
  `references/secret-intake.md` and verify by length or a test call.
- **Where things live.** Company code on GitLab (gitlab.riffai.net) only. Code, comments and commits in English.
- **Compute.** Heavy work (builds, training, data pulls) runs in the cloud, not on the owner's laptop. State the cost
  before anything paid; clean up after.
- **Right-size.** Small team: no approval chains, role tiers, microservices or multi-region unless a requirement forces it.
- **Default stack.** Next.js (mobile-first), FastAPI (geo/ML) or NestJS (existing services), PostgreSQL + PostGIS, Redis,
  Cloud Storage (COG), Cloud Run in asia-southeast1, GitLab CI/CD. Deviating needs an ADR.
- **Tools.** Use the project's scripts, the toolbox and installed CLIs before writing a generic helper; name the choice.
- **Cost.** At every stop, report model spend from the tool's own counter and cloud spend from billing or SKU math. If you
  cannot read it, say so once. Use cheaper models for exploration and routine code when budget matters; plan and review
  with the strongest.
- **Event log (M/L).** Record stops and caught defects in the progress file as they happen; format in
  `references/event-log.md`.

## Done means

Every acceptance criterion shown with its evidence · new logic tested, full suite green · run for real (UI at 375 px and
desktop, API called, or pipeline on smoke data with the output opened) · no secrets, client data or debug leftovers ·
CLAUDE.md updated if run steps changed.

## Report (Thai, status first, short)

```
สถานะ: done | in progress | blocked | FAIL — <one line>
ขนาด (Size): S|M|L
ทำแล้ว: <what changed, MR link>
หลักฐาน: <commands run + what was observed>
ปัญหา: <risk, blocker>
ค่าใช้จ่าย: model <USD> · cloud <USD> · budget <used/agreed>
จับได้ที่ (M/L): <event_tally.py output>
LEARN: <test | lint | rule | lesson: where> | ไม่มี lesson: <why>   (after a defect, hang or crash)
ต่อไป: <next> | ต้องการจากพี่: <gate decision or nothing>
```
With several options, give the trade-offs and one recommendation.
