#!/usr/bin/env python3
"""Context cost of the plugin's skills, like Claude Code's /skill-doctor but for any host (OpenCode too).

  python3 scripts/skill_cost.py          # table + checks; exit 1 if a limit is broken

What it checks (from code.claude.com/docs/en/skills, Dec 2026):
- frontmatter uses only Agent Skills standard keys, so the same files load in Claude Code, OpenCode and
  claude.ai uploads (packaging fails on any other key)
- description <= 1,536 characters (the listing truncates there); every description is in context every turn
- body <= 5,000 tokens: after auto-compaction Claude Code re-attaches only the first 5,000 tokens of a skill,
  so anything past that is silently lost mid-task
Tokens are estimated as characters / 4, which is close for English Markdown.
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STANDARD_KEYS = {"name", "description", "license", "compatibility", "metadata", "allowed-tools"}
DESCRIPTION_MAX = 1536
BODY_TOKENS_MAX = 5000
BODY_TOKENS_WARN = 4000


def parse(path: Path) -> tuple[dict, str]:
    text = path.read_text(encoding="utf-8")
    end = text.index("\n---", 4)
    meta = {}
    for line in text[4:end].splitlines():
        if line and not line.startswith((" ", "\t")) and ":" in line:
            key, _, val = line.partition(":")
            meta[key.strip()] = val.strip()
    return meta, text[end + 4:]


def tokens(text: str) -> int:
    return round(len(text) / 4)


def report(skills_dir: Path = ROOT / "skills") -> tuple[list[str], list[str]]:
    """Return (table lines, problems)."""
    lines = [f"{'skill':<22}{'desc chars':>11}{'body tokens':>13}  refs", "-" * 56]
    problems: list[str] = []
    total_desc = total_body = 0
    for path in sorted(skills_dir.glob("*/SKILL.md")):
        meta, body = parse(path)
        name = path.parent.name
        desc, body_t = len(meta.get("description", "")), tokens(body)
        refs = len(list((path.parent / "references").glob("*.md"))) if (path.parent / "references").is_dir() else 0
        total_desc += desc
        total_body += body_t
        flag = "  <- near the 5,000 limit" if BODY_TOKENS_WARN < body_t <= BODY_TOKENS_MAX else ""
        lines.append(f"{name:<22}{desc:>11}{body_t:>13}  {refs}{flag}")
        extra = sorted(set(meta) - STANDARD_KEYS)
        if extra:
            problems.append(f"{name}: non-standard frontmatter keys {extra} (packaging and other hosts reject them)")
        if desc > DESCRIPTION_MAX:
            problems.append(f"{name}: description {desc} chars > {DESCRIPTION_MAX} (truncated in the listing)")
        if body_t > BODY_TOKENS_MAX:
            problems.append(f"{name}: body ~{body_t} tokens > {BODY_TOKENS_MAX}; move detail to references/ "
                            "(only the first 5,000 tokens survive compaction)")
    lines.append("-" * 56)
    lines.append(f"{'always loaded':<22}{total_desc:>11}{'':>13}  (descriptions, every turn: ~{tokens('x' * total_desc)} tokens)")
    lines.append(f"{'all bodies':<22}{'':>11}{total_body:>13}  (only when invoked)")
    return lines, problems


def main() -> int:
    lines, problems = report()
    print("\n".join(lines))
    for p in problems:
        print("PROBLEM:", p)
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
