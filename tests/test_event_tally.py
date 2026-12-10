"""event_tally.py: the event log is checked and counted, not only described. Run: python -m unittest discover tests"""
import importlib.util
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "skills/riffai-dev/scripts/event_tally.py"
spec = importlib.util.spec_from_file_location("event_tally", SCRIPT)
et = importlib.util.module_from_spec(spec)
spec.loader.exec_module(et)

GOOD = """run_id: x
2026-12-07 | AC-1 | add collector | pytest: 4 passed | next AC-2
2026-12-07 09:10 | STOP | reason=access | runner has no roles | unblock=owner grants roles | ref=T0
2026-12-07 11:40 | RESUME | reason=access | after=2h30m | ref=T0
2026-12-07 14:02 | CAUGHT | at=reviewer | sev=HIGH | hard link fails on mounted bucket | ref=T07
2026-12-07 15:00 | CAUGHT | at=preflight | provider feed silent since June
2026-12-09 10:15 | CAUGHT | at=escaped | area off by 2x | ref=run 2026-12-05
"""


class Tally(unittest.TestCase):
    def test_counts_by_gate_and_reason(self):
        caught, stops, paused, errors = et.tally(GOOD.splitlines())
        self.assertEqual(errors, [])
        self.assertEqual(dict(caught), {"reviewer": 1, "preflight": 1, "escaped": 1})
        self.assertEqual(dict(stops), {"access": 1})
        self.assertEqual(paused["access"], 150)

    def test_format_errors(self):
        bad = ["x | CAUGHT | at=somewhere | oops", "x | STOP | reason=access | no way out",
               "x | STOP | reason=vibes | unblock=later", "x | RESUME | reason=access | after=soon"]
        errors = et.tally(bad)[3]
        self.assertEqual(len(errors), 4, errors)

    def test_durations(self):
        self.assertEqual(et.minutes("45m"), 45)
        self.assertEqual(et.minutes("1d4h"), 1680)
        self.assertIsNone(et.minutes("soon"))

    def test_cli(self):
        with tempfile.NamedTemporaryFile("w", suffix=".md", delete=False) as f:
            f.write(GOOD)
        out = subprocess.run([sys.executable, str(SCRIPT), f.name], capture_output=True, text=True)
        self.assertEqual(out.returncode, 0, out.stdout)
        self.assertIn("caught at: preflight 1 · reviewer 1 · escaped 1 (total 3, escaped 1)", out.stdout)
        Path(f.name).write_text("x | STOP | reason=access | nothing")
        self.assertEqual(subprocess.run([sys.executable, str(SCRIPT), f.name], capture_output=True).returncode, 1)
        Path(f.name).unlink()

    def test_doc_examples_follow_the_format(self):
        for doc in ["skills/riffai-dev/references/event-log.md", "skills/riffai-dev-build/references/harness.md"]:
            errors = et.tally((ROOT / doc).read_text().splitlines())[3]
            self.assertEqual(errors, [], doc)


if __name__ == "__main__":
    unittest.main()
