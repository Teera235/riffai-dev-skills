---
name: riffai-dev
description: Entry point of RIFFAI's software development system (SPEC, BUILD, REVIEW, SHIP, LEARN). Use first for any software task at RIFFAI - new feature, platform, pipeline, API, bug fix, refactor - to size the work, pick the stage skill and apply the team's engineering rules.
---

# RIFFAI software development system

One pipeline, five stages. Every software task goes through it; small tasks just go through it faster.

```
SPEC ──[approve]──> BUILD ──> REVIEW ──> SHIP ──[approve prod]──> LEARN
 riffai-dev-spec    riffai-dev-build  riffai-dev-review  riffai-dev-ship  (inside ship)
        ^                                                                    │
        └──────────── lessons + ADRs feed the next spec ─────────────────────┘
```

## 1. Size the task first

| Size | Signal | Path |
|---|---|---|
| S | < half a day, 1–3 files, no schema/API change | one-line plan in chat → BUILD → REVIEW (self-verify) → SHIP |
| M | 1–5 days, new endpoint/table/page/pipeline step | one `spec.md` → approve → BUILD → REVIEW (fresh reviewer) → SHIP |
| L | > 1 week, several components, or others will work on it | `requirements.md` → approve → `design.md` + `tasks.md` → approve → BUILD with harness → REVIEW per task → SHIP |

When unsure, pick the bigger size.

## 2. Where things live in every repo

```
CLAUDE.md                  # how to run, test, deploy; Lessons section (short)
docs/specs/<feature>/      # spec.md or requirements.md, design.md, tasks.md
docs/adr/ADR-NNN-*.md      # one per real technical decision
docs/lessons.md            # dated one-liners: what bit us, how to avoid it
harness/                   # only for L tasks run as long agent loops
```
At the start of any task: read `CLAUDE.md`, `docs/lessons.md` and the ADRs that touch the area. Don't relearn what is already written.

## 3. Human gates (the only places to stop and ask)

1. Spec approval: once for M (`spec.md`); twice for L (`requirements.md`, then `design.md` + `tasks.md`).
2. Merge to `main` / deploy to production.
3. Production DB migration or any data deletion.
4. Anything that costs money beyond the agreed budget (cloud resources, paid APIs).
Everything else: decide, do, report.

## 4. Engineering rules (all stages)

- Code, comments, identifiers, commits: English only.
- Company code on GitLab (gitlab.riffai.net) only; never a personal GitHub.
- No secrets in code or chat: env vars / Secret Manager. No client data or client AOIs in prompts, fixtures or third-party APIs.
- Heavy work (builds, training, data pulls) runs in the cloud, never on the laptop. State cost before starting anything paid; clean up after.
- Right-size: a small team runs this. No approval chains between roles, no RBAC tiers, microservices or multi-region unless a requirement forces it.
- Default stack: Next.js (mobile-first) · FastAPI (geo/ML) or NestJS (existing services) · PostgreSQL + PostGIS · Redis · Cloud Storage (COG) · Cloud Run services/jobs on GCP asia-southeast1 · GitLab CI/CD. Deviation needs an ADR.

## 5. Definition of Done (checked in REVIEW)

- [ ] Every acceptance criterion in the spec demonstrated (command + observed result).
- [ ] Tests added for new logic; full suite green.
- [ ] Ran it for real: UI clicked at 375 px and desktop / API called / pipeline run on smoke data and output opened.
- [ ] No secrets, no client data, no debug leftovers.
- [ ] Docs updated: CLAUDE.md run steps if changed, ADR if a decision was made.

## 6. Reporting to Teerathap

Thai, status first, short:
```
สถานะ: done | in progress | blocked | FAIL — <one line>
ทำแล้ว: <what changed, MR link>
หลักฐาน: <tests / commands / screenshots>
ปัญหา: <risk or blocker, cost so far>
ต่อไป: <next> | ต้องการจากพี่: <gate decision or nothing>
```
One recommendation when there are options (table of trade-offs, then the pick and why).
