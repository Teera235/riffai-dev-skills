# Speed and cost work

Use when the task is to make something faster, cheaper or lighter. Geospatial work pays for waste in cloud
money, so the order below matters: the cheapest speed-up is work you no longer do.

## 1. Measure first
Record a baseline before touching code: wall time (median of ≥5 runs), peak memory, and cloud cost or bytes read
where they apply. No baseline, no claim that it is slow.

## 2. Cut work before speeding it up
Ask, in this order, and stop at the first yes:
1. What does the caller actually need? A single number or a summary does not need the full result built.
2. Can the source do it? Push filters and aggregation into BigQuery, DuckDB or PostGIS; read only the AOI's
   windows from a COG instead of whole scenes.
3. Has it been computed before? Cache, or process only what changed (incremental).
4. Only then: a faster algorithm, vectorising, fewer passes, parallel work.

## 3. Prove the output is unchanged by running it
Do not argue equivalence; test it. Run old and new on the same inputs. For M/L work commit that test (old code as
`_reference`) so CI and the reviewer can rerun it; for an S change it may stay outside the repo if the report names
the cases and the result:
- Fixed cases: the existing fixtures plus the edges: nodata, empty input, an AOI crossing a tile edge, a second CRS.
- Random cases: a property test (Hypothesis) that draws inputs and asserts old == new.
- State the tolerance: exact, or e.g. `abs ≤ 1e-6`. A changed tolerance is a behaviour change, so say it.

## 4. Benchmark honestly
≥5 runs, report the median, include set-up and data loading, same machine and data for both, against the real
baseline from §1 (not a version written in this task).

## 5. Report
One line in progress.md and the final report:
`PERF before=3.21s after=1.63s runs=5 machine=<name> diff_test=pass n=2000 tol=exact`
A speed claim without this line is a review finding.
