"""Structural checks for the riffai-dev plugin. Run: python -m unittest discover tests"""
import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILL_LINE_BUDGET = 150
DESCRIPTION_MAX = 1024


def frontmatter(path: Path) -> dict:
    text = path.read_text(encoding="utf-8")
    assert text.startswith("---\n"), f"{path}: missing frontmatter"
    end = text.index("\n---", 4)
    meta = {}
    for line in text[4:end].splitlines():
        key, _, val = line.partition(":")
        meta[key.strip()] = val.strip()
    return meta


class PluginManifest(unittest.TestCase):
    def test_manifests_parse_and_versions_match(self):
        plugin = json.loads((ROOT / ".claude-plugin/plugin.json").read_text())
        market = json.loads((ROOT / ".claude-plugin/marketplace.json").read_text())
        self.assertEqual(plugin["name"], "riffai-dev")
        entry = market["plugins"][0]
        self.assertEqual(entry["name"], plugin["name"])
        self.assertEqual(entry["version"], plugin["version"])
        changelog = (ROOT / "CHANGELOG.md").read_text()
        self.assertIn(f"## {plugin['version']}", changelog)

    def test_hooks_json_points_at_existing_scripts(self):
        hooks = json.loads((ROOT / "hooks/hooks.json").read_text())["hooks"]
        for event in hooks.values():
            for group in event:
                for hook in group["hooks"]:
                    script = re.search(r"hooks/([\w.]+)", hook["command"]).group(1)
                    self.assertTrue((ROOT / "hooks" / script).is_file(), script)


class Skills(unittest.TestCase):
    skills = sorted((ROOT / "skills").glob("*/SKILL.md"))

    def test_seven_skills(self):
        self.assertEqual(len(self.skills), 7)

    def test_frontmatter_and_budget(self):
        for path in self.skills:
            meta = frontmatter(path)
            self.assertEqual(meta.get("name"), path.parent.name, path)
            self.assertTrue(0 < len(meta.get("description", "")) <= DESCRIPTION_MAX, path)
            self.assertNotIn("<", meta["description"], path)
            lines = path.read_text().count("\n")
            self.assertLessEqual(lines, SKILL_LINE_BUDGET, f"{path} has {lines} lines")

    def test_referenced_files_exist(self):
        for path in self.skills:
            for ref in re.findall(r"`(references/[\w./-]+)`", path.read_text()):
                self.assertTrue((path.parent / ref).is_file(), f"{path}: {ref}")

    def test_referenced_skills_and_agents_exist(self):
        skill_names = {p.parent.name for p in self.skills}
        agent_names = {p.stem for p in (ROOT / "agents").glob("*.md")}
        corpus = "".join(p.read_text() for p in list(self.skills) + list((ROOT / "commands").glob("*.md")))
        for name in set(re.findall(r"`(riffai-[a-z-]+)`", corpus)):
            self.assertTrue(name in skill_names or name in agent_names, f"unknown reference {name}")


class AgentsAndCommands(unittest.TestCase):
    def test_agents(self):
        agents = sorted((ROOT / "agents").glob("*.md"))
        self.assertEqual(len(agents), 6)
        for path in agents:
            meta = frontmatter(path)
            self.assertEqual(meta.get("name"), path.stem)
            self.assertTrue(meta.get("description"))
            self.assertNotIn("Write", meta.get("tools", ""), f"{path} reviewers must be read-only")
            self.assertNotIn("Edit", meta.get("tools", ""), f"{path} reviewers must be read-only")

    def test_commands(self):
        commands = sorted((ROOT / "commands").glob("*.md"))
        self.assertEqual({p.stem for p in commands},
                         {"dev", "spec", "build", "review", "ship", "learn", "autopilot", "setup", "new-project"})
        for path in commands:
            self.assertTrue(frontmatter(path).get("description"), path)
            self.assertIn("$ARGUMENTS", path.read_text(), path)


if __name__ == "__main__":
    unittest.main()


class ContextCost(unittest.TestCase):
    def test_skills_within_context_limits(self):
        import importlib.util
        spec = importlib.util.spec_from_file_location("skill_cost", ROOT / "scripts" / "skill_cost.py")
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        _, problems = mod.report()
        self.assertEqual(problems, [])

    def test_checker_flags_problems(self):
        import importlib.util, tempfile, shutil
        spec = importlib.util.spec_from_file_location("skill_cost", ROOT / "scripts" / "skill_cost.py")
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        d = Path(tempfile.mkdtemp())
        try:
            (d / "big").mkdir()
            (d / "big" / "SKILL.md").write_text("---\nname: big\ndescription: x\nmodel: haiku\n---\n" + "word " * 5000)
            _, problems = mod.report(d)
            self.assertTrue(any("non-standard" in p for p in problems), problems)
            self.assertTrue(any("tokens" in p for p in problems), problems)
        finally:
            shutil.rmtree(d, ignore_errors=True)
