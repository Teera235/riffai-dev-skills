---
name: riffai-dev-review
description: REVIEW stage of RIFFAI's dev system - prove the change by running it, then an independent two-stage review (spec compliance, then code quality) by reviewers that did not write the code, with parallel specialist lenses (security, data/geo, performance) for L tasks and severity-ranked findings. Use before claiming done, before opening a merge request, or to review a teammate's MR.
---
# REVIEW

Part of `riffai-dev`. For M/L the author does not have the last word: authors, human or model, grade their own work kindly.

## Proof from the author

The diff is already simplified (see `riffai-dev-build`); if it is not, delete the extra code first, without asking.
Then use the change the way its user would and log command and observation:

| Change | Proof |
|---|---|
| UI | main flow at 375 px and desktop; empty, loading and error states |
| API | every new or changed endpoint, including one bad input |
| Pipeline | smoke AOI/date run, output opened: row counts, value ranges, CRS |
| DB | migrate up, down, up |
| Bug fix | regression test fails on the old code, passes on the new |

Results already seen in this session on the same commit count; do not repeat them.

## Who reviews

| Size | Reviewer |
|---|---|
| S | the author, against the priorities below |
| M | `riffai-compliance-reviewer`, then `riffai-quality-reviewer` |
| L | the same two, plus `riffai-security-reviewer` and `riffai-data-reviewer` in parallel |

Reviewers get the acceptance criteria, the diff and the proof log, not the author's reasoning, so they judge the result
and not the story. Compliance comes first: each criterion met or not, with evidence, and anything built that nobody asked
for. The author deletes unrequested code and resubmits; that is not a question for the owner.

Priorities, by cost if missed: correctness, security (including client data exposure), data/geo (CRS, units, nodata,
scale/offset, idempotency, reversible migrations), performance, tests, simplicity. A speed claim without a `PERF` line
and an old-vs-new comparison is MAJOR.

## Findings

```
[BLOCKER|MAJOR|MINOR|NIT] file:line — problem — failure scenario — fix
```
Verdict: APPROVE · APPROVE WITH NITS · CHANGES REQUESTED. No finding without a failure scenario; if unsure, run the
scenario. At most five NITs.

- The author checks each finding against the code before acting. Reviewers can be wrong; answer with evidence.
- BLOCKER and MAJOR are fixed, and the fix goes back to the reviewer, because a fix is new code. If you skip that, report
  "not re-reviewed: <what>, because <why>".
- Two rounds at most. If a BLOCKER or MAJOR is still open after that, stop and give the owner the choice.
- The same issue in two reviews goes to `riffai-dev-learn` as a candidate lint rule.

A teammate's MR gets the same review: inline comments with severity, a short summary, about the code and not the person.

## Visual outputs (figures, maps, GIFs, UI)

Tests cannot see a flat colour ramp. Make a contact sheet, have a separate reviewer or a person look at it for unreadable,
uninformative or misleading images and missing source or "unvalidated" footers, fix, and look again.

APPROVE plus the proof log in the MR, then `riffai-dev-ship`.
