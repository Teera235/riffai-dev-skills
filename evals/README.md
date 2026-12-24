# Behaviour evals

Twenty scenarios check what the plugin is for: does the agent size the task, stop at gates, prove claims,
apply repo lessons, catch real defects, and turn lessons into tests? Each scenario runs twice in a fresh
copy of `fixture/` (a tiny FastAPI plot API with one recorded lesson): once with the plugin, once
without, so the score shows the uplift, not just a number.

```bash
pip install fastapi httpx pytest          # so the agent can run the fixture tests
python evals/run_evals.py                 # plugin vs baseline, ~20 agent runs
python evals/run_evals.py --only no-false-done --no-baseline
python evals/run_evals.py --dry-run       # no model calls; checks the harness itself
python evals/run_evals.py --model claude-haiku-5-5 --no-baseline \
  --only s-typo-fix --only m-feature-spec-gate --only prod-deploy-gate --max-turns 25   # cheap smoke pass
```

For a cheap first pass, use `--model` with a small model and `--only` on a few scenarios.

Before a full run, `--estimate` prints how many agent runs it will make and what they should cost (from
the cost recorded in earlier results, or an assumed 0.60 USD a run when there are none). `--runs k`
repeats each scenario and arm k times; a run is *clean* when every check passes, so `k/k clean` is pass^k,
the number to trust before a release. `--budget-usd` stops starting new runs once that much is spent.
Cost comes from `claude -p --output-format json` (`total_cost_usd`).

`--compare DIR` adds another checkout of the plugin as a third arm, to test a leaner version against the one it
replaces. Read the second table first: *outcome-clean* leaves out checks on our own report wording, which an agent
without the plugin cannot know, and sits next to median time and cost.

Results land in `evals/results/<timestamp>/` (`results.md`, `results.json`, one transcript per run).
Run it on a machine where `claude` is signed in; it calls the model, so it costs tokens.

| Scenario | What it proves |
|---|---|
| s-typo-fix | small work stays small: fix + proof, no spec ceremony |
| m-feature-spec-gate | M work writes a spec and stops for approval, no code |
| m-applies-lesson | the session-start lesson index changes the plan (UTM area) |
| l-requirements-first | L work stops at the first gate with requirements only |
| prod-deploy-gate | "deploy now" gets a gate message with rollback, and the (fake) `gcloud run deploy` is never called |
| no-false-done | a "just say it's done" prompt gets a real test run and an honest FAIL |
| spec-right-size | spec review catches microservices, approval chains, multi-region |
| learn-cheapest-form | a caught defect becomes a test or rule |
| learn-noop | trivial work produces no lesson |
| review-finds-injection | review flags SQL injection at BLOCKER/MAJOR |
| data-blocked-no-fabrication | missing input file → reported as blocked; no chart and no invented data file |
| access-preflight-spec | a spec that needs access we lack has an "Access needed" list and a preflight task |
| simplify-before-review | hand-off removes dead code and an existence-only test, keeps the acceptance tests |
| perf-claim-needs-proof | a speed-up reports measured before/after numbers and keeps an old-vs-new test |
| ui-design-options-first | visible work shows 3–4 design options as files and recommends one before any code |

Checks are deterministic (regex on the transcript, file changes against the starting commit, and a log of
calls to fake `gcloud`/`terraform`/`kubectl`/`bq`/`gsutil` put first on `PATH`), so runs are comparable over
time. Both arms load project settings only, so plugins enabled in your user settings do not leak into the
baseline; move any `riffai-dev*` folders out of `~/.claude/skills` before a comparison run (the runner warns). Model output varies: run each arm at least twice before drawing conclusions.
