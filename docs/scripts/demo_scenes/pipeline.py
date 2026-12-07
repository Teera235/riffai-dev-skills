SUBTITLE = "replay of a real build, compressed. yellow = a human signs. red = stop."
TERM_TITLE = "agent session  /  project: in-house weather system"
FOOTER = "the agent runs the line. a human signs twice. every claim has a proof."
STAGES = ["SPEC", "APPROVE", "BUILD", "REVIEW", "SHIP", "APPROVE", "LEARN"]
GATES = {1, 5}
SCRIPT = [
    (None, '$ /rd-autopilot "our own weather system, replace the paid provider"', "cmd", 500),
    (0, "SIZE   L  five phases, cloud jobs, shared infra", "head", 300),
    (0, "T0     preflight: can the agent actually do the work?", "head", 0),
    (0, "  [ok] cloud APIs on, bucket writable, runner account exists", "ok", 0),
    (0, "  [!!] runner account has no roles          -> owner", "warn", 0),
    (0, "  [!!] provider feed silent since June      -> owner", "warn", 600),
    (0, "SPEC   39 acceptance criteria, 26 tasks", "head", 0),
    (0, "  analyst round 3: 0 CRITICAL, 0 HIGH", "ok", 400),
    (1, ">> WAITING FOR OWNER: approve spec", "gate", 1400),
    (1, "  owner: approved", "dim", 300),
    (2, "BUILD  task 07/26  provider collector, test first", "head", 0),
    (2, "  tests: pass   live run: requested=20 stored=20", "ok", 500),
    (3, "REVIEW fresh reviewer, never saw the build", "head", 0),
    (3, "  [!!] HIGH  hard link fails on the mounted bucket", "stop", 1400),
    (2, "  back to BUILD: copy + rename, regression test added", "plain", 0),
    (3, "  re-review: pass", "ok", 300),
    (3, "  cost of model runs: undetermined  (guess removed, no source)", "plain", 900),
    (4, "SHIP   dev -> staging   pipeline passed", "head", 400),
    (5, ">> WAITING FOR OWNER: approve prod", "gate", 1400),
    (6, "LEARN  a rejected push wiped the saved credential", "head", 0),
    (6, "  new rule: T0 checks push access before any work", "ok", 2600),
]
