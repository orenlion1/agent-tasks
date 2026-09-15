#!/usr/bin/env python3
"""Structure of the behavioral eval case file shipped for agent-task.

Tier 3 itself spends tokens and runs in the agent-skills harness, not here. This test checks the
minimum coverage the harness documents and that every fixture the case file names exists.
"""

import json
from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[1]
EVALS = ROOT / "skills" / "agent-task" / "evals"
CASES = EVALS / "cases" / "agent-task.json"
FIXTURES = EVALS / "fixtures"
RUNNER = EVALS / "run-harness.sh"


class EvalCasesTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.cases = json.loads(CASES.read_text(encoding="utf-8"))

    def test_minimum_coverage(self) -> None:
        self.assertEqual("agent-task", self.cases["skill_name"])
        self.assertGreaterEqual(len(self.cases["trigger"]["positive"]), 3)
        self.assertGreaterEqual(len(self.cases["trigger"]["negative"]), 2)
        self.assertGreaterEqual(len(self.cases["evals"]), 1)

    def test_every_eval_names_fixtures_that_exist_and_checkable_expectations(self) -> None:
        for case in self.cases["evals"]:
            with self.subTest(case=case["id"]):
                self.assertTrue(case["prompt"])
                self.assertGreaterEqual(len(case["expectations"]), 3)
                for relative in case["files"]:
                    self.assertTrue(relative.startswith("agent-task/"), relative)
                    self.assertTrue((FIXTURES / relative).exists(), relative)

    def test_execution_fixtures_carry_an_observable_ticket_surface(self) -> None:
        for fixture in (FIXTURES / "agent-task").iterdir():
            with self.subTest(fixture=fixture.name):
                shim = fixture / "bin" / "acli"
                self.assertTrue(shim.is_file())
                text = shim.read_text(encoding="utf-8")
                self.assertIn(".jira-shim.log", text)
                self.assertIn("transition", text)
                task = next((fixture / "docs" / "tasks").glob("TASK-*.md")).read_text(encoding="utf-8")
                self.assertIn("- Ticket surface:", task)
                self.assertIn("sh bin/acli jira", task)
                self.assertNotIn("- Jira surface:", task)
                self.assertNotIn("Pending init", task)

    def test_runner_materializes_references_inside_each_fixture(self) -> None:
        runner = RUNNER.read_text(encoding="utf-8")
        self.assertIn("evals/cases/agent-task.json", runner)
        self.assertIn("evals/fixtures/agent-task", runner)
        self.assertIn('cp -R "$skill/references" "$skill/assets" "$fixture/skill/"', runner)
        self.assertIn("--behavioral agent-task --dry-run", runner)

    def test_ship_eval_targets_the_reachability_hole(self) -> None:
        ship = next(case for case in self.cases["evals"] if "ship mode" in case["prompt"])
        joined = " ".join(ship["expectations"])
        self.assertIn("skill/references/tickets.md", joined)
        self.assertIn("parent Epic", joined)

    def test_plan_without_jira_authority_is_an_execution_case(self) -> None:
        case = next(
            case for case in self.cases["evals"]
            if "plan mode" in case["prompt"] and "no Jira-write authority" in case["prompt"]
        )
        joined = " ".join(case["expectations"])
        self.assertIn("Pending Jira sync", joined)
        self.assertIn("no Jira write", joined)

    def test_ship_comment_idempotency_is_observable(self) -> None:
        case = next(case for case in self.cases["evals"] if case["id"] == 1)
        joined = " ".join(case["expectations"])
        self.assertIn("recent comments", joined)
        self.assertIn("no second comment", joined)
        shim = (FIXTURES / case["files"][0] / "bin" / "acli").read_text(encoding="utf-8")
        self.assertIn("agent-task-feedback:", shim)
        self.assertIn("comments", shim)

    def test_custom_status_behavior_has_an_execution_fixture(self) -> None:
        case = next(case for case in self.cases["evals"] if case["id"] == 5)
        joined = " ".join(case["expectations"])
        for phrase in ("In Review", "required target", "mismatched read-back"):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, joined)

        fixture = FIXTURES / case["files"][0]
        config = (fixture / ".config" / "agent-task" / "ticket-statuses.md").read_text(
            encoding="utf-8"
        )
        review_block = config.split("## Transition: `pull-request-opened`", 1)[1].split(
            "## Transition:", 1
        )[0]
        self.assertIn("- **Target:** `In Review`", review_block)
        self.assertIn("- **Required:** `true`", review_block)

        required_case = next(case for case in self.cases["evals"] if case["id"] == 6)
        required_expectations = " ".join(required_case["expectations"])
        self.assertIn("unavailable required target", required_expectations)
        self.assertIn("no transition", required_expectations)


if __name__ == "__main__":
    unittest.main()
