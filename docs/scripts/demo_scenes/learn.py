SUBTITLE = "three real mistakes, one ladder. try the strongest rung first."
TERM_TITLE = "agent session  /  LEARN after the weather build"
FOOTER = "a mistake is paid for once. after that it is a test, a lint, or a note."
STAGES = ["MISTAKE", "TEST", "LINT", "NOTE", "NEXT TASK"]
GATES = set()
SCRIPT = [
    (None, "$ /rd-learn", "cmd", 400),
    (0, "1  hard link fails on the mounted bucket", "head", 300),
    (1, "   TEST? yes  -> test_no_writer_uses_a_hard_link", "ok", 1000),
    (0, "2  subagent guessed model cost: USD 118.51, no source", "head", 300),
    (1, "   TEST? no   nothing to execute", "dim", 0),
    (2, "   LINT? no   a guess looks like any number", "dim", 0),
    (3, "   NOTE  -> skill rule: cost comes from the tool's counter,", "ok", 0),
    (3, "            or it says \"undetermined\"", "ok", 1000),
    (0, "3  rejected push wiped the saved git credential", "head", 300),
    (1, "   TEST? no   lives outside the repo", "dim", 0),
    (2, "   LINT? no", "dim", 0),
    (3, "   NOTE  -> spec template: T0 row  git push --dry-run", "ok", 0),
    (3, "   eval: push-preflight-in-spec", "ok", 1000),
    (4, "NEXT   session-start hook shows the notes before work", "head", 0),
    (4, "  [ok] 1 test, 2 notes, 1 eval.  29 tests pass", "ok", 2600),
]
