---
name: riffai-dev-spec
description: SPEC stage of RIFFAI's dev system - map the existing code, clarify ambiguities, write requirements, design and tasks (EARS acceptance criteria, ADRs, testable tasks), then run a consistency analysis before approval. Use before writing code for any M or L task, and to tighten or cut down a spec produced by Kiro or another agent.
---

# SPEC

Part of `riffai-dev`. Output: an approved spec an agent can build without guessing, and a small team can actually run.

## 1. Understand and clarify

Know what exists, what is missing and what will change before writing: `CLAUDE.md`, matching lessons, ADRs, and the code
the change touches. In a large repo, `riffai-explorer` can trace separate slices in parallel. List the lessons that apply.

Ask the owner at most 5 questions, in one pass, each with a proposed default, and only where a wrong guess is expensive:
scope boundary, data source and freshness, failure behaviour, scale and cost ceiling, data residency, migration of
existing data. Record the rest as `Assumption:` lines.

## 2. Design options (any visible surface: UI, map, layer, report, PDF, dashboard)

Before the spec, show the owner real images, not descriptions; a look is judged by eye and is cheap to change only
before code (Mining, 16 Dec 2026: 4 map styles in one round, owner picked A+D in minutes, no code thrown away).
1. Render 3–4 options that differ in layout or encoding, not colour only. Save them under
   `docs/specs/<feature>/design/` (PNG or a single HTML file each).
2. Base on real data where allowed: public layers (OSM, DEM, Sentinel) are fine; client data and client AOIs never
   leave the owner's machine. Anything synthetic carries a visible "MOCK-UP - not real output" banner on the image.
3. A short comparison table and one recommendation. The owner picks or combines; build only the pick.
4. Mock up the full screen of the pick at desktop and 375 px before any code.
5. Record the pick and the image paths in the spec's Design section.
Skip when there is no visible surface (API, pipeline, migration). S-size UI tweak: one before/after image.

## 3. Write the spec (templates: `references/templates.md`)

- **M**: one `spec.md`. **L**: `requirements.md` → approve → `design.md` + `tasks.md` → approve.
- Acceptance criteria in EARS, each observable, each with an ID:
  `AC-n WHEN <trigger> THE SYSTEM SHALL <response>` · `IF <condition> THEN ...` · `WHILE <state> ...`
- Always include: non-functional limits (latency, freshness, monthly cost ceiling), failure behaviour (empty data, upstream down, bad input), OUT OF SCOPE.
- Always include **Access needed**: every permission, key, API, dataset and external file the work depends on, and who grants it, one row per identity × action (a row per service hides which account lacks which role). Task T0 verifies all of them before any build task (first real project: IAM gaps and unreachable data were found mid-run and cost three rounds).

## 4. Design rules

- Default stack from `riffai-dev`; any deviation = ADR.
- Data model first: tables, keys, geometry type + SRID, indexes, reversible migration plan.
- Pipelines: idempotent per (tile/AOI, date); results keyed by input date + code/model version; run table (run_id, inputs, version, row counts, duration, status).
- APIs: every endpoint with request/response and error cases.
- Failure modes table: failure → detection → response. Silent empty output must be detectable.

## 5. Tasks

```
- [ ] T3 Add /plots/{id}/ndvi endpoint
  covers: AC-2, AC-3
  files: api/routes/plots.py, api/services/ndvi.py, tests/test_ndvi.py
  proof: pytest tests/test_ndvi.py && curl -fsS localhost:8000/plots/42/ndvi
```
≤ half a day each; T1 is the thinnest end-to-end slice; the system runs after every task.

## 6. Analyze before the gate (M/L)

Send the spec files to `riffai-spec-analyst` (its file holds the checks: coverage, proof, testability, consistency, scope,
right-size, lessons, design, cost). Fix every CRITICAL and HIGH, then append the traceability table (AC, tasks, proof).

## 7. Gate

Present: scope in 3 lines, ACs, assumptions, risks, estimate, analysis result, and for visible work the picked
design's images (desktop and 375 px). No images, no UI gate. Wait for approval. Then `riffai-dev-build`.

If an agent over-built the spec, send the corrective prompt in `references/templates.md`.
