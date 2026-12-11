"""check_tasks.py: a ticked task needs its proof, and T0 comes first. Run: python -m unittest discover tests"""
import importlib.util
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "skills/riffai-dev-build/scripts/check_tasks.py"
spec = importlib.util.spec_from_file_location("check_tasks", SCRIPT)
ct = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ct)

GOOD = """## Tasks
- [x] T0 Preflight | proof: preflight table
- [x] T1 Collector | covers: AC-1 | proof: pytest tests/test_collector.py: 6 passed
- [~] T2 Alert policy | proof pending: needs a live alert
- [ ] T3 Docs
## Traceability
"""


class CheckTasks(unittest.TestCase):
    def test_good_file(self):
        self.assertEqual(ct.check(GOOD), [])

    def test_ticked_without_proof(self):
        text = "- [x] T0 Preflight\n- [x] T20 Alert policy | covers: AC-9\n  note: alert-policy proof not run\n"
        errors = ct.check(text)
        self.assertEqual(len(errors), 1)
        self.assertIn("T20", errors[0])

    def test_thai_note(self):
        self.assertTrue(ct.check("- [x] T0 x\n- [x] T4 y\n  ยังไม่ได้รัน e2e\n"))

    def test_built_before_t0(self):
        errors = ct.check("- [ ] T0 Preflight\n- [x] T1 a\n- [x] T2 b\n")
        self.assertEqual(len(errors), 1)
        self.assertIn("T0", errors[0])

    def test_note_ends_at_next_heading(self):
        text = "- [x] T0 a\n- [x] T1 b\n## Notes\nT1 e2e not run on CI yet\n"
        self.assertEqual(ct.check(text), [])

    def test_template_tasks_pass(self):
        self.assertEqual(ct.check((ROOT / "skills/riffai-dev-spec/references/templates.md").read_text()), [])

    def test_cli(self):
        with tempfile.NamedTemporaryFile("w", suffix=".md", delete=False) as f:
            f.write(GOOD)
        self.assertEqual(subprocess.run([sys.executable, str(SCRIPT), f.name], capture_output=True).returncode, 0)
        Path(f.name).write_text("- [ ] T0 a\n- [x] T1 b\n")
        self.assertEqual(subprocess.run([sys.executable, str(SCRIPT), f.name], capture_output=True).returncode, 1)
        Path(f.name).unlink()


if __name__ == "__main__":
    unittest.main()
