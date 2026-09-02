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

    def test_init_requires_the_agent_skills_platform_before_drafting(self) -> None:
        initialization = INITIALIZATION.read_text(encoding="utf-8")

        platform = initialization.index("## Agent Skills Prerequisites")
        atlassian = initialization.index("## Atlassian Prerequisites")
        drafting = initialization.index("## Draft the Task")
        self.assertLess(platform, atlassian)
        self.assertLess(platform, drafting)

        normalized = " ".join(initialization.split())
        self.assertIn("using-agent-skills", normalized)
        self.assertIn("npx skills list --global --agent", normalized)
        self.assertIn("Do not invoke the router during `init`", normalized)
        self.assertIn("Never vendor, copy, or inline a platform skill", normalized)
        self.assertIn("excluded, not missing", normalized)
        self.assertIn(
            "Stop before creating or opening `TASK.md` when the router is absent", normalized
        )

    def test_skills_readme_documents_the_platform_dependency(self) -> None:
        if not README.exists():
            self.skipTest("repository-level skills/README.md is not installed with the skill")
        normalized = " ".join(README.read_text(encoding="utf-8").split())

        self.assertIn("## Validate Agent Skills Dependencies", normalized)
        self.assertIn("npx skills add addyosmani/agent-skills --global --agent", normalized)
        self.assertIn("Install the whole catalog, not individual skills", normalized)

    def test_readme_documents_the_same_dependency_check(self) -> None:
        if not README.exists():
            self.skipTest("repository-level skills/README.md is not installed with the skill")
        readme = README.read_text(encoding="utf-8")

        self.assertIn("## Validate Atlassian Dependencies", readme)
        self.assertIn("acli auth status", readme)
        self.assertIn("acli jira auth status", readme)
        self.assertIn("acli rovodev auth status", readme)
        self.assertIn("atlassian-native", readme)

    def test_updates_existing_dependencies_but_prompts_for_setup(self) -> None:
        documents = (INITIALIZATION, README) if README.exists() else (INITIALIZATION,)
        for document in documents:
            text = document.read_text(encoding="utf-8")
            normalized = " ".join(text.split())
            with self.subTest(document=document.name):
                self.assertIn("update an existing dependency", normalized)
                self.assertIn("proceed with the update without another prompt", normalized)
                self.assertIn("installation or configuration", normalized)
                self.assertIn("prompt the user", normalized)


if __name__ == "__main__":
    unittest.main()
