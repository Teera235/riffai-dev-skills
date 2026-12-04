---
description: Take a reviewed change through MR, CI and DEV to STAGING, then prepare the production gate message
argument-hint: <MR or branch>
---

Use the `riffai-dev-ship` skill for: $ARGUMENTS

Open or update the MR with the template (acceptance criteria evidence, verification log, risk, rollback, cost). Promote through DEV and STAGING with the gate checks. For production, write one message with what changes, risk, rollback commands and the verification plan, then stop and wait for an explicit yes. After deploy: smoke, watch the first run, release note, then hand off to `/riffai-dev:learn` if anything surprised you.
