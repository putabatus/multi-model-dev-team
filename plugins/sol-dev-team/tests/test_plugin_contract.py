#!/usr/bin/env python3

import json
import unittest
from pathlib import Path


PLUGIN = Path(__file__).resolve().parents[1]
REPO = PLUGIN.parents[1]


class PluginContractTests(unittest.TestCase):
    def test_manifest_and_marketplace_names_match_folder(self):
        manifest = json.loads((PLUGIN / ".codex-plugin" / "plugin.json").read_text(encoding="utf-8"))
        marketplace = json.loads((REPO / ".agents" / "plugins" / "marketplace.json").read_text(encoding="utf-8"))
        entry = marketplace["plugins"][0]
        self.assertEqual(PLUGIN.name, "sol-dev-team")
        self.assertEqual(manifest["name"], PLUGIN.name)
        self.assertEqual(entry["name"], PLUGIN.name)
        self.assertEqual(entry["source"]["path"], "./plugins/sol-dev-team")

    def test_plugin_has_no_external_model_server(self):
        manifest = json.loads((PLUGIN / ".codex-plugin" / "plugin.json").read_text(encoding="utf-8"))
        self.assertNotIn("mcpServers", manifest)
        self.assertFalse((PLUGIN / ".mcp.json").exists())
        self.assertFalse((PLUGIN / "scripts" / "server.py").exists())
        self.assertFalse((PLUGIN / "scripts" / "setup.py").exists())

    def test_required_domain_entrypoints_exist(self):
        required = {
            "sol-dev-team",
            "godot-developer",
            "gameplay-developer",
            "interface-developer",
            "web-developer",
            "sol-debugger",
            "sol-full-review",
        }
        existing = {path.parent.name for path in (PLUGIN / "skills").glob("*/SKILL.md")}
        self.assertTrue(required.issubset(existing))

    def test_no_retired_provider_names_remain_in_plugin(self):
        retired = ("mimo", "qwen", "deepseek", "multi-model dev team")
        for path in PLUGIN.rglob("*"):
            if not path.is_file() or "__pycache__" in path.parts:
                continue
            if "tests" in path.parts:
                continue
            if path.suffix not in {".md", ".json", ".yaml", ".py"}:
                continue
            text = path.read_text(encoding="utf-8").lower()
            for name in retired:
                self.assertNotIn(name, text, f"retired provider reference in {path}")

    def test_main_router_points_to_real_skills(self):
        router = (PLUGIN / "skills" / "sol-dev-team" / "SKILL.md").read_text(encoding="utf-8")
        for name in (
            "godot-developer",
            "gameplay-developer",
            "interface-developer",
            "web-developer",
            "sol-debugger",
            "sol-full-review",
        ):
            self.assertIn(f"../{name}/SKILL.md", router)
            self.assertTrue((PLUGIN / "skills" / name / "SKILL.md").is_file())

    def test_packaged_read_only_agent_profiles(self):
        for name in ("sol_debugger", "sol_reviewer"):
            path = PLUGIN / "agent-profiles" / f"{name}.toml"
            profile = path.read_text(encoding="utf-8")
            self.assertIn(f'name = "{name}"', profile)
            self.assertIn('model = "gpt-5.6-sol"', profile)
            self.assertIn('sandbox_mode = "read-only"', profile)
        self.assertTrue((PLUGIN / "scripts" / "install_agent_profiles.py").is_file())


if __name__ == "__main__":
    unittest.main()
