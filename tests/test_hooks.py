"""Behaviour tests for the hook scripts. Run: python -m unittest discover tests"""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HOOKS = Path(__file__).resolve().parents[1] / "hooks"


def run(script: str, stdin: str = "", env: dict | None = None) -> str:
    full_env = {**os.environ, **(env or {})}
    out = subprocess.run([sys.executable, str(HOOKS / script)], input=stdin, capture_output=True,
                         text=True, env=full_env, timeout=10)
    assert out.returncode == 0, out.stderr
    return out.stdout


def guard(command: str, cwd: str | None = None, **env) -> str | None:
    payload = {"tool_name": "Bash", "tool_input": {"command": command}}
    if cwd:
        payload["cwd"] = cwd
    out = run("gate_guard.py", json.dumps(payload), env)
    if not out.strip():
        return None
    data = json.loads(out)["hookSpecificOutput"]
    assert data["permissionDecision"] == "ask"
    return data["permissionDecisionReason"]


class GateGuard(unittest.TestCase):
    must_ask = [
        "git push origin main",
        "git push origin HEAD:main",
        "git push -u origin master",
        "git push --force origin feat/x",
        "git push -f",
        "gcloud run deploy api --image x --region asia-southeast1 --project riffai-prod",
        "gcloud run services update api-prod --region asia-southeast1",
        "terraform apply -auto-approve",
        "terraform destroy",
        "psql $DB -c 'DROP TABLE plots'",
        "psql $DB -c \"DELETE FROM plots\"",
        "gsutil -m rm -r gs://riffai-data/raw",
        "gcloud storage rm --recursive gs://bucket/x",
        "alembic upgrade head --x env=prod",
        "kubectl --context prod apply -f deploy.yaml",
        "git push origin +main",
        "git push origin +feat/x",
        "psql $DB -c \"DELETE FROM public.plots\"",
        "psql $DB -c 'DELETE FROM plots'",
        "psql $DB -c 'TRUNCATE plots'",
        "gcloud run deploy api --image x --project riffai-prd",
        "gcloud run deploy api --image x --project=riffai-production",
        "bq rm -r -f riffai:prod_ds",
        "gcloud sql databases delete plots --instance riffai-db",
        "gsutil rb gs://riffai-old",
        "gcloud storage buckets delete gs://riffai-old",
        "cd app && alembic upgrade head  # ENV=prod",
    ]
    must_pass = [
        "git push origin feat/plot-ndvi",
        "git push -u origin fix/maintenance-banner",
        "git status",
        "gcloud run deploy api --image x --region asia-southeast1 --project riffai-dev",
        "terraform plan",
        "psql $DB -c \"DELETE FROM plots WHERE id = 3\"",
        "pytest tests/ -q",
        "echo mainline",
        "gcloud run deploy product-api --image x --region asia-southeast1 --project riffai-dev",
        "grep -r 'DELETE FROM plots WHERE' app/",
    ]

    def test_asks_on_gate_commands(self):
        for cmd in self.must_ask:
            with self.subTest(cmd=cmd):
                self.assertIsNotNone(guard(cmd), cmd)

    def test_passes_normal_commands(self):
        for cmd in self.must_pass:
            with self.subTest(cmd=cmd):
                self.assertIsNone(guard(cmd), cmd)

    def test_bare_push_on_main_asks(self):
        with tempfile.TemporaryDirectory() as tmp:
            git = lambda *a: subprocess.run(["git", "-C", tmp, *a], check=True, capture_output=True)
            git("init", "-q", "-b", "main")
            git("-c", "user.email=t@t", "-c", "user.name=t", "commit", "-q", "--allow-empty", "-m", "x")
            for cmd in ("git push", "git push origin", "git push -u origin HEAD", "git status && git push"):
                with self.subTest(cmd=cmd):
                    self.assertIsNotNone(guard(cmd, cwd=tmp), cmd)
            git("checkout", "-q", "-b", "feat/x")
            self.assertIsNone(guard("git push -u origin HEAD", cwd=tmp))

    def test_can_be_disabled(self):
        self.assertIsNone(guard("terraform apply", RIFFAI_DEV_GUARD="off"))

    def test_ignores_bad_input(self):
        self.assertEqual(run("gate_guard.py", "not json").strip(), "")


class MergeGate(unittest.TestCase):
    def test_mr_merge_asks(self):
        for cmd in ["glab mr merge 7", "gh pr merge 1 --squash", "gh api -X PUT repos/a/b/pulls/1/merge",
                    "curl -X PUT https://gitlab.example/api/v4/projects/48/merge_requests/7/merge"]:
            self.assertIn("pipeline", guard(cmd) or "", cmd)

    def test_reading_an_mr_passes(self):
        for cmd in ["glab mr view 7", "gh pr view 1", "glab ci status -b feat/x"]:
            self.assertIsNone(guard(cmd), cmd)


class SessionStart(unittest.TestCase):
    def context(self, project: Path) -> str:
        out = json.loads(run("session_start.py", env={"CLAUDE_PROJECT_DIR": str(project)}))
        self.assertEqual(out["hookSpecificOutput"]["hookEventName"], "SessionStart")
        return out["hookSpecificOutput"]["additionalContext"]

    def test_rules_without_lessons(self):
        with tempfile.TemporaryDirectory() as tmp:
            ctx = self.context(Path(tmp))
            self.assertIn("Size: S|M|L", ctx)
            self.assertNotIn("<repo-lessons>", ctx)

    def test_lists_lessons(self):
        with tempfile.TemporaryDirectory() as tmp:
            lessons = Path(tmp) / "docs" / "lessons"
            lessons.mkdir(parents=True)
            (lessons / "2026-12-05-cloud-run-timeout.md").write_text(
                "---\narea: ingest\napplies_when: running a backfill as a Cloud Run job\n---\n"
                "# Set --task-timeout on Cloud Run backfill jobs\n")
            (Path(tmp) / "docs" / "lessons.md").write_text("- 2026-11-01: S2 baseline 04.00 adds 1000 DN\n")
            ctx = self.context(Path(tmp))
            self.assertIn("Set --task-timeout on Cloud Run backfill jobs", ctx)
            self.assertIn("when: running a backfill", ctx)
            self.assertIn("S2 baseline 04.00", ctx)


if __name__ == "__main__":
    unittest.main()


def count_guard(command: str, output: str, **env) -> dict | None:
    payload = {"tool_name": "Bash", "tool_input": {"command": command},
               "tool_response": {"stdout": output, "stderr": ""}}
    out = run("test_count_guard.py", json.dumps(payload), env)
    return json.loads(out) if out.strip() else None


class TestCountGuard(unittest.TestCase):
    def test_zero_tests_is_blocked(self):
        res = count_guard("python -m pytest -q tests/test_area.py", "s\n1 skipped in 0.00s\n")
        self.assertEqual(res["decision"], "block")
        self.assertIn("ran 0", res["reason"])

    def test_unittest_all_skipped_exit_zero_is_blocked(self):
        res = count_guard("python3 -m unittest discover", "Ran 2 tests in 0.000s\n\nOK (skipped=2)\n")
        self.assertEqual(res["decision"], "block")

    def test_skipped_tests_get_a_note(self):
        res = count_guard("pytest -q", "3 passed, 1 skipped in 0.71s")
        self.assertIn("skipped", res["hookSpecificOutput"]["additionalContext"])

    def test_clean_pass_is_silent(self):
        self.assertIsNone(count_guard("npm test", "Tests:       3 passed, 3 total"))

    def test_non_test_command_is_silent(self):
        self.assertIsNone(count_guard("ls -la", "1 skipped in 0.00s"))

    def test_unknown_output_is_silent(self):
        self.assertIsNone(count_guard("go test ./...", "ok  \texample.com/a\t0.12s"))

    def test_off_switch(self):
        self.assertIsNone(count_guard("pytest", "1 skipped in 0.0s", RIFFAI_DEV_TESTCOUNT="off"))

    def test_bad_stdin_is_silent(self):
        self.assertEqual(run("test_count_guard.py", "not json").strip(), "")
