---
name: riffai-dev-review
description: REVIEW stage of RIFFAI's dev system - prove the change by running it, then an independent two-stage review (spec compliance, then code quality) by reviewers that did not write the code, with parallel specialist lenses (security, data/geo, performance) for L tasks and severity-ranked findings. Use before claiming done, before opening a merge request, or to review a teammate's MR.
---

# REVIEW

Part of `riffai-dev`. The author never has the last word: authors (human or model) grade their own work too kindly.

## 1. Prove it by running it (author, first)

**Simplify first** (the author, before any proof or reviewer): in `git diff <base>`, delete what the change added
and nothing needs: uncalled code, one-value flags, debug prints, tests that only assert something exists. Do it
yourself, no need to ask: it is part of the task. Keep acceptance tests. Rerun the suite, report
`SIMPLIFY removed=<lines> files=<n>`, then prove and review the simplified diff.

| Change | Proof |
|---|---|
| UI | Open at 375 px and desktop; click the main flow; check empty, loading, error states; no horizontal scroll |
| API | Call every new/changed endpoint, including one bad input; check codes and response shape |
| Pipeline | Run on the smoke AOI/date; open the output; check row counts, value ranges, CRS |
| DB | Migrate up, down, up again |
| Bug fix | Regression test fails on old code, passes on new |

Write a verification log: command → what was observed. Any failure → back to BUILD.

## 2. Independent review

| Size | Who reviews |
|---|---|
| S | self, using the stage 2 checklist, with the log attached |
| M | `riffai-compliance-reviewer`, then `riffai-quality-reviewer` |
| L | compliance reviewer per task; at the end quality + `riffai-security-reviewer` + `riffai-data-reviewer` in parallel |

Reviewers get only: spec/ACs, the diff (`git diff <base>...HEAD`), the verification log. Never the author's reasoning.

**Stage 1: spec compliance** (must pass before stage 2). Per AC: met / not met / partial, with evidence. Also flag anything built that no AC asked for.
The author then deletes that extra code and its tests (it is the simplify pass, not a design question), reruns the
proof and sends the smaller diff back; a stage 1 FAIL for extra code is fixed, not handed to the owner.

**Stage 2: quality**, in order of cost-if-missed:
1. Correctness: edge cases, errors, null/empty data, timezones, off-by-one.
2. Security: secrets, injection (SQL/shell), authz on endpoints, client data exposure.
3. Data/geo: CRS, units, nodata, scale/offset, idempotency, migration reversibility.
4. Performance: N+1, missing GIST/B-tree indexes, whole rasters in memory, unbounded queries. A claim of
   faster or cheaper without a `PERF` line and an old-vs-new test is MAJOR.
5. Tests: cover ACs and failure paths, not only the happy path.
6. Simplicity: dead code, duplication, single-use abstractions, over-engineering.

## 3. Findings

```
[BLOCKER|MAJOR|MINOR|NIT] file:line — problem — failure scenario — fix
```
Verdict: APPROVE · APPROVE WITH NITS · CHANGES REQUESTED. BLOCKER/MAJOR: fix and re-verify. MINOR: fix or ticket. NIT: optional.

**Fixes go back to a reviewer.** A fix for a BLOCKER/MAJOR (or a HIGH from a specialist lens) is new code: send the fix
diff to the same reviewer before the next gate. A spec revision after an analyst round goes back to the analyst. If you
skip the re-review (budget, time), the gate report says so in its own line: "not re-reviewed: <what>, because <why>".

Calibration: every finding cites evidence; no finding without a failure scenario; "looks fine" is not a verdict; unsure → write the scenario as a test and run it.

## 4. Red flags

| Thought | Reality |
|---|---|
| "I wrote it carefully, review is a formality" | Then the review will be fast. Do it. |
| "Reviewer is nitpicking, skip" | Classify by severity; only NIT is optional. |
| "Reviewer must be right" | Verify each finding against the code before changing anything. |

## 5. Receiving review

Verify each finding first. Reply per finding: fixed (commit) · not a problem (why, with evidence) · deferred (ticket). If the same issue appears in two reviews, hand it to `riffai-dev-learn` as a candidate lint rule.

## 6. Teammate MRs

Same two stages; inline comments with severity tags; a summary with verdict, top issues, what was good. Comment on code, not people.

Hand-off: APPROVE + verification log in the MR → `riffai-dev-ship`.

## Visual outputs (figures, maps, GIFs, UI)

Tests cannot see a flat colour ramp or two bars that say the same thing. When the work produces images:
1. Build a contact sheet (every output as a thumbnail with number and title).
2. A human or a separate reviewer looks at it and lists what to fix: unreadable, uninformative (no variation
   shown), misleading scale, missing source/"unvalidated" footer, style off.
3. Fix, regenerate the sheet, look again. The look is part of done.
