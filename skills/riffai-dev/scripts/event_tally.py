#!/usr/bin/env python3
"""Check and tally the event lines in a progress log (format: references/event-log.md).

    python3 event_tally.py harness/progress.md [more files...]

Prints where problems were caught (per gate) and why work stopped (per reason), with paused time.
Exit 1 when a line breaks the format: an unknown gate or reason, a STOP without `unblock=`, a missing
field. Lines that are not CAUGHT/STOP/RESUME events are ignored.
"""
from __future__ import annotations

import re
import sys
from collections import Counter
from pathlib import Path

GATES = ["preflight", "spec-analyst", "spec-gate", "build", "reviewer", "ci", "prod-gate", "owner", "escaped"]
REASONS = ["access", "owner-decision", "gate", "budget", "failed-proof", "scope-change", "data", "external", "error"]
EVENT = re.compile(r"\|\s*(CAUGHT|STOP|RESUME)\s*\|(.*)$")
FIELD = re.compile(r"(\w+)=([^|]+)")
DURATION = re.compile(r"(?:(\d+)d)?\s*(?:(\d+)h)?\s*(?:(\d+)m)?$")


def minutes(text: str) -> int | None:
    m = DURATION.fullmatch(text.strip())
    if not m or not any(m.groups()):
        return None
    d, h, mi = (int(x or 0) for x in m.groups())
    return d * 1440 + h * 60 + mi


def tally(lines: list[str]) -> tuple[Counter, Counter, Counter, list[str]]:
    caught, stops, paused, errors = Counter(), Counter(), Counter(), []
    for n, line in enumerate(lines, 1):
        m = EVENT.search(line)
        if not m:
            continue
        kind, rest = m.groups()
        fields = {k: v.strip() for k, v in FIELD.findall(rest)}
        if kind == "CAUGHT":
            at = fields.get("at")
            if at not in GATES:
                errors.append(f"line {n}: CAUGHT needs at=<{'|'.join(GATES)}>, got {at!r}")
            else:
                caught[at] += 1
            continue
        reason = fields.get("reason")
        if reason not in REASONS:
            errors.append(f"line {n}: {kind} needs reason=<{'|'.join(REASONS)}>, got {reason!r}")
            continue
        if kind == "STOP":
            stops[reason] += 1
            if not fields.get("unblock"):
                errors.append(f"line {n}: STOP needs unblock=<what or who ends it>")
        else:
            mins = minutes(fields.get("after", ""))
            if mins is None:
                errors.append(f"line {n}: RESUME needs after=<duration, e.g. 2h30m>")
            else:
                paused[reason] += mins
    return caught, stops, paused, errors


def fmt_minutes(total: int) -> str:
    h, m = divmod(total, 60)
    return f"{h}h{m:02d}m" if h else f"{m}m"


def main(argv: list[str]) -> int:
    if not argv:
        print(__doc__.strip())
        return 2
    lines: list[str] = []
    for p in argv:
        lines += Path(p).read_text(encoding="utf-8").splitlines()
    caught, stops, paused, errors = tally(lines)
    order = lambda c, keys: " · ".join(f"{k} {c[k]}" for k in keys if c[k]) or "none"
    print(f"caught at: {order(caught, GATES)} (total {sum(caught.values())}, escaped {caught['escaped']})")
    print(f"stops: {order(stops, REASONS)} (total {sum(stops.values())})")
    if paused:
        print("paused: " + " · ".join(f"{k} {fmt_minutes(v)}" for k, v in paused.items()))
    for e in errors:
        print("FORMAT:", e)
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
