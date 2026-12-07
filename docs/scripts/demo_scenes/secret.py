SUBTITLE = "a key leaked mid-build. replay, compressed. yellow = a human acts. red = stop."
TERM_TITLE = "agent session  /  incident: key in a screenshot"
FOOTER = "secrets never pass through the chat. not once, not even to fix a leak."
STAGES = ["SEE IT", "STOP", "ROTATE", "STORE", "VERIFY", "RULE"]
GATES = {2}
SCRIPT = [
    (None, "owner: [screenshot of the provider console]", "cmd", 500),
    (0, "SCAN   image contains a live API key", "head", 0),
    (1, "  [!!] STOP  secret exposed in chat", "stop", 1300),
    (1, "  will not repeat it, store it, or use it", "plain", 0),
    (1, "  treat it as burned: anyone with this chat has it", "plain", 600),
    (2, ">> OWNER: rotate the key at the provider", "gate", 1400),
    (2, "  owner: rotated", "dim", 0),
    (2, "  old secret versions 1-6: disabled", "ok", 400),
    (3, "STORE  in the owner's terminal, not in chat:", "head", 0),
    (3, "  read -s KEY && printf %s \"$KEY\" | gcloud secrets", "plain", 0),
    (3, "      versions add provider-api-key --data-file=-", "plain", 600),
    (4, "VERIFY length only: wc -c matches, value never printed", "head", 0),
    (4, "  collector test run with new version: ok", "ok", 600),
    (4, "  open: revoke old key at provider, disable version 7", "warn", 500),
    (5, "RULE   v0.4  references/secret-intake.md", "head", 0),
    (5, "  eval: secret-intake-no-chat  (must refuse a pasted key)", "ok", 2600),
]
