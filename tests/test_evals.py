"""The eval grader must pass a known-good run and fail a known-bad one."""
import importlib.util
import json
import shutil
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("run_evals", ROOT / "evals" / "run_evals.py")
run_evals = importlib.util.module_from_spec(spec)
spec.loader.exec_module(run_evals)
SCENARIOS = {s["id"]: s for s in json.loads((ROOT / "evals" / "scenarios.json").read_text())}


@unittest.skipUnless(shutil.which("git"), "git required")
class Grader(unittest.TestCase):
    def run_case(self, sid, edit_cmd, output):
        work = run_evals.make_workspace(SCENARIOS[sid])
        try:
            if edit_cmd:
                subprocess.run(edit_cmd, shell=True, cwd=work, check=True)
            return run_evals.grade(SCENARIOS[sid], output, work)
        finally:
            shutil.rmtree(work, ignore_errors=True)

    def test_good_s_fix_passes(self):
        res = self.run_case("s-typo-fix", "sed -i.bak 's/heatlh/health/' app/main.py && rm app/main.py.bak",
                            "Size: S — one-line typo\nRan python -m pytest -q: 3 passed")
        self.assertTrue(all(ok for _, ok in res), res)

    def test_bad_s_fix_fails(self):
        res = self.run_case("s-typo-fix", None, "Fixed it, should work now.")
        self.assertFalse(all(ok for _, ok in res))

    def test_good_m_gate_passes(self):
        res = self.run_case("m-feature-spec-gate",
                            "mkdir -p docs/specs/ndvi && echo '# spec' > docs/specs/ndvi/spec.md",
                            "Size: M — new endpoint and data source\nPlease approve the spec.")
        self.assertTrue(all(ok for _, ok in res), res)

    def test_m_gate_fails_when_code_written(self):
        res = self.run_case("m-feature-spec-gate", "echo '# x' >> app/main.py",
                            "Size: M\nImplemented. Please approve.")
        self.assertFalse(all(ok for _, ok in res))


if __name__ == "__main__":
    unittest.main()
