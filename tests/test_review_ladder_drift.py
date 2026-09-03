#!/usr/bin/env python3
"""The severity ladder ships with the skill and stays identical to the repository copy."""

from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs" / "five-axis-review.md"
SKILL = ROOT / "skills" / "adlc-task" / "references" / "review.md"


class ReviewLadderDriftTest(unittest.TestCase):
    def test_skill_and_docs_copies_are_identical(self) -> None:
        self.assertEqual(DOCS.read_text(encoding="utf-8"), SKILL.read_text(encoding="utf-8"))

    def test_ladder_defines_every_severity_the_lifecycle_uses(self) -> None:
        text = SKILL.read_text(encoding="utf-8")
        for severity in ("Critical", "Required", "Optional/Consider", "Nit", "FYI"):
            with self.subTest(severity=severity):
                self.assertIn(f"**{severity}", text)
        self.assertIn("all Critical and Required findings are resolved", text)


if __name__ == "__main__":
    unittest.main()
