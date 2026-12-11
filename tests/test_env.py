"""riffai-dev-env: stack file, toolbox, project bootstrap, autonomy profiles. Run: python -m unittest discover tests"""
import importlib.util
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "skills/riffai-dev-env/scripts"


def load(name):
    spec = importlib.util.spec_from_file_location(name, SCRIPTS / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


env_check = load("env_check")
new_project = load("new_project")

STACK = """# comment
[owner]
name = "T"
company = "acme"
[agent]
runs_on = "vm"   # trailing comment
[gcp]
dev_projects = ["dev-1", "dev-2"]
default_budget = 1200
billing_account = "000-111"
budget_alerts = [30, 100]
[tools]
required = ["git", "no-such-tool-xyz"]
[toolbox]
gitlab = "glab — keyring auth"
"""


class StackFile(unittest.TestCase):
    def test_parse_subset(self):
        s = env_check.parse_toml(STACK)
        self.assertEqual(s["agent"]["runs_on"], "vm")
        self.assertEqual(s["gcp"]["dev_projects"], ["dev-1", "dev-2"])
        self.assertEqual(s["gcp"]["default_budget"], 1200)
        self.assertEqual(s["gcp"]["budget_alerts"], [30, 100])

    def test_example_parses(self):
        s = env_check.parse_toml((ROOT / "skills/riffai-dev-env/references/stack.example.toml").read_text())
        for key in ("owner", "agent", "gcp", "gitlab", "tools", "toolbox"):
            self.assertIn(key, s)
        self.assertNotRegex(json.dumps(s).lower(), r"token\s*=|password|api_key\s*=")

    def test_missing_stack_points_to_setup(self):
        lines, ok = env_check.report({}, Path("."))
        self.assertFalse(ok)
        self.assertIn("/rd-setup", lines[0])


class Toolbox(unittest.TestCase):
    def test_project_entry_points(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d)
            (p / "Makefile").write_text("test:\n\tpytest\n.PHONY: test\nVAR := 1\nlint:\n\truff .\n")
            (p / "package.json").write_text(json.dumps({"scripts": {"dev": "vite", "e2e": "playwright test"}}))
            (p / "scripts").mkdir()
            (p / "scripts" / "fetch_tile.sh").write_text("")
            (p / "CLAUDE.md").write_text("# x\n## Toolbox\n- cloud_job.py run — jobs over 5 min\n## Other\n- not a tool\n")
            tools = env_check.project_tools(p)
        self.assertIn("make test | lint", tools)
        self.assertIn("npm run dev | e2e", tools)
        self.assertIn("scripts/: fetch_tile.sh", tools)
        self.assertIn("cloud_job.py run — jobs over 5 min", tools)
        self.assertNotIn("not a tool", tools)

    def test_report_flags_missing_tools_and_lists_toolbox(self):
        stack = env_check.parse_toml(STACK)
        stack.pop("gcp")  # no auth commands in unit tests
        lines, ok = env_check.report(stack, Path("."), fresh=True)
        self.assertFalse(ok)
        self.assertTrue(any("no-such-tool-xyz" in l for l in lines))
        self.assertIn("- gitlab: glab — keyring auth", lines)


class NewProject(unittest.TestCase):
    def test_plan(self):
        stack = env_check.parse_toml(STACK + '[gitlab]\nhost = "gl.example"\ngroup = "rnd"\n')
        cmds = [" ".join(c) for c in new_project.plan(stack, "river-watch")]
        self.assertTrue(cmds[0].startswith("glab repo create rnd/river-watch --private"))
        self.assertTrue(any("gs://acme-river-watch-data" in c and "--public-access-prevention" in c for c in cmds))
        self.assertTrue(any("--update-labels=project=river-watch" in c for c in cmds))
        budget = [c for c in cmds if "budgets create" in c][0]
        self.assertIn("--budget-amount=1200USD", budget)
        self.assertIn("--threshold-rule=percent=0.3", budget)

    def test_bad_name(self):
        with self.assertRaises(SystemExit):
            new_project.plan({}, "Bad_Name")

    def test_dry_run_creates_nothing(self):
        with tempfile.NamedTemporaryFile("w", suffix=".toml", delete=False) as f:
            f.write(STACK)
        out = subprocess.run([sys.executable, str(SCRIPTS / "new_project.py"), "demo-app"], capture_output=True,
                             text=True, env={**os.environ, "RIFFAI_DEV_STACK": f.name})
        Path(f.name).unlink()
        self.assertEqual(out.returncode, 0, out.stderr)
        self.assertIn("dry run: nothing created", out.stdout)


class Profiles(unittest.TestCase):
    def test_vm_profiles_deny_gates(self):
        cc = json.loads((ROOT / "profiles/claude-code/vm.settings.json").read_text())
        self.assertEqual(cc["permissions"]["defaultMode"], "bypassPermissions")
        self.assertEqual(cc["env"]["RIFFAI_DEV_GATE_MODE"], "deny")
        deny = " ".join(cc["permissions"]["deny"])
        for gate in ("git push * main", "glab mr merge", "gh pr merge", "terraform apply", "prod"):
            self.assertIn(gate, deny)
        oc = json.loads((ROOT / "profiles/opencode/vm.json").read_text())["permission"]["bash"]
        self.assertEqual(oc["*"], "allow")
        self.assertEqual(oc["glab mr merge*"], "deny")

    def test_mac_profile_asks_for_push_and_hides_secrets(self):
        cc = json.loads((ROOT / "profiles/claude-code/mac.settings.json").read_text())["permissions"]
        self.assertIn("Bash(git push*)", cc["ask"])
        self.assertIn("Read(~/.ssh/**)", cc["deny"])
        self.assertNotEqual(cc["defaultMode"], "bypassPermissions")

    def test_gate_guard_denies_in_full_auto(self):
        payload = json.dumps({"tool_name": "Bash", "tool_input": {"command": "git push origin main"}})
        out = subprocess.run([sys.executable, str(ROOT / "hooks/gate_guard.py")], input=payload, capture_output=True,
                             text=True, env={**os.environ, "RIFFAI_DEV_GATE_MODE": "deny"}).stdout
        self.assertEqual(json.loads(out)["hookSpecificOutput"]["permissionDecision"], "deny")


class SessionStartEnv(unittest.TestCase):
    def run_hook(self, **env):
        with tempfile.NamedTemporaryFile("w", suffix=".toml", delete=False) as f:
            f.write('[agent]\nruns_on = "mac"\n[toolbox]\njson = "jq"\n')
        out = subprocess.run([sys.executable, str(ROOT / "hooks/session_start.py")], input="{}", capture_output=True,
                             text=True, env={**os.environ, "RIFFAI_DEV_STACK": f.name, **env})
        Path(f.name).unlink()
        return json.loads(out.stdout)["hookSpecificOutput"]["additionalContext"]

    def test_env_block_shown(self):
        self.assertIn("- json: jq", self.run_hook())

    def test_env_block_off(self):
        self.assertNotIn("<riffai-env>", self.run_hook(RIFFAI_DEV_ENV="off"))


if __name__ == "__main__":
    unittest.main()
