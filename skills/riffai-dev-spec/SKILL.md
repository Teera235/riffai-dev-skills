---
name: riffai-dev-spec
description: SPEC stage of RIFFAI's dev system - understand the existing code, then write requirements, design and tasks (EARS acceptance criteria, ADRs, testable tasks), right-sized for a small team, before any code. Also use to tighten or cut down a spec produced by Kiro or another agent.
---

# SPEC

Part of `riffai-dev`. Output: an approved spec that an agent can build without guessing, and that a small team can actually run.

## 1. Understand before writing

1. Read `CLAUDE.md`, `docs/lessons.md`, related ADRs and existing specs.
2. Map the code the change touches: entry points, data models, APIs, tests. Small repo: read files. Large repo: build a code map first (grep/ripgrep for symbols; a code-graph tool such as graphify if installed) and note the call paths.
3. Write down what exists, what is missing, and what will change. Ask Teerathap ONE question only if the answer changes the design.

## 2. Write the spec (templates in `references/templates.md`)

- **M task**: one `spec.md` = problem, acceptance criteria, design notes, tasks.
- **L task**: `requirements.md` → (approve) → `design.md` + `tasks.md` → (approve).

Acceptance criteria in EARS form, each observable:
- `WHEN <trigger> THE SYSTEM SHALL <response>`
- `IF <condition> THEN THE SYSTEM SHALL <response>`
- `WHILE <state> THE SYSTEM SHALL <behaviour>`

Always include: non-functional limits (latency, data freshness, monthly cost ceiling), failure behaviour (empty data, upstream down, bad input), and an explicit OUT OF SCOPE list.

## 3. Design rules

- Start from the default stack in `riffai-dev`; any deviation = ADR (`references/templates.md`).
- Data model first: tables, keys, geometry type + SRID, indexes, migration plan (reversible).
- Pipelines: idempotent per (tile/AOI, date); results keyed by input date + code/model version; a run table (run_id, inputs, version, row counts, duration, status).
- APIs: list every endpoint with request/response shape and error cases.
- Failure modes table: failure → how we detect → what the system does. Silent empty output must be detectable.

## 4. Tasks

Each task in `tasks.md`:
```
- [ ] T3 Add /plots/{id}/ndvi endpoint
  files: api/routes/plots.py, api/services/ndvi.py, tests/test_ndvi.py
  proof: pytest tests/test_ndvi.py; curl /plots/42/ndvi returns 200 with series
  done when: AC-2 and AC-3 pass
```
- ≤ half a day each, ordered so the system runs after every task.
- First task builds the thinnest end-to-end slice; later tasks thicken it.

## 5. Right-size check (run on every spec, including agent output)

Cut: approval workflows between roles held by the same person, role hierarchies nobody needs yet, extra services, multi-region, generic plugin frameworks, "future-proof" abstractions without a second user. Keep: tests, audit log where data matters, rollback.
If an agent over-built, send the corrective prompt in `references/templates.md`.

## 6. Gate

M: present `spec.md` summary (scope, ACs, risks, estimate) and wait for approval. L: approve requirements first, then design + tasks. Then hand over to `riffai-dev-build`.
