#!/usr/bin/env python3
"""Contract tests for the public agent-task mode names."""

from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[1]


class AgentTaskSkillModesTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.skill = (ROOT / "skills" / "agent-task" / "SKILL.md").read_text(
            encoding="utf-8"
        )
        cls.initialization = (
            ROOT / "skills" / "agent-task" / "references" / "initialization.md"
        ).read_text(encoding="utf-8")
        cls.readme = (ROOT / "skills" / "README.md").read_text(encoding="utf-8")

    def test_initialization_mode_is_named_init(self) -> None:
        self.assertIn("- `init`: create a task artifact", self.skill)
        self.assertIn("For `init`, read", self.skill)
        self.assertIn("Use this reference only for `init`.", self.initialization)
        self.assertIn("| Initialize defect or enhancement | `init` |", self.readme)
        self.assertIn("### 1. Initialize a task", self.readme)
        self.assertIn("Use $agent-task in init mode.", self.readme)

    def test_legacy_start_mode_is_not_advertised(self) -> None:
        for document in (self.skill, self.initialization, self.readme):
            self.assertNotIn("`start`", document)
            self.assertNotIn("start mode", document)


if __name__ == "__main__":
    unittest.main()
