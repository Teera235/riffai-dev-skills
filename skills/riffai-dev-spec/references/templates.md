# Spec templates

## spec.md (M task)
```markdown
# <Feature> — Spec
Owner: <name> | Size: M | Target date: <date> | Cost ceiling: <x/month>

## Problem
<who is blocked, doing what, why; 3 lines>

## Acceptance criteria
- AC-1 WHEN ... THE SYSTEM SHALL ...
- AC-2 IF ... THEN THE SYSTEM SHALL ...

## Non-functional
- Latency / freshness / cost: ...

## Design notes
- Data model: ...
- API: ...
- Failure behaviour: ...

## Out of scope
- ...

## Assumptions
- Assumption: ...

## Access needed
| What | Who grants it | Checked by |
|---|---|---|
| e.g. GCP roles/compute.instanceAdmin.v1 on <project> | project owner | `gcloud ... describe` in T0 |
| e.g. read on <dataset/table>, API key for <service>, data file <path or URL> | ... | ... |
| Push to the code remote without a prompt (the agent will commit and push for days) | repo owner | `git ls-remote origin` and `git push --dry-run origin HEAD:refs/heads/<branch>` in T0 |
| Read the session's model spend (`opencode stats` or equivalent) | owner | command runs in T0 |

## Tasks
- [ ] T0 Preflight: verify every row of "Access needed" (read-only calls, dry-runs, HEAD requests); list what is missing and stop for the owner if anything blocks a task | proof: preflight table
- [ ] T1 ... | covers: AC-1 | files | proof

## Traceability (filled by analysis)
| AC | Tasks | Proof |
|---|---|---|
```

## requirements.md (L task)
```markdown
# <System> — Requirements
Owner | Target | Cost ceiling | Data rules (client data location)
## Problem and users
| User | Surface (web/mobile/API/LINE) | What they decide |
## User stories
### US-1 <title>
As a <user>, I want <capability>, so that <outcome>.
- AC-1.1 WHEN ... THE SYSTEM SHALL ...
## Non-functional
## Out of scope
## Assumptions
## Open questions (max 5, only design-changing)
```

## design.md (L task)
```markdown
# <System> — Design
## Architecture (diagram + 5 lines)
## Components
| Component | Runtime | Input | Output |
## Data model
| Table | Key columns | Geometry/SRID | Indexes |
Migration plan: <steps, reversible?>
## APIs
| Method | Path | Request | Response | Errors |
## Failure modes
| Failure | Detection | Response |
## Cost estimate
| Item | Unit price | Qty/month | Total |
## ADRs: ADR-NNN ...
```

## ADR
```markdown
# ADR-NNN <decision title>
Date | Status: accepted | superseded by ADR-MMM
## Context (2-3 lines)
## Options
| Option | Pros | Cons | Cost |
## Decision
## Consequences
## Revisit when
```

## Corrective prompt (agent over-built the spec)
```
Re-scope this spec:
- Single owner. Remove every approval/review step between roles.
- One deployable service unless an acceptance criterion forces two.
- Keep tests, rollback, audit log. Remove role tiers, multi-region, plugin frameworks.
- Target: <M task in N days>, cost ≤ <x>/month.
Return only the revised spec.
```
