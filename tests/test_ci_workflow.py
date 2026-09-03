#!/usr/bin/env python3
"""Contract for the repository's merge-blocking test workflow."""

from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[1]
WORKFLOW = ROOT / ".github" / "workflows" / "tests.yml"
PULL_REQUEST_TEMPLATE = ROOT / ".github" / "pull_request_template.md"


class CiWorkflowTest(unittest.TestCase):
    def test_both_suites_run_for_pull_requests_and_main_pushes(self) -> None:
        text = WORKFLOW.read_text(encoding="utf-8")
        self.assertIn("pull_request:", text)
        self.assertIn("push:", text)
        self.assertIn("main", text)
        self.assertNotIn("paths:", text)
        self.assertNotIn("paths-ignore:", text)
        self.assertIn('python3 -m unittest discover -s tests -p "test_*.py"', text)
        self.assertIn(
            'python3 -m unittest discover -s skills/agent-task/tests -p "test_*.py"',
            text,
        )

    def test_contract_edits_require_eval_evidence_or_a_reason(self) -> None:
        text = PULL_REQUEST_TEMPLATE.read_text(encoding="utf-8")
        self.assertIn("skills/agent-task/SKILL.md", text)
        self.assertIn("skills/agent-task/references/", text)
        self.assertIn("docs/reviews/evals/", text)
        self.assertIn("reason", text.lower())


if __name__ == "__main__":
    unittest.main()
