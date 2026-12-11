#!/usr/bin/env python3
"""Lint a tasks.md: a ticked task must have its proof, and nothing is built before T0.

    python3 check_tasks.py docs/specs/<feature>/tasks.md

Fails (exit 1) when:
- a task is ticked `[x]` but its line or its note says the proof was not run, is pending, skipped or TODO
  (use `[~]` for "code done, proof pending");
- T0 (preflight) is unchecked while a later task is ticked.
A task block is the checkbox line plus the indented or non-checkbox lines under it, up to the next checkbox.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

BOX = re.compile(r"^\s*[-*]\s*\[( |x|X|~)\]\s*(T\d+)\b")
NOT_PROVEN = re.compile(
    r"(?i)\b(?:not (?:yet )?run|not (?:yet )?proven|proof (?:is )?pending|pending proof|unverified|skipped|todo|tbd)\b"
    r"|ยังไม่ได้(?:รัน|พิสูจน์|ทดสอบ)")


def blocks(lines: list[str]) -> list[tuple[int, str, str, str]]:
    """Return (line number, task id, state, text of the block)."""
    out, cur = [], None
    for n, line in enumerate(lines, 1):
        m = BOX.match(line)
        if m:
            if cur:
                out.append(cur)
            cur = [n, m.group(2), m.group(1).lower(), line]
        elif cur and line.strip() and not line.startswith("#"):
            cur[3] += "\n" + line
        elif cur and line.startswith("#"):
            out.append(cur)
            cur = None
    if cur:
        out.append(cur)
    return [tuple(b) for b in out]


def check(text: str) -> list[str]:
    errors = []
    tasks = blocks(text.splitlines())
    for n, tid, state, body in tasks:
        if state == "x":
            hit = NOT_PROVEN.search(body)
            if hit:
                errors.append(f"line {n}: {tid} is ticked but says {hit.group(0)!r}; prove it or mark it [~]")
    t0 = [t for t in tasks if t[1] == "T0"]
    later_done = [t[1] for t in tasks if t[1] != "T0" and t[2] == "x"]
    if t0 and t0[0][2] != "x" and later_done:
        errors.append(f"line {t0[0][0]}: T0 preflight is open while {', '.join(later_done[:5])}"
                      f"{' ...' if len(later_done) > 5 else ''} are ticked; T0 comes first")
    return errors


def main(argv: list[str]) -> int:
    if not argv:
        print(__doc__.strip())
        return 2
    errors = []
    for p in argv:
        errors += [f"{p}: {e}" for e in check(Path(p).read_text(encoding="utf-8"))]
    for e in errors:
        print(e)
    if not errors:
        print("ok")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
