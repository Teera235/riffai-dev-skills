# Demo GIFs

The GIFs in the main README replay real riffai-dev runs. They are compressed (minutes or days become seconds)
and anonymized. Nothing in them is invented: every number and event is taken from the run's own record,
and lines that could not be checked were left out.

| GIF | What it shows | Source |
|---|---|---|
| `docs/images/flow.gif` | How one task moves through the line: spec gate, builder, tests, fresh reviewer, a failed review going back, the lesson going to LEARN, dev, staging and the prod gate | Diagram of the plugin's own flow, not one run |
| `docs/images/demo.gif` | An L-size build from preflight to the lesson | Ombrios, second field project (2026-12-06/07): spec, `progress.md`, review notes, merge request pipeline |
| `docs/images/secret.gif` | An API key leaked in a screenshot and how it was handled | Same project, 2026-12-07; led to `skills/riffai-dev/references/secret-intake.md` |
| `docs/images/learn.gif` | Three real mistakes and the rung each one reached | Same project; the test is `test_no_writer_uses_a_hard_link` in the project repo; the notes and eval are in v0.4.0 |

## What was changed

| In the run | In the GIF | Why |
|---|---|---|
| The weather data provider's name | "paid provider" / "provider" | Client and vendor names stay out of a public README |
| The government water platform | not shown | Client name |
| Project name and repository paths | "in-house weather system" | Internal |
| The leaked key, project IDs, bucket names | not shown | Secrets and infrastructure IDs |
| Test counts per task | "tests: pass" | The exact count for that task was not recorded |
| Timing | seconds | Readability |

The flags shown as open in `secret.gif` (revoke the old key at the provider, disable the old secret version)
were still open when the GIF was made, so they are shown as open.

## Rebuild

```bash
python docs/scripts/make_flow.py docs/images/flow.gif
python docs/scripts/make_gif.py docs/scripts/demo_scenes/pipeline.py docs/images/demo.gif
python docs/scripts/make_gif.py docs/scripts/demo_scenes/secret.py   docs/images/secret.gif
python docs/scripts/make_gif.py docs/scripts/demo_scenes/learn.py    docs/images/learn.gif
```

Needs Pillow. Space Mono is downloaded to `docs/scripts/fonts/` on first run. Colours follow the figures:
ink `#222222`, white, grey `#9a9a9a`, yellow `#fff3cd` (a human signs) and red `#d9381e` (stop or fail).
