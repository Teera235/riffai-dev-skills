#!/usr/bin/env python3
"""Count the tests a runner actually executed, from its output.

A green exit code is not proof: a runner can exit 0 after running nothing (every test skipped,
`--passWithNoTests`, a Go package with no test files, a filter that matched nothing in a runner that
does not treat that as an error). This reads the summary lines of common runners and reports how
many tests ran, meaning passed + failed; skipped and deselected tests did not run.

Usage:
    pytest -q 2>&1 | tee /tmp/proof.txt
    python3 count_tests.py --min 3 < /tmp/proof.txt

Exit codes: 0 = at least --min tests ran (default 1); 1 = fewer ran; 2 = no runner summary found
(re-run verbosely, or count another way, and say so in the log).

Runners: pytest, unittest, jest, vitest, mocha, go test, cargo test, bun test.
"""
from __future__ import annotations

import argparse
import re
import sys
from dataclasses import dataclass

ANSI = re.compile(r"\x1b\[[0-9;]*[A-Za-z]")


@dataclass
class Count:
    runner: str
    ran: int
    passed: int = 0
    failed: int = 0
    skipped: int = 0

    def line(self) -> str:
        return f"{self.runner}: ran {self.ran} (passed {self.passed}, failed {self.failed}, skipped {self.skipped})"


def _num(pattern: str, text: str) -> int:
    return sum(int(m) for m in re.findall(pattern, text, re.MULTILINE))


def _pytest(text: str) -> Count | None:
    if re.search(r"\bno tests ran\b|\bcollected 0 items\b", text):
        skipped = _num(r"(\d+) skipped", text)
        return Count("pytest", 0, skipped=skipped)
    # The final summary line, e.g. "=== 3 passed, 2 skipped in 0.1s ===" or "3 passed, 1 failed in 0.2s".
    summary = [ln for ln in text.splitlines()
               if re.search(r"\d+ (passed|failed|skipped|errors?|xfailed|xpassed|deselected)\b", ln)
               and re.search(r"\bin [\d.]+s\b", ln) and "test result:" not in ln]
    if not summary:
        return None
    s = summary[-1]
    passed = _num(r"(\d+) passed", s) + _num(r"(\d+) xpassed", s)
    failed = _num(r"(\d+) failed", s) + _num(r"(\d+) errors?\b", s) + _num(r"(\d+) xfailed", s)
    return Count("pytest", passed + failed, passed, failed, _num(r"(\d+) skipped", s))


def _unittest(text: str) -> Count | None:
    m = re.findall(r"^Ran (\d+) tests? in ", text, re.MULTILINE)
    if not m:
        return None
    total = int(m[-1])
    skipped = _num(r"skipped=(\d+)", text)
    failed = _num(r"failures=(\d+)", text) + _num(r"errors=(\d+)", text)
    ran = max(total - skipped, 0)
    return Count("unittest", ran, max(ran - failed, 0), failed, skipped)


def _jest(text: str) -> Count | None:
    if re.search(r"No tests found", text):
        return Count("jest", 0)
    m = re.findall(r"^Tests:\s+(.+?)\s*$", text, re.MULTILINE)
    if not m:
        return None
    s = m[-1]
    passed, failed = _num(r"(\d+) passed", s), _num(r"(\d+) failed", s)
    return Count("jest", passed + failed, passed, failed, _num(r"(\d+) (?:skipped|todo|pending)", s))


def _vitest(text: str) -> Count | None:
    if re.search(r"No test files found", text):
        return Count("vitest", 0)
    m = re.findall(r"^\s*Tests\s+(.+?)\s*$", text, re.MULTILINE)
    if not m:
        return None
    s = m[-1]
    passed, failed = _num(r"(\d+) passed", s), _num(r"(\d+) failed", s)
    return Count("vitest", passed + failed, passed, failed, _num(r"(\d+) (?:skipped|todo)", s))


def _mocha(text: str) -> Count | None:
    p = re.findall(r"^\s*(\d+) passing\b", text, re.MULTILINE)
    f = re.findall(r"^\s*(\d+) failing\b", text, re.MULTILINE)
    if not p and not f:
        return None
    passed, failed = sum(map(int, p)), sum(map(int, f))
    return Count("mocha", passed + failed, passed, failed, _num(r"^\s*(\d+) pending\b", text))


def _bun(text: str) -> Count | None:
    if not re.search(r"^\s*Ran \d+ tests? across", text, re.MULTILINE):
        return None
    passed, failed = _num(r"^\s*(\d+) pass\b", text), _num(r"^\s*(\d+) fail\b", text)
    return Count("bun", passed + failed, passed, failed, _num(r"^\s*(\d+) skip\b", text))


def _cargo(text: str) -> Count | None:
    rows = re.findall(r"test result: \w+\. (\d+) passed; (\d+) failed; (\d+) ignored", text)
    if not rows:
        return None
    passed = sum(int(r[0]) for r in rows)
    failed = sum(int(r[1]) for r in rows)
    return Count("cargo", passed + failed, passed, failed, sum(int(r[2]) for r in rows))


def _go(text: str) -> Count | None:
    lines = [ln for ln in text.splitlines() if re.match(r"^(ok|FAIL|\?)\s+\S+", ln)]
    verbose_pass = len(re.findall(r"^\s*--- PASS:", text, re.MULTILINE))
    verbose_fail = len(re.findall(r"^\s*--- FAIL:", text, re.MULTILINE))
    verbose_skip = len(re.findall(r"^\s*--- SKIP:", text, re.MULTILINE))
    if verbose_pass or verbose_fail or verbose_skip:
        return Count("go", verbose_pass + verbose_fail, verbose_pass, verbose_fail, verbose_skip)
    if lines and all("[no test files]" in ln or "[no tests to run]" in ln for ln in lines):
        return Count("go", 0)
    if re.search(r"\[no tests to run\]", text) and not re.search(r"^ok\s+\S+\s+[\d.]+s\s*$", text, re.MULTILINE):
        return Count("go", 0)
    return None  # `ok pkg 0.1s` without -v says nothing about how many tests ran


PARSERS = [_pytest, _unittest, _jest, _vitest, _mocha, _bun, _cargo, _go]


def count(text: str) -> Count | None:
    """Return how many tests ran, or None when no known runner summary is in the text."""
    text = ANSI.sub("", text)
    for parse in PARSERS:
        c = parse(text)
        if c is not None:
            return c
    return None


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--min", type=int, default=1, help="tests this task needs to have run (default 1)")
    args = ap.parse_args()
    c = count(sys.stdin.read())
    if c is None:
        print("UNKNOWN: no test-runner summary found. Re-run verbosely (-v) or count the tests another way.")
        return 2
    print(c.line())
    if c.ran < args.min:
        print(f"NOT A PASS: {c.ran} test(s) ran, this task needs at least {args.min}.")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
