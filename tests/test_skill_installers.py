#!/usr/bin/env python3
"""Contract tests for installing the ADLC task skill with the skills CLI."""

from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[1]
INSTALLERS = (
    ("Codex", "codex"),
    ("Claude Code", "claude-code"),
    ("GitHub Copilot", "github-copilot"),
    ("OpenCode", "opencode"),
)


class SkillInstallersTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.readme = (ROOT / "skills" / "README.md").read_text(encoding="utf-8")

    def test_repository_exposes_the_adlc_skill(self) -> None:
        self.assertTrue((ROOT / "skills" / "adlc-task" / "SKILL.md").is_file())

    def test_readme_documents_supported_agent_installers(self) -> None:
        for display_name, agent in INSTALLERS:
            with self.subTest(agent=agent):
                self.assertIn(f"## Install in {display_name}", self.readme)
                self.assertIn(
                    "npx skills add orenlion1/agent-tasks --skill adlc-task "
                    f"--global --agent {agent} --yes",
                    self.readme,
                )
                self.assertIn(
                    f"npx skills list --global --agent {agent}", self.readme
                )

    def test_readme_documents_supported_agent_uninstallers(self) -> None:
        for _, agent in INSTALLERS:
            with self.subTest(agent=agent):
                self.assertIn(
                    "npx skills remove adlc-task --global "
                    f"--agent {agent} --yes",
                    self.readme,
                )

    def test_readme_does_not_use_legacy_installers(self) -> None:
        self.assertNotIn('ln -s "$ADLC_SKILL_SOURCE"', self.readme)
        self.assertNotIn("/plugin marketplace add", self.readme)

    def test_readme_does_not_reference_the_former_repository_name(self) -> None:
        self.assertNotIn("orenlion1/adlc", self.readme)


if __name__ == "__main__":
    unittest.main()
