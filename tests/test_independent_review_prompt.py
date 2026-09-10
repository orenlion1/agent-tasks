#!/usr/bin/env python3
"""Contract for the independent review prompt.

The prompt's value rests on one structural property: the reviewer reconstructs the
repository's intent from the contracts before reading the README's account of it. A
well-meaning edit that reorders those passes, or that seeds findings, would leave a
prompt that still reads well and no longer produces an independent review.
"""

from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[1]
PROMPT = ROOT / "docs" / "reviews" / "INDEPENDENT-REVIEW-PROMPT.md"


class IndependentReviewPromptTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.text = PROMPT.read_text(encoding="utf-8")
        cls.flat = " ".join(cls.text.split())

    def test_contracts_are_read_before_the_readme(self) -> None:
        pass_one = self.text.index("**Pass 1")
        pass_two = self.text.index("**Pass 2")
        self.assertLess(pass_one, pass_two)

        first_pass = self.text[pass_one:pass_two]
        self.assertIn("skills/agent-task/SKILL.md", first_pass)
        self.assertIn("Do not open `README.md`", first_pass)

    def test_the_readme_is_treated_as_subject_not_evidence(self) -> None:
        self.assertIn("The README is under review, not evidence", self.flat)
        self.assertIn("Assertion is not enforcement", self.flat)

    def test_scope_is_enumerated_from_git_rather_than_a_fixed_list(self) -> None:
        self.assertIn("`git ls-files` is the authoritative inventory", self.flat)

    def test_removed_sources_are_not_part_of_review_scope(self) -> None:
        for removed in (
            "agentic-development-lifecycle-fluency.pptx",
            "git lfs pull",
            "docs/archive",
            "EXPLORATION-PLAN.md",
        ):
            with self.subTest(removed=removed):
                self.assertNotIn(removed, self.flat)

    def test_the_deliverable_demands_located_and_severity_ranked_findings(self) -> None:
        self.assertIn("Cite `path:line` for every finding", self.flat)
        for severity in ("Critical", "Required", "Optional/Consider", "Nit", "FYI"):
            with self.subTest(severity=severity):
                self.assertIn(severity, self.flat)
        self.assertIn("Coverage statement", self.flat)

    def test_the_ordering_and_no_seeding_rationale_is_recorded(self) -> None:
        self.assertIn("Pass 1 / Pass 2 ordering is load-bearing", self.flat)
        self.assertIn("No findings are seeded, deliberately", self.flat)


if __name__ == "__main__":
    unittest.main()
