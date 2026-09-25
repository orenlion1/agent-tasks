#!/usr/bin/env python3
"""Keep pull-request reviewer requirements in repository policy."""

from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[1]
REPO = ROOT.parents[1]
SHIPPING = ROOT / "references" / "shipping.md"


class ReviewPolicyBoundaryTest(unittest.TestCase):
    def test_agent_task_has_no_managed_copilot_review_surface(self) -> None:
        for relative in (
            "assets/review-surfaces.md",
            "references/review-surfaces.md",
        ):
            with self.subTest(relative=relative):
                self.assertFalse((ROOT / relative).exists())
                self.assertFalse((REPO / "plugin/skills/agent-task" / relative).exists())

        for path in (
            ROOT / "SKILL.md",
            SHIPPING,
            REPO / "scripts/sync-plugin-dist.js",
            ROOT / "evals/cases/agent-task.json",
        ):
            with self.subTest(path=path.relative_to(REPO)):
                text = path.read_text(encoding="utf-8").lower()
                for retired in (
                    "review-surfaces.md",
                    "github-copilot-pull-request-reviewer",
                    "review-dispatch",
                ):
                    self.assertNotIn(retired, text)

    def test_repository_protection_remains_the_merge_gate(self) -> None:
        shipping = " ".join(SHIPPING.read_text(encoding="utf-8").split())
        self.assertIn("branch protection or required checks", shipping)
        self.assertIn("local five-axis review", shipping)
        self.assertIn("gh pr merge --match-head-commit", shipping)
        self.assertIn("pull-request head", shipping)


if __name__ == "__main__":
    unittest.main()
