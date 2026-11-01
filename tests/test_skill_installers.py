#!/usr/bin/env python3
"""Contract tests for installing the agent-task skill with the skills CLI."""

from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[1]
ROOT_README = ROOT / "README.md"
INSTALLERS = (
    ("Codex", "codex"),
    ("Claude Code", "claude-code"),
    ("GitHub Copilot", "github-copilot"),
    ("OpenCode", "opencode"),
)
LATEST_HEADING = "## Install or Refresh the Latest Skill"
VERSIONING = ROOT / "VERSIONING.md"


class SkillInstallersTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.readme = (ROOT / "skills" / "README.md").read_text(encoding="utf-8")

    def latest_section(self) -> str:
        self.assertIn(LATEST_HEADING, self.readme)
        return self.readme.split(LATEST_HEADING, 1)[1].split("\n## ", 1)[0]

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

    def test_readme_documents_installing_or_refreshing_latest(self) -> None:
        section = self.latest_section()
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
        self.assertIn("survives a reinstall", section)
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

    def test_readme_documents_installing_from_a_local_clone(self) -> None:
        section = self.latest_section()
        self.assertIn(
            "npx skills add /absolute/path/to/agent-tasks --skill agent-task "
            "--global --agent claude-code --yes",
            section,
        )
        self.assertIn("Source: local", section)
        self.assertIn("~/.agents/.skill-lock.json", section)

    def test_readme_states_that_update_does_not_repair_a_drifted_copy(self) -> None:
        section = self.latest_section()
        flat = " ".join(section.split())
        self.assertIn("npx skills update agent-task --global --yes", section)
        self.assertIn("All global skills are up to date", flat)
        self.assertIn("not the installed files against their source", flat)

    def test_readme_documents_resetting_and_verifying_a_reinstall(self) -> None:
        section = self.latest_section()
        self.assertIn(
            "npx skills remove agent-task --global --agent claude-code --yes", section
        )
        self.assertIn(
            "diff -r -x __pycache__ skills/agent-task ~/.claude/skills/agent-task",
            section,
        )
        self.assertIn("npx skills list --global --agent claude-code", section)
        self.assertIn("Start a new session", section)

    def test_readme_retires_rehydration_and_documents_pinning(self) -> None:
        self.assertNotIn("rehydrat", self.readme.lower())
        section = self.latest_section()
        self.assertIn("orenlion1/agent-tasks@0.2.36", section)
        self.assertIn('version: "0.2.36"', section)
        self.assertIn("../VERSIONING.md", section)

    def test_root_readme_leads_with_native_plugin_choices(self) -> None:
        text = ROOT_README.read_text(encoding="utf-8")
        self.assertLess(text.index("## Quick Start"), text.index("## Per-skill fallback"))
        self.assertIn("## How the native plugin is packaged", text)
        for commands in (
            (
                "codex plugin marketplace add addyosmani/agent-skills",
                "codex plugin add agent-skills@agent-skills",
                "codex plugin marketplace add orenlion1/agent-tasks",
                "codex plugin add agent-tasks@agent-tasks",
            ),
            (
                "claude plugin marketplace add addyosmani/agent-skills",
                "claude plugin install agent-skills@addy-agent-skills",
                "claude plugin marketplace add orenlion1/agent-tasks",
                "claude plugin install agent-tasks@agent-tasks",
            ),
            (
                "npx skills add addyosmani/agent-skills --skill '*' "
                "--global --agent opencode --yes",
                "opencode plugin add github:orenlion1/agent-tasks",
            ),
        ):
            with self.subTest(commands=commands):
                self.assertIn("```sh\n" + "\n".join(commands) + "\n```", text)

    def test_native_docs_define_the_scoped_pristine_distribution(self) -> None:
        readme = ROOT_README.read_text(encoding="utf-8")
        versioning = VERSIONING.read_text(encoding="utf-8")

        for phrase in (
            "allowlisted skill runtime distribution under `plugin/`",
            "repository-only maintenance files",
            "pristine reinstall",
        ):
            with self.subTest(document="README.md", phrase=phrase):
                self.assertIn(phrase, readme.lower())
        for phrase in (
            "`plugin/` distribution",
            "all canonical skills' allowlisted runtime files",
            "verify-plugin-tree.js",
            "stale-from-prior-install.txt",
        ):
            with self.subTest(document="VERSIONING.md", phrase=phrase):
                self.assertIn(phrase, versioning)

    def test_native_plugin_docs_cover_version_update_and_removal(self) -> None:
        text = self.readme
        for command in (
            "codex plugin list --json",
            "codex plugin marketplace upgrade agent-tasks",
            "codex plugin remove agent-tasks@agent-tasks",
            "claude plugin list --json",
            "claude plugin update agent-tasks@agent-tasks",
            "claude plugin uninstall agent-tasks@agent-tasks",
            "opencode plugin list",
            "opencode plugin update agent-tasks",
            "opencode plugin remove agent-tasks",
        ):
            with self.subTest(command=command):
                self.assertIn(command, text)
        self.assertIn("OpenCode 1.18", text)
        self.assertIn("V2", text)
        self.assertIn("stable fallback", text.lower())

    def test_versioning_guide_covers_release_and_distribution_boundaries(self) -> None:
        text = VERSIONING.read_text(encoding="utf-8")
        for label in (
            "Enforced by code or CI",
            "Observed from Git history",
            "Inference",
            "Not established",
        ):
            self.assertIn(label, text)
        for path in (
            "plugin.json",
            ".codex-plugin/plugin.json",
            ".claude-plugin/plugin.json",
            ".claude-plugin/marketplace.json",
            ".agents/plugins/marketplace.json",
            "package.json",
            "opencode-plugin.mjs",
            ".github/workflows/test-plugin-install.yml",
            "skills/agent-task/SKILL.md",
        ):
            self.assertIn(path, text)
        for mechanism in (
            "npx skills add",
            "Claude Code",
            "Codex",
            "GitHub Copilot CLI",
            "Gemini CLI",
            "Antigravity",
            "Command Code",
            "Local clone",
        ):
            self.assertIn(mechanism, text)
        for command in (
            "node scripts/validate-versions.js",
            'git tag -a "$RELEASE_VERSION"',
            'git push origin "$RELEASE_VERSION"',
            "gh run list --workflow release.yml",
            "gh release create",
            "--notes-start-tag",
            "gh release edit",
            "Full Changelog",
            "gh release view",
            "PEELED_SHA",
            'test "$PEELED_SHA" = "$RELEASE_SHA"',
            "VERIFY_JSON",
            "jq -r '.headSha'",
            "jq -r '.conclusion'",
            '"success"',
            "jq -r '.event'",
            '"push"',
        ):
            self.assertIn(command, text)
        readme = ROOT_README.read_text(encoding="utf-8")
        for commands in (
            (
                "codex plugin marketplace upgrade agent-skills",
                "codex plugin marketplace upgrade agent-tasks",
            ),
            (
                "claude plugin update agent-skills@addy-agent-skills",
                "claude plugin update agent-tasks@agent-tasks",
            ),
            (
                "npx skills add addyosmani/agent-skills --skill '*' "
                "--global --agent opencode --yes",
                "opencode plugin update github:orenlion1/agent-tasks",
            ),
        ):
            with self.subTest(commands=commands):
                self.assertIn("```sh\n" + "\n".join(commands) + "\n```", readme)
        for command in (
            "codex plugin list",
            "claude plugin list",
            "opencode plugin list",
        ):
            self.assertNotIn(command, readme)
        self.assertIn("#361", text)
        self.assertIn("source checkout", text.lower())
        self.assertIn("actual installed copy", text.lower())
        self.assertIn("## End-to-end versioning flow", text)
        self.assertIn("## Installation mechanism comparison", text)
        self.assertIn("## Ambiguities and unsupported assumptions", text)
        self.assertIn("## Recommendations", text)
        closing = tuple(
            text.rindex(heading)
            for heading in (
                "## End-to-end versioning flow",
                "## Installation mechanism comparison",
                "## Ambiguities and unsupported assumptions",
                "## Recommendations",
            )
        )
        self.assertEqual(closing, tuple(sorted(closing)))

    def test_readme_does_not_use_legacy_installers(self) -> None:
        self.assertNotIn('ln -s "$ADLC_SKILL_SOURCE"', self.readme)
        self.assertNotIn("/plugin marketplace add", self.readme)

    def test_readme_does_not_reference_the_former_repository_name(self) -> None:
        self.assertNotIn("orenlion1/adlc", self.readme)

    def test_router_invocation_is_explicit_for_every_host(self) -> None:
        section = self.readme.split("## How the router is invoked", 1)[1].split("\n## ", 1)[0]
        self.assertIn("$agent-skills:using-agent-skills", section)
        self.assertGreaterEqual(section.count("/using-agent-skills"), 1)
        self.assertNotIn("equivalent form", section)
        for host in ("Codex", "Claude Code", "GitHub Copilot CLI", "OpenCode"):
            with self.subTest(host=host):
                self.assertIn(host, section)

    def test_lifecycle_guide_documents_turn_log_outputs(self) -> None:
        flat = " ".join(self.readme.split())
        for phrase in (
            "`logs/LOG-{slug}.md`",
            "`spec`, `plan`, `ship`, and `build-all`",
            "Initialization does not create or update this log",
            "all user-visible agent feedback",
            "nested skill invocations",
            "one logical Jira comment per turn and corresponding ticket",
            "last-activity timestamp",
            "exact resume invocation",
        ):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, flat)

    def test_lifecycle_guide_documents_direct_build_all_projection_backfill(self) -> None:
        flat = " ".join(self.readme.split())

        for phrase in (
            "verified child Jira key",
            "during planning",
            "before the next user-visible feedback",
            "backfills every eligible same-turn feedback",
            "ordered skill invocation",
            "active child ticket only",
            "parent-specific status or evidence",
            "file-only",
            "exact unprojected gap",
            "terminal summary supplements",
        ):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, flat)


if __name__ == "__main__":
    unittest.main()
