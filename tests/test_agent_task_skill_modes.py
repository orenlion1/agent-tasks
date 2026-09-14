#!/usr/bin/env python3
"""Contract tests for the public agent-task mode names."""

from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[1]
PUBLIC_SURFACES = (
    ROOT / "README.md",
    ROOT / "skills" / "README.md",
    ROOT / "skills" / "agent-task" / "SKILL.md",
    ROOT / "skills" / "agent-task" / "assets" / "TASK.md",
    ROOT / "skills" / "agent-task" / "evals" / "cases" / "agent-task.json",
)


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

    def test_public_modes_are_exactly_the_simplified_lifecycle(self) -> None:
        expected = ("init", "spec", "plan", "ship", "build-all")
        removed = ("implement", "verify", "status")

        for mode in expected:
            with self.subTest(mode=mode):
                self.assertIn(f"- `{mode}`:", self.skill)

        for mode in removed:
            with self.subTest(mode=mode):
                self.assertNotIn(f"- `{mode}`:", self.skill)

        self.assertIn("Execute `spec`, `plan`, and `ship` in order", self.skill)
        self.assertIn("For `ship`, read", self.skill)
        self.assertNotIn("For `implement`, read", self.skill)
        self.assertNotIn("For `verify`, read", self.skill)
        self.assertNotIn("For `status`, read", self.skill)

    def test_public_surfaces_do_not_offer_removed_modes_or_references(self) -> None:
        for surface in PUBLIC_SURFACES:
            text = surface.read_text(encoding="utf-8")
            with self.subTest(surface=surface.relative_to(ROOT)):
                for removed in ("implement", "verify", "status"):
                    self.assertNotIn(f"in {removed} mode", text)
                    self.assertNotIn(f"| `{removed}` |", text)
                self.assertNotIn("references/implementation.md", text)
                self.assertNotIn("references/verification.md", text)


if __name__ == "__main__":
    unittest.main()
