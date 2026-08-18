#!/usr/bin/env python3

import importlib.util
import json
import os
import subprocess
import tempfile
import unittest
from pathlib import Path


SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "team_buffer.py"
SPEC = importlib.util.spec_from_file_location("team_buffer", SCRIPT)
team_buffer = importlib.util.module_from_spec(SPEC)
assert SPEC.loader
SPEC.loader.exec_module(team_buffer)

FULL_REVIEW_LANES = {
    "specification": "PASS",
    "correctness": "PASS",
    "architecture": "PASS",
    "security_and_data": "PASS",
    "tests_and_evidence": "PASS",
    "domain": "PASS",
}


def review_finding(finding_id, severity):
    return {
        "id": finding_id,
        "severity": severity,
        "file": "src/example.py",
        "location": "example:1",
        "evidence": "Observed failing behavior",
        "failure_mode": "Requirement is not met",
        "impact": "User-visible failure",
        "smallest_correction": "Adjust the affected branch",
        "confidence": "high",
    }


class TeamBufferTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.previous = os.environ.get("CODEX_HOME")
        os.environ["CODEX_HOME"] = str(Path(self.temp.name) / "codex")
        self.project = Path(self.temp.name) / "project"
        self.project.mkdir()

    def tearDown(self):
        if self.previous is None:
            os.environ.pop("CODEX_HOME", None)
        else:
            os.environ["CODEX_HOME"] = self.previous
        self.temp.cleanup()

    def test_init_and_compact_handoff(self):
        packet = self.project / "packet.json"
        packet.write_text(
            json.dumps(
                {
                    "objective": "Add pause menu",
                    "acceptance": ["Escape pauses the game"],
                    "scope": {"write": ["ui/"]},
                }
            ),
            encoding="utf-8",
        )
        args = type("Args", (), {"project": str(self.project), "domain": "game", "packet": str(packet)})
        created = team_buffer.new_task(args)
        self.assertEqual(created["objective"], "Add pause menu")
        self.assertTrue(created["task_id"].startswith("sol-"))
        stored = team_buffer.load_task(created["task_id"])
        self.assertEqual(stored["scope"]["write"], ["ui/"])

    def test_rejects_secret_fields(self):
        with self.assertRaises(ValueError):
            team_buffer.validate_payload({"api_key": "do-not-store"})
        with self.assertRaises(ValueError):
            team_buffer.validate_payload({"access_token": "do-not-store"})
        for key in (
            "openai_api_key",
            "stripe_api_key",
            "aws_access_key_id",
            "openaiApiKey",
            "stripeApiKey",
            "awsAccessKeyId",
            "accessToken",
            "clientSecret",
        ):
            with self.assertRaises(ValueError):
                team_buffer.validate_payload({"nested": {key: "do-not-store"}})
        with self.assertRaises(ValueError):
            team_buffer.validate_payload({"objective": "Bearer abcdefghijklmnopqrstuvwxyz123456"})

    def test_merge_and_record_agent(self):
        args = type("Args", (), {"project": str(self.project), "domain": "web", "packet": None})
        task_id = team_buffer.new_task(args)["task_id"]
        update_file = self.project / "architecture.json"
        update_file.write_text(json.dumps({"summary": "Thin route layer"}), encoding="utf-8")
        update_args = type(
            "Args",
            (),
            {
                "task_id": task_id,
                "section": "architecture",
                "input": str(update_file),
                "mode": "merge",
                "view": "handoff",
            },
        )
        updated = team_buffer.update_task(update_args)
        self.assertEqual(updated["architecture"]["summary"], "Thin route layer")
        agent_args = type("Args", (), {"task_id": task_id, "role": "coder", "agent_id": "agent-123"})
        team_buffer.record_agent(agent_args)
        self.assertEqual(team_buffer.load_task(task_id)["agents"]["coder"], "agent-123")

    def test_digest_changes_when_an_already_dirty_file_changes(self):
        subprocess.run(["git", "init", "-q"], cwd=self.project, check=True)
        subprocess.run(["git", "config", "user.email", "test@example.com"], cwd=self.project, check=True)
        subprocess.run(["git", "config", "user.name", "Test"], cwd=self.project, check=True)
        source = self.project / "source.txt"
        source.write_text("one\n", encoding="utf-8")
        subprocess.run(["git", "add", "source.txt"], cwd=self.project, check=True)
        subprocess.run(["git", "commit", "-qm", "initial"], cwd=self.project, check=True)
        source.write_text("two\n", encoding="utf-8")
        first = team_buffer.project_revision(self.project)["worktree_digest"]
        source.write_text("three\n", encoding="utf-8")
        second = team_buffer.project_revision(self.project)["worktree_digest"]
        self.assertNotEqual(first, second)

    def test_completion_requires_unchanged_independent_review_and_validation(self):
        args = type("Args", (), {"project": str(self.project), "domain": "general", "packet": None})
        task_id = team_buffer.new_task(args)["task_id"]
        for role, agent_id in (("coder", "coder-1"), ("reviewer", "reviewer-1")):
            team_buffer.record_agent(type("Args", (), {"task_id": task_id, "role": role, "agent_id": agent_id}))

        validation_file = Path(self.temp.name) / "validation.json"
        validation_file.write_text(json.dumps({"evidence": ["focused test passed"]}), encoding="utf-8")
        team_buffer.update_task(
            type(
                "Args",
                (),
                {
                    "task_id": task_id,
                    "section": "validation",
                    "input": str(validation_file),
                    "mode": "replace",
                    "view": "handoff",
                    "expected_digest": None,
                },
            )
        )
        review_file = Path(self.temp.name) / "review.json"
        review_file.write_text(
            json.dumps({"verdict": "PASS", "lanes": FULL_REVIEW_LANES, "findings": []}),
            encoding="utf-8",
        )
        digest = team_buffer.project_revision(self.project)["worktree_digest"]
        team_buffer.record_review(
            type(
                "Args",
                (),
                {"task_id": task_id, "input": str(review_file), "expected_digest": digest},
            )
        )
        finished = team_buffer.finish_task(
            type(
                "Args",
                (),
                {"task_id": task_id, "verdict": "complete", "summary": "Accepted"},
            )
        )
        self.assertEqual(finished["status"], "complete")

    def test_completion_rejects_missing_review_and_post_review_change(self):
        args = type("Args", (), {"project": str(self.project), "domain": "general", "packet": None})
        task_id = team_buffer.new_task(args)["task_id"]
        with self.assertRaisesRegex(ValueError, "distinct coder and reviewer"):
            team_buffer.finish_task(
                type(
                    "Args",
                    (),
                    {"task_id": task_id, "verdict": "complete", "summary": "Not reviewed"},
                )
            )

        for role, agent_id in (("coder", "coder-2"), ("reviewer", "reviewer-2")):
            team_buffer.record_agent(type("Args", (), {"task_id": task_id, "role": role, "agent_id": agent_id}))
        validation_file = Path(self.temp.name) / "validation-2.json"
        validation_file.write_text(json.dumps({"evidence": ["test passed"]}), encoding="utf-8")
        team_buffer.update_task(
            type(
                "Args",
                (),
                {
                    "task_id": task_id,
                    "section": "validation",
                    "input": str(validation_file),
                    "mode": "replace",
                    "view": "handoff",
                    "expected_digest": None,
                },
            )
        )
        review_file = Path(self.temp.name) / "review-2.json"
        review_file.write_text(
            json.dumps({"verdict": "PASS", "lanes": FULL_REVIEW_LANES, "findings": []}),
            encoding="utf-8",
        )
        digest = team_buffer.project_revision(self.project)["worktree_digest"]
        team_buffer.record_review(
            type("Args", (), {"task_id": task_id, "input": str(review_file), "expected_digest": digest})
        )
        (self.project / "changed-after-review.txt").write_text("changed", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "no longer matches"):
            team_buffer.finish_task(
                type(
                    "Args",
                    (),
                    {"task_id": task_id, "verdict": "complete", "summary": "Stale review"},
                )
            )

    def test_review_view_exposes_evidence_not_coder_conclusion(self):
        args = type("Args", (), {"project": str(self.project), "domain": "web", "packet": None})
        task_id = team_buffer.new_task(args)["task_id"]
        value = team_buffer.load_task(task_id)
        value["implementation"] = {
            "summary": "Coder says everything is correct",
            "changed_files": ["src/app.ts"],
            "diff_reference": "HEAD",
            "known_limitations": ["browser check unavailable"],
        }
        value["review"] = {"open_findings": [{"id": "R-1", "severity": "P2"}]}
        view = team_buffer.compact_view(value, "review")
        self.assertNotIn("implementation", view)
        self.assertNotIn("summary", view["change_evidence"])
        self.assertEqual(view["open_findings"][0]["id"], "R-1")

    def test_completion_rejects_missing_validation_bad_verdict_and_blocker(self):
        def reviewed_task(suffix, review_payload, with_validation):
            args = type("Args", (), {"project": str(self.project), "domain": "general", "packet": None})
            task_id = team_buffer.new_task(args)["task_id"]
            for role, agent_id in (("coder", f"coder-{suffix}"), ("reviewer", f"reviewer-{suffix}")):
                team_buffer.record_agent(
                    type("Args", (), {"task_id": task_id, "role": role, "agent_id": agent_id})
                )
            if with_validation:
                validation_file = Path(self.temp.name) / f"validation-{suffix}.json"
                validation_file.write_text(json.dumps({"evidence": ["test passed"]}), encoding="utf-8")
                team_buffer.update_task(
                    type(
                        "Args",
                        (),
                        {
                            "task_id": task_id,
                            "section": "validation",
                            "input": str(validation_file),
                            "mode": "replace",
                            "view": "handoff",
                            "expected_digest": None,
                        },
                    )
                )
            review_file = Path(self.temp.name) / f"review-{suffix}.json"
            review_file.write_text(json.dumps(review_payload), encoding="utf-8")
            digest = team_buffer.project_revision(self.project)["worktree_digest"]
            team_buffer.record_review(
                type("Args", (), {"task_id": task_id, "input": str(review_file), "expected_digest": digest})
            )
            return task_id

        missing_validation = reviewed_task(
            "no-validation", {"verdict": "PASS", "lanes": FULL_REVIEW_LANES, "findings": []}, False
        )
        with self.assertRaisesRegex(ValueError, "validation evidence"):
            team_buffer.finish_task(
                type(
                    "Args",
                    (),
                    {"task_id": missing_validation, "verdict": "complete", "summary": "No evidence"},
                )
            )

        bad_verdict = reviewed_task(
            "bad-verdict",
            {
                "verdict": "CHANGES_REQUIRED",
                "lanes": FULL_REVIEW_LANES,
                "findings": [review_finding("R-2", "P2")],
            },
            True,
        )
        with self.assertRaisesRegex(ValueError, "requires PASS"):
            team_buffer.finish_task(
                type(
                    "Args",
                    (),
                    {"task_id": bad_verdict, "verdict": "complete-with-risks", "summary": "Bad verdict"},
                )
            )

        blocker = reviewed_task(
            "blocker",
            {
                "verdict": "CHANGES_REQUIRED",
                "lanes": FULL_REVIEW_LANES,
                "findings": [review_finding("R-3", "P1")],
            },
            True,
        )
        with self.assertRaisesRegex(ValueError, "blocking review findings"):
            team_buffer.finish_task(
                type(
                    "Args",
                    (),
                    {"task_id": blocker, "verdict": "complete-with-risks", "summary": "Blocked"},
                )
            )

    def test_rejects_passing_verdict_with_failed_review_lanes(self):
        args = type("Args", (), {"project": str(self.project), "domain": "general", "packet": None})
        task_id = team_buffer.new_task(args)["task_id"]
        for role, agent_id in (("coder", "coder-fail"), ("reviewer", "reviewer-fail")):
            team_buffer.record_agent(type("Args", (), {"task_id": task_id, "role": role, "agent_id": agent_id}))
        failed_lanes = {name: "FAIL" for name in FULL_REVIEW_LANES}
        review_file = Path(self.temp.name) / "failed-lanes-review.json"
        review_file.write_text(
            json.dumps({"verdict": "PASS", "lanes": failed_lanes, "findings": []}), encoding="utf-8"
        )
        digest = team_buffer.project_revision(self.project)["worktree_digest"]
        with self.assertRaisesRegex(ValueError, "inconsistent"):
            team_buffer.record_review(
                type("Args", (), {"task_id": task_id, "input": str(review_file), "expected_digest": digest})
            )

    def test_rejects_closed_finding_without_closure_evidence(self):
        args = type("Args", (), {"project": str(self.project), "domain": "general", "packet": None})
        task_id = team_buffer.new_task(args)["task_id"]
        for role, agent_id in (("coder", "coder-close"), ("reviewer", "reviewer-close")):
            team_buffer.record_agent(type("Args", (), {"task_id": task_id, "role": role, "agent_id": agent_id}))
        finding = review_finding("R-closed", "P1")
        finding["status"] = "resolved"
        review_file = Path(self.temp.name) / "closed-without-evidence.json"
        review_file.write_text(
            json.dumps({"verdict": "PASS", "lanes": FULL_REVIEW_LANES, "findings": [finding]}),
            encoding="utf-8",
        )
        digest = team_buffer.project_revision(self.project)["worktree_digest"]
        with self.assertRaisesRegex(ValueError, "closure_evidence"):
            team_buffer.record_review(
                type("Args", (), {"task_id": task_id, "input": str(review_file), "expected_digest": digest})
            )

    def test_shipped_templates_round_trip_through_documented_commands(self):
        plugin = Path(__file__).resolve().parents[1]
        worker_template = json.loads((plugin / "templates" / "worker-report.json").read_text(encoding="utf-8"))
        review_template = json.loads((plugin / "templates" / "review-report.json").read_text(encoding="utf-8"))
        team_buffer.validate_section("implementation", worker_template)
        team_buffer.validate_section("review", review_template)

        args = type("Args", (), {"project": str(self.project), "domain": "general", "packet": None})
        task_id = team_buffer.new_task(args)["task_id"]
        for role, agent_id in (("coder", "coder-template"), ("reviewer", "reviewer-template")):
            team_buffer.record_agent(type("Args", (), {"task_id": task_id, "role": role, "agent_id": agent_id}))
        worker_file = Path(self.temp.name) / "worker-template.json"
        worker_file.write_text(json.dumps(worker_template), encoding="utf-8")
        team_buffer.update_task(
            type(
                "Args",
                (),
                {
                    "task_id": task_id,
                    "section": "implementation",
                    "input": str(worker_file),
                    "mode": "replace",
                    "view": "handoff",
                    "expected_digest": None,
                },
            )
        )
        review_file = Path(self.temp.name) / "review-template.json"
        review_file.write_text(json.dumps(review_template), encoding="utf-8")
        digest = team_buffer.project_revision(self.project)["worktree_digest"]
        recorded = team_buffer.record_review(
            type("Args", (), {"task_id": task_id, "input": str(review_file), "expected_digest": digest})
        )
        self.assertEqual(recorded["previous_reviewed_worktree_digest"], digest)


if __name__ == "__main__":
    unittest.main()
