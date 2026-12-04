---
name: riffai-dev-review
description: REVIEW stage of RIFFAI's dev system - verify work by running it, then a two-stage review by a reviewer that did not write the code (spec compliance first, code quality second) with severity-ranked findings. Use before declaring any task done, before opening a merge request, or when reviewing a teammate's MR.
---

# REVIEW

Part of `riffai-dev`. The author never grades their own work as the final word: models (and people) rate their own output too kindly.

## 1. Verify by running it (author does this first)

| Change | Verification |
|---|---|
| UI | Open it at 375 px and desktop; click the main flow; check empty, loading, error states; no horizontal scroll |
| API | Call every new/changed endpoint, including one bad input; check status codes and response shape |
| Pipeline | Run on the smoke AOI/date; open the output (map/table); check row counts, value ranges, CRS |
| DB | Apply migration, then roll it back, then apply again |
| Bug fix | The regression test fails on the old code and passes on the new |

Record each command and what was observed. Any failure → back to BUILD.

## 2. Two-stage review (fresh reviewer)

For M/L tasks, dispatch a reviewer subagent that sees only: the spec/ACs, the diff, the verification log. Not the author's reasoning.

**Stage 1 — spec compliance.** For each acceptance criterion: met / not met / partially, with evidence. Anything built that the spec didn't ask for is flagged too. Stage 1 must pass before stage 2.

**Stage 2 — code quality.** Check, in order of cost-if-missed:
1. Correctness: edge cases, error handling, null/empty data, timezones, off-by-one.
2. Security: secrets, injection (SQL/shell), authz on endpoints, client data exposure, unsafe deserialization.
3. Data/geo correctness: CRS, units, nodata, scale/offset, idempotency, migration reversibility.
4. Performance: N+1 queries, missing indexes (spatial GIST), loading whole rasters into memory, unbounded queries.
5. Tests: cover the ACs and the failure paths; not just the happy path.
6. Simplicity: dead code, duplication, abstractions with one user, over-engineering beyond the spec.
7. Readability: names, function size, comments where intent isn't obvious.

## 3. Findings format

```
[BLOCKER|MAJOR|MINOR|NIT] file:line — what is wrong — failure scenario — suggested fix
```
Verdict: APPROVE · APPROVE WITH NITS · CHANGES REQUESTED. BLOCKER/MAJOR must be fixed and re-verified; MINOR fixed or ticketed; NIT optional.

Reviewer calibration: cite evidence for every finding; don't approve on "looks fine"; if unsure whether something is a bug, write the failing scenario and test it.

## 4. Receiving review

Verify each finding before changing code (reviewers can be wrong). Fix, re-run verification, reply per finding: fixed (commit) / not a problem (why, with evidence) / deferred (ticket).

## 5. Reviewing a teammate's MR

Same two stages. Leave inline comments in the MR with severity tags, then a summary comment: verdict, top issues, what was good. Comment on the code, not the person.

## 6. Hand-off

Verdict APPROVE + verification log attached to the MR → `riffai-dev-ship`.
