#!/usr/bin/env python3
"""Contract tests for installing the agent-task skill with the skills CLI."""

from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[1]
INSTALLERS = (
    ("Codex", "codex"),
    ("Claude Code", "claude-code"),
    ("GitHub Copilot", "github-copilot"),
    ("OpenCode", "opencode"),
)
REHYDRATE_HEADING = "## Rehydrate an Installed Skill"


class SkillInstallersTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.readme = (ROOT / "skills" / "README.md").read_text(encoding="utf-8")

    def rehydrate_section(self) -> str:
        self.assertIn(REHYDRATE_HEADING, self.readme)
        return self.readme.split(REHYDRATE_HEADING, 1)[1].split("\n## ", 1)[0]

    def test_repository_exposes_the_agent_task_skill(self) -> None:
        self.assertTrue((ROOT / "skills" / "agent-task" / "SKILL.md").is_file())

    def test_readme_documents_supported_agent_installers(self) -> None:
        for display_name, agent in INSTALLERS:
            with self.subTest(agent=agent):
                self.assertIn(f"## Install in {display_name}", self.readme)
                self.assertIn(
                    "npx skills add orenlion1/agent-tasks --skill agent-task "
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
                    "npx skills remove agent-task --global "
                    f"--agent {agent} --yes",
                    self.readme,
                )

    def test_readme_documents_rehydrating_an_installed_skill(self) -> None:
        section = self.rehydrate_section()
        self.assertIn(
            "npx skills add orenlion1/agent-tasks --skill agent-task "
            "--global --agent claude-code --yes",
            section,
        )
        self.assertIn("overwrites", section)
        for _, agent in INSTALLERS:
            with self.subTest(agent=agent):
                self.assertIn(agent, section)
        self.assertIn("~/.config/agent-task/prerequisites.md", section)
        self.assertIn("survives rehydration", section)
        self.assertIn("stock configuration", section)
        self.assertIn("never overwrites", section)

    def test_readme_documents_the_single_prerequisite_configuration(self) -> None:
        section = self.readme.split("## Configure Prerequisites", 1)[1].split("\n## ", 1)[0]
        self.assertIn("agent-task-prerequisites/v2", section)
        self.assertIn("only prerequisite source", section)
        self.assertIn("stock configuration", section)
        self.assertIn("After", section)
        self.assertIn("Provides", section)
        self.assertIn("Applies when", section)
        self.assertNotIn("Layer:", section)
        self.assertNotIn("Operation", section)
        self.assertNotIn("replace", section.lower())

    def test_readme_documents_manual_v1_prerequisite_migration(self) -> None:
        section = self.readme.split(
            "## Migrate a legacy prerequisite configuration", 1
        )[1].split("\n## ", 1)[0]
        flat = " ".join(section.split())
        self.assertIn("agent-task-prerequisites/v1", section)
        self.assertIn("agent-task-prerequisites/v2", section)
        self.assertIn("remains untouched", flat)
        self.assertIn("fails closed", flat)
        self.assertIn("manually", flat)

    def test_readme_documents_ticket_surface_migration_without_overwrite(self) -> None:
        flat = " ".join(self.readme.split())
        for phrase in (
            "`jira-surface`",
            "`ticket-surface`",
            "`Ticket surface`",
            "change only its `Provides` value",
            "retain the `jira-surface` ID",
            "keep its Jira-specific body",
            "rerun `init`",
            "never edits the persistent file for you",
        ):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, flat)

    def test_readme_documents_rehydrating_from_a_local_clone(self) -> None:
        section = self.rehydrate_section()
        self.assertIn(
            "npx skills add /absolute/path/to/agent-tasks --skill agent-task "
            "--global --agent claude-code --yes",
            section,
        )
        self.assertIn("Source: local", section)
        self.assertIn("~/.agents/.skill-lock.json", section)

    def test_readme_states_that_update_does_not_repair_a_drifted_copy(self) -> None:
        section = self.rehydrate_section()
        flat = " ".join(section.split())
        self.assertIn("npx skills update agent-task --global --yes", section)
        self.assertIn("All global skills are up to date", flat)
        self.assertIn("not the installed files against their source", flat)

    def test_readme_documents_resetting_and_verifying_a_rehydration(self) -> None:
        section = self.rehydrate_section()
        self.assertIn(
            "npx skills remove agent-task --global --agent claude-code --yes", section
        )
        self.assertIn(
            "diff -r -x __pycache__ skills/agent-task ~/.claude/skills/agent-task",
            section,
        )
        self.assertIn("npx skills list --global --agent claude-code", section)
        self.assertIn("Start a new session", section)

    def test_readme_does_not_use_legacy_installers(self) -> None:
        self.assertNotIn('ln -s "$ADLC_SKILL_SOURCE"', self.readme)
        self.assertNotIn("/plugin marketplace add", self.readme)

    def test_readme_does_not_reference_the_former_repository_name(self) -> None:
        self.assertNotIn("orenlion1/adlc", self.readme)

    def test_router_invocation_is_explicit_for_every_host(self) -> None:
        section = self.readme.split("## How the router is invoked", 1)[1].split("\n## ", 1)[0]
        self.assertIn("$agent-skills:using-agent-skills", section)
        self.assertGreaterEqual(section.count("/using-agent-skills"), 4)
        self.assertNotIn("equivalent form", section)
        for host in ("Codex", "Claude Code", "GitHub Copilot CLI", "OpenCode"):
            with self.subTest(host=host):
                self.assertIn(host, section)

    def test_lifecycle_guide_documents_turn_log_outputs(self) -> None:
        flat = " ".join(self.readme.split())
        for phrase in (
            "`logs/LOG-{slug}.md`",
            "`spec`, `plan`, `implement`, and `build-all`",
            "Initialization does not create or update this log",
            "all user-visible agent feedback",
            "nested skill invocations",
            "one logical Jira comment per turn and corresponding ticket",
            "last-activity timestamp",
            "exact resume invocation",
        ):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, flat)


if __name__ == "__main__":
    unittest.main()
