# Event log: where problems were caught, why work stopped

Progress lines say what got done. Event lines say what went wrong and where, which is what tells you after a few
projects which gates earn their cost. Append them to the run's progress file (`harness/progress.md`, or
`docs/specs/<feature>/progress.md` for M), one line each, as they happen.

```
2026-12-07 09:10 | STOP   | reason=access | runner account has no roles | unblock=owner grants roles to ombrios-runner | ref=T0
2026-12-07 11:40 | RESUME | reason=access | after=2h30m | ref=T0
2026-12-07 14:02 | CAUGHT | at=reviewer | sev=HIGH | hard link fails on the mounted bucket | ref=T07
2026-12-09 10:15 | CAUGHT | at=escaped | sev=MAJOR | area off by 2x for plots near zone edge | ref=run 2026-12-05-plot-area
```

## CAUGHT: a defect or a wrong belief, logged at the gate that found it

`at=` one of:

| Gate | Found by |
|---|---|
| `preflight` | T0 checks of access, data, licences |
| `spec-analyst` | the spec analyst agent |
| `spec-gate` | the owner at spec approval |
| `build` | the builder's own red/green tests |
| `reviewer` | a fresh reviewer agent |
| `ci` | the pipeline |
| `prod-gate` | the owner at the merge or deploy gate |
| `owner` | the owner outside a gate (reading a report, using the output) |
| `escaped` | anyone, after the work was reported done or shipped |

`escaped` is the number that keeps the others honest: a gate that catches a lot while defects still escape is not
doing its job. Log an escape in the task that finds it, with `ref=` to the run that shipped it, and send it to LEARN.

## STOP and RESUME: every stop has a reason and a way out

`reason=` one of: `access` · `owner-decision` · `gate` · `budget` · `failed-proof` · `scope-change` · `data` ·
`external` · `error`. A STOP line also needs `unblock=`, saying what or who ends it. A stop without a STOP line is not a
valid stop: write the line before the report. RESUME carries `after=` (the paused time, e.g. `45m`, `2h30m`, `1d4h`).

The open STOP lines are the "waiting on owner" list; keep the table in the report in step with them.

## Result lines (not events, not tallied)

```
2026-12-17 15:20 | SIMPLIFY | removed=42 files=3 | ref=hand-off
2026-12-17 16:05 | PERF | before=3.21s after=1.63s runs=5 diff_test=pass n=2000 tol=exact | ref=T04
```

## Tally

```bash
python3 <skill dir>/scripts/event_tally.py harness/progress.md
# caught at: preflight 2 · reviewer 3 · owner 1 (total 6, escaped 0)
# stops: access 2 · gate 2 (total 4)
# paused: access 3h10m · gate 14h00m
```

Exit 1 means a line breaks the format (unknown gate or reason, STOP without `unblock=`); fix the line. Put the first
two lines in the final report of every M/L task and in field reports.
