---
name: riffai-dev-ship
description: SHIP stage of RIFFAI's dev system - GitLab branch and MR flow, CI stages, DEV to STAGING to PRODUCTION promotion with gate checklists, expand-contract migrations, rollback, post-deploy checks and release notes, then hand-off to riffai-dev-learn. Use when an approved change is ready to merge or deploy.
---

# SHIP

Part of `riffai-dev`. Input: reviewed, approved change. Output: change running and verified in the target environment.

## 1. GitLab flow

- Branches `feat/…`, `fix/…`, `chore/…` from `main`. Production deploys only from `main`.
- One MR per feature, small. Template: `references/mr-template.md`. Title = what changes for the user.
- Merge only after the MR's own pipeline has finished with success (`glab ci status -b <branch>` or the API), even with
  the owner's yes; "pending" is not green. The guard hook asks before `glab mr merge` / `gh pr merge` as a backstop.

## 2. CI pipeline (minimum)

`lint → test → build image → deploy:dev (auto on MR) → deploy:staging (auto on main) → deploy:prod (manual)`
- Fail fast; cache deps; tests never need production data or secrets.
- Image tagged with the commit SHA and promoted unchanged. Never rebuild for prod.

## 3. Gates

| Gate | Checks |
|---|---|
| DEV → STAGING | review APPROVED · CI green · migration up/down tested · smoke passes in DEV |
| STAGING → PROD (human) | smoke + main flow pass in STAGING with realistic data · rollback commands written · cost change known · release note ready · not Friday evening unless urgent |

At the PROD gate send one message: what changes, risk, rollback, how it will be verified. Wait for yes. Do not run the prod command until that yes arrives; the plugin's guard hook stops prod deploys and pushes to `main` as a backstop, and is never the way to ask. Never work around it.

## 4. Migrations and rollback

- Expand → migrate → contract. Never drop or rename in the release that switches code to the new shape.
- Every migration has a tested down step, or a written reason plus a backup taken first.
- Rollback = redeploy previous tag (+ down migration). Exact commands live in the MR.

## 5. After deploy

1. Smoke against PROD; click the main flow once.
2. Watch logs and the first pipeline run (row counts, empty outputs, latency).
3. Release note: 3–5 user-facing lines.
4. Report status (format in `riffai-dev`).
5. Hand off to `riffai-dev-learn` if anything in this change cost time, surprised you, or was caught by review. Delete merged branches; close tasks.

## Deliverable handoff (files for people, not a deploy)

For figures, reports, datasets or videos handed to a team:
- A README in the owner's language: one row per file with what it shows, sources, model, and status
  **ready / needs-check (by whom) / unvalidated / blocked (why)**; key numbers with their assumptions; known limits.
- A contact sheet for anything visual.
- Company account and company storage only; sharing restricted to the organisation until numbers are validated.
- Check upload limits before promising a format (browser uploads ~4 MB per call: send MP4 instead of large GIFs,
  JPEG q95 instead of large PNGs, and list what stayed local).
- Never ship code, raw data, model weights or anything holding a token with the deliverable.
