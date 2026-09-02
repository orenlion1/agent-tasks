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


if __name__ == "__main__":
    unittest.main()
