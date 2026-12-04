---
description: Write or tighten a spec (clarify, EARS acceptance criteria, tasks with proofs, consistency analysis) and stop at the approval gate
argument-hint: <feature, or path to an existing spec to tighten>
---

Use the `riffai-dev-spec` skill for: $ARGUMENTS

Map the code first (dispatch `riffai-explorer` on 2-3 slices if the repo is large), clarify only design-changing questions, write the spec, then run the analysis with `riffai-spec-analyst` and fix CRITICAL/HIGH findings. End by presenting the gate summary and waiting for approval. Do not write implementation code.
