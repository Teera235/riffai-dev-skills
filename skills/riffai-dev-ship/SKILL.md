---
name: riffai-dev-ship
description: SHIP and LEARN stages of RIFFAI's dev system - GitLab branch/MR flow, CI stages, DEV to STAGING to PRODUCTION gates with checklists, reversible migrations, rollback, post-deploy checks and release notes, then write lessons and ADRs so the next task starts smarter.
---

# SHIP + LEARN

Part of `riffai-dev`. Input: reviewed and approved change. Output: change running in the target environment, verified, and its lessons recorded.

## 1. GitLab flow

- Branches: `feat/<short-name>`, `fix/<short-name>`, `chore/<...>` from `main`. Production deploys only from `main`.
- One MR per feature; small MRs merge faster. Template: `references/mr-template.md`.
- Squash or keep clean conventional commits; MR title = what changes for the user.

## 2. CI pipeline (minimum)

`lint → test → build (image) → deploy:dev (auto on MR) → deploy:staging (auto on main) → deploy:prod (manual)`
- Fail fast; cache dependencies; tests must not need production data or secrets.
- Image tagged with the commit SHA; the same image moves DEV → STAGING → PROD (never rebuild for prod).

## 3. Environment gates

| Gate | Checks before promoting |
|---|---|
| DEV → STAGING | review APPROVED · CI green · migration applies and rolls back · smoke test passes in DEV |
| STAGING → PROD (human) | smoke + main flow pass in STAGING with realistic data · rollback steps written · cost change known · release note ready · not Friday evening unless urgent |

Ask Teerathap at the PROD gate with: what changes, risk, rollback, verification plan. One message.

## 4. Migrations and rollback

- Expand → migrate → contract: add new columns/tables first, backfill, switch code, remove old later. Never drop or rename in the same release that changes code to use the new shape.
- Every migration has a tested down step, or a written reason why not plus a backup taken before it runs.
- Rollback = redeploy previous image tag + down migration if needed. Write the exact commands in the MR.

## 5. After deploy

1. Run the smoke check against PROD; click the main flow once.
2. Watch logs/errors and pipeline run table for the first run (row counts, empty outputs, latency).
3. Release note (user-facing, 3–5 lines): what changed, who it affects, anything they must do.
4. Report status to Teerathap (format in `riffai-dev`).

## 6. LEARN (always, takes 5 minutes)

- `docs/lessons.md`: one dated line per thing that cost time or nearly broke something, phrased as a rule ("2026-12-05: Cloud Run jobs time out at 1 h by default; set task-timeout for tile backfills").
- ADR for any decision made during the work that someone could later question.
- Update `CLAUDE.md` if run/test/deploy steps changed. Move a lesson into CLAUDE.md "Lessons" if it applies to most tasks.
- If a review found the same issue twice, add a check to the review list or a lint rule so it can't recur.
- Delete merged branches; close the spec's tasks.
