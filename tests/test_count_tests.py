"""count_tests.py must count what ran, not trust the exit code. Run: python -m unittest discover tests"""
import importlib.util
import subprocess
import sys
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "skills/riffai-dev-build/scripts/count_tests.py"
spec = importlib.util.spec_from_file_location("count_tests", SCRIPT)
ct = importlib.util.module_from_spec(spec)
sys.modules["count_tests"] = ct
spec.loader.exec_module(ct)


class Count(unittest.TestCase):
    def ran(self, text):
        c = ct.count(text)
        return None if c is None else (c.runner, c.ran, c.skipped)

    def test_pytest(self):
        self.assertEqual(self.ran("....\n4 passed in 0.03s\n"), ("pytest", 4, 0))
        self.assertEqual(self.ran("=== 3 passed, 1 skipped in 0.71s ==="), ("pytest", 3, 1))
        self.assertEqual(self.ran("1 failed, 2 passed, 1 error in 0.2s"), ("pytest", 4, 0))

    def test_pytest_nothing_ran(self):
        self.assertEqual(self.ran("s\n1 skipped in 0.00s\n"), ("pytest", 0, 1))
        self.assertEqual(self.ran("2 deselected in 0.01s"), ("pytest", 0, 0))
        self.assertEqual(self.ran("collected 0 items\n\n=== no tests ran in 0.01s ==="), ("pytest", 0, 0))

    def test_unittest_all_skipped_is_zero(self):
        text = "ss\n----------------------------------------------------------------------\nRan 2 tests in 0.000s\n\nOK (skipped=2)\n"
        self.assertEqual(self.ran(text), ("unittest", 0, 2))
        self.assertEqual(self.ran("Ran 5 tests in 0.1s\n\nFAILED (failures=1, skipped=1)"), ("unittest", 4, 1))

    def test_js_runners(self):
        self.assertEqual(self.ran("Tests:       1 failed, 2 passed, 3 total"), ("jest", 3, 0))
        self.assertEqual(self.ran("No tests found, exiting with code 0"), ("jest", 0, 0))
        self.assertEqual(self.ran(" Test Files  1 passed (1)\n      Tests  2 passed | 1 skipped (3)"), ("vitest", 2, 1))
        self.assertEqual(self.ran("No test files found, exiting with code 0"), ("vitest", 0, 0))
        self.assertEqual(self.ran("  2 passing (5ms)\n  1 pending\n"), ("mocha", 2, 1))
        self.assertEqual(self.ran(" 2 pass\n 0 fail\n 2 expect() calls\nRan 2 tests across 1 files. [10.00ms]"), ("bun", 2, 0))

    def test_go(self):
        self.assertEqual(self.ran("?   \texample.com/a\t[no test files]\n?   \texample.com/b\t[no test files]"), ("go", 0, 0))
        self.assertEqual(self.ran("=== RUN   TestA\n--- PASS: TestA (0.00s)\n--- SKIP: TestB (0.00s)\nok  \tx\t0.1s"), ("go", 1, 1))
        self.assertIsNone(self.ran("ok  \texample.com/a\t0.12s"))  # no count without -v

    def test_cargo(self):
        text = ("test result: ok. 3 passed; 0 failed; 1 ignored; 0 measured; 0 filtered out; finished in 0.00s\n"
                "test result: ok. 0 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 0.00s")
        self.assertEqual(self.ran(text), ("cargo", 3, 1))

    def test_ansi_and_unknown(self):
        self.assertEqual(self.ran("\x1b[32m2 passed\x1b[0m in 0.01s"), ("pytest", 2, 0))
        self.assertIsNone(self.ran("Build succeeded."))

    def test_cli_exit_codes(self):
        def cli(text, *args):
            return subprocess.run([sys.executable, str(SCRIPT), *args], input=text, capture_output=True, text=True).returncode
        self.assertEqual(cli("3 passed in 0.1s"), 0)
        self.assertEqual(cli("3 passed in 0.1s", "--min", "4"), 1)
        self.assertEqual(cli("1 skipped in 0.0s"), 1)
        self.assertEqual(cli("hello"), 2)


if __name__ == "__main__":
    unittest.main()
