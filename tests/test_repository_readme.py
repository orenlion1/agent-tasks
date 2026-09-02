#!/usr/bin/env python3
"""Contract for the repository's public workflow overview."""

from pathlib import Path
import unittest


README = Path(__file__).resolve().parents[1] / "README.md"


class RepositoryReadmeTest(unittest.TestCase):
    def test_describes_agent_skill_orchestration_and_supported_tracker(self) -> None:
        text = README.read_text(encoding="utf-8")

        self.assertIn("Agent Skills", text)
        self.assertIn("$agent-skills:using-agent-skills", text)
        self.assertIn("skills/adlc-task/SKILL.md", text)
        self.assertIn("skills/README.md", text)

        for mode in ("init", "spec", "plan", "implement", "verify", "build-all"):
            with self.subTest(mode=mode):
                self.assertIn(f"`{mode}`", text)

        self.assertIn("Atlassian Jira is the only currently supported bug tracker", text)

    def test_explains_the_problems_the_lifecycle_addresses(self) -> None:
        text = README.read_text(encoding="utf-8")

        self.assertIn("## The problem", text)
        self.assertIn("## The approach", text)
        self.assertIn("| Failure mode | ADLC control | Evidence expected |", text)

        for failure_mode in (
            "Building the wrong behavior",
            "Large, tangled changes",
            "Tests written after assumptions harden",
            "Passing tests hide broader defects",
            "Concurrent work is overwritten",
            "Merge is mistaken for deployment",
        ):
            with self.subTest(failure_mode=failure_mode):
                self.assertIn(failure_mode, text)

    def test_states_the_bounded_autonomy_and_shipment_contracts(self) -> None:
        text = README.read_text(encoding="utf-8")

        self.assertIn("chain of evidence, not a sequence of prompts", text)
        self.assertIn("## Merge is not shipment", text)
        self.assertIn("docs/five-axis-review.md", text)

        for axis in (
            "correctness",
            "readability and simplicity",
            "architecture",
            "security",
            "performance",
        ):
            with self.subTest(axis=axis):
                self.assertIn(axis, text)


if __name__ == "__main__":
    unittest.main()
