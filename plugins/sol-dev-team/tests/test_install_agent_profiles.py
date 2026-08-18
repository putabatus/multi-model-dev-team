#!/usr/bin/env python3

import importlib.util
import tempfile
import unittest
from pathlib import Path


SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "install_agent_profiles.py"
SPEC = importlib.util.spec_from_file_location("install_agent_profiles", SCRIPT)
installer = importlib.util.module_from_spec(SPEC)
assert SPEC.loader
SPEC.loader.exec_module(installer)


class AgentProfileInstallerTests(unittest.TestCase):
    def test_installs_profiles_without_overwriting_existing_files(self):
        with tempfile.TemporaryDirectory() as temporary:
            destination = Path(temporary) / "agents"
            first = installer.install(destination)
            self.assertEqual({item["status"] for item in first}, {"installed"})
            verified = installer.install(destination)
            self.assertEqual({item["status"] for item in verified}, {"verified-existing"})
            reviewer = destination / "sol_reviewer.toml"
            reviewer.write_text("user-owned\n", encoding="utf-8")
            conflicted = installer.install(destination)
            statuses = {item["profile"]: item["status"] for item in conflicted}
            self.assertEqual(statuses["sol_reviewer.toml"], "conflict-existing")
            self.assertEqual(statuses["sol_debugger.toml"], "verified-existing")
            self.assertEqual(reviewer.read_text(encoding="utf-8"), "user-owned\n")


if __name__ == "__main__":
    unittest.main()
