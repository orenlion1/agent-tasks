#!/usr/bin/env python3
"""Contract for authority granted by a direct implement invocation."""

from pathlib import Path
import unittest


SKILL_ROOT = Path(__file__).resolve().parents[1]
SKILL = SKILL_ROOT / "SKILL.md"
IMPLEMENTATION = SKILL_ROOT / "references" / "implementation.md"
TASK_TEMPLATE = SKILL_ROOT / "assets" / "TASK.md"


class ImplementationAuthorityTest(unittest.TestCase):
    def test_direct_implement_grants_bounded_jira_and_git_authority(self) -> None:
        for document in (SKILL, IMPLEMENTATION, TASK_TEMPLATE):
            normalized = " ".join(document.read_text(encoding="utf-8").split())
            with self.subTest(document=document.relative_to(SKILL_ROOT)):
                self.assertIn("direct `implement` invocation", normalized)
                self.assertIn("Jira-write", normalized)
                self.assertIn("commit, push, and protected-merge authority", normalized)
                self.assertIn("without asking for separate authority", normalized)

    def test_implement_authority_excludes_deployment_and_protection_bypass(self) -> None:
        implementation = " ".join(
            IMPLEMENTATION.read_text(encoding="utf-8").split()
        )

        self.assertIn("does not grant release or deployment authority", implementation)
        self.assertIn("Never bypass", implementation)


if __name__ == "__main__":
    unittest.main()
