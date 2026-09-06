#!/usr/bin/env python3
"""Contract for mandatory frontend-unit and Playwright merge gates."""

from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[1]
IMPLEMENTATION = ROOT / "references" / "implementation.md"
REPOSITORY_README = ROOT.parents[1] / "README.md"
SKILLS_README = ROOT.parent / "README.md"


def normalized(path: Path) -> str:
    return " ".join(path.read_text(encoding="utf-8").split())


class FrontendQualityGateTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.contract = normalized(IMPLEMENTATION)

    def test_classifies_every_browser_frontend_change(self) -> None:
        for required in (
            "A frontend change is any change inside a browser frontend application or package",
            "source, styles, assets, routing, client behavior, dependencies, build/runtime configuration, and tests",
            "regardless of size or previous repository setup",
            "overrides generic routed guidance that makes end-to-end testing optional",
        ):
            with self.subTest(required=required):
                self.assertIn(required, self.contract)

    def test_requires_distinct_unit_and_playwright_layers(self) -> None:
        for required in (
            "distinct frontend-unit and Playwright end-to-end gates",
            "Never call Playwright a unit test",
            "Never use either layer as evidence that the other passed",
            "Add or update Playwright coverage for changed user behavior",
            "representative coverage is sufficient only when it exercises the affected build/runtime path",
            "add a maintainable minimum suite in the same change",
            "Playwright dependency, configuration, and scripts when missing",
        ):
            with self.subTest(required=required):
                self.assertIn(required, self.contract)

    def test_requires_complete_ci_coverage_and_diagnostics(self) -> None:
        for required in (
            "both layers run in CI",
            "installs declared browsers and operating-system dependencies",
            "runs all configured projects relevant to supported browsers and viewports",
            "uploads failure diagnostics",
            "every pull request",
            "enabled merge queue",
            "protected target-branch update",
            "Path filters must not exclude frontend changes",
        ):
            with self.subTest(required=required):
                self.assertIn(required, self.contract)

    def test_fails_closed_on_merge_blocking_controls(self) -> None:
        for required in (
            "both CI results merge-blocking through the repository's normal controls",
            "read back the required-check or ruleset configuration",
            "Do not merge or ship until both results pass",
            "report that exact blocker",
        ):
            with self.subTest(required=required):
                self.assertIn(required, self.contract)

    def test_public_docs_explain_the_mandatory_gate(self) -> None:
        for path in (REPOSITORY_README, SKILLS_README):
            text = normalized(path)
            with self.subTest(path=path.name):
                self.assertIn("Mandatory frontend quality gate", text)
                self.assertIn("frontend-unit", text)
                self.assertIn("Playwright end-to-end", text)
                self.assertIn("merge-blocking", text)


if __name__ == "__main__":
    unittest.main()
