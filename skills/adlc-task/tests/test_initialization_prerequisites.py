#!/usr/bin/env python3
"""Contract for fail-fast Atlassian dependencies during task initialization."""

from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[1]
INITIALIZATION = ROOT / "references" / "initialization.md"
README = ROOT.parent / "README.md"


class InitializationPrerequisitesTest(unittest.TestCase):
    def test_init_proves_both_mcp_surfaces_and_cli_auth_before_drafting(self) -> None:
        initialization = INITIALIZATION.read_text(encoding="utf-8")

        prerequisites = initialization.index("## Atlassian Prerequisites")
        drafting = initialization.index("## Draft the Task")
        self.assertLess(prerequisites, drafting)

        for required in (
            "getAccessibleAtlassianResources",
            "atlassianUserInfo",
            "acli auth status",
            "acli jira auth status",
            "acli rovodev auth status",
            "atlassian-native",
            "initialize",
            "tools/list",
        ):
            with self.subTest(required=required):
                self.assertIn(required, initialization)

        self.assertIn("Stop before creating or opening `TASK.md`", initialization)
        self.assertIn("never start an interactive login", initialization.lower())

    def test_readme_documents_the_same_dependency_check(self) -> None:
        readme = README.read_text(encoding="utf-8")

        self.assertIn("## Validate Atlassian Dependencies", readme)
        self.assertIn("acli auth status", readme)
        self.assertIn("acli jira auth status", readme)
        self.assertIn("acli rovodev auth status", readme)
        self.assertIn("atlassian-native", readme)


if __name__ == "__main__":
    unittest.main()
