#!/usr/bin/env python3
"""Contract for the repository's concise public workflow overview."""

from pathlib import Path
import re
import unittest


ROOT = Path(__file__).resolve().parents[1]
README = ROOT / "README.md"


class RepositoryReadmeTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.text = README.read_text(encoding="utf-8")
        cls.flat = " ".join(cls.text.split())

    def test_opens_with_the_pitch_and_supported_hosts(self) -> None:
        lead = self.text.split("## What agent-tasks adds", 1)[0]
        self.assertTrue(lead.startswith("# agent-tasks — the Agentic Development Lifecycle"))
        self.assertIn("Ship agent-written code you can vouch for.", lead)
        self.assertIn("Agent Skills makes the agent capable", lead)
        self.assertIn("agent-tasks makes the work traceable", lead)
        self.assertIn("customization layer", lead)
        for host in ("Codex", "Claude Code", "GitHub Copilot", "OpenCode"):
            with self.subTest(host=host):
                self.assertIn(host, lead)

    def test_keeps_the_pitch_differentiators(self) -> None:
        section = self.text.split("## What agent-tasks adds", 1)[1].split("## Install", 1)[0]
        for point in (
            "Conventions",
            "Dependency checks",
            "Branch automation",
            "Bug tracking integration",
            "Durable state",
            "Bounded autonomy",
        ):
            with self.subTest(point=point):
                self.assertIn(point, section)

    def test_documents_installation_for_every_supported_host(self) -> None:
        install = self.text.split("## Install", 1)[1].split("## The workflow", 1)[0]
        self.assertLess(install.index("private"), install.index("npx skills add"))
        self.assertIn("npx skills add orenlion1/agent-tasks --list", install)
        for agent in ("codex", "claude-code", "github-copilot", "opencode"):
            with self.subTest(agent=agent):
                self.assertIn(
                    "npx skills add orenlion1/agent-tasks --skill agent-task "
                    f"--global --agent {agent} --yes",
                    install,
                )
                self.assertIn(f"npx skills list --global --agent {agent}", install)
        self.assertIn("[skills guide](skills/README.md)", install)
        self.assertIn("~/.config/agent-task/prerequisites.md", install)
        self.assertIn("Schema: agent-task-prerequisites/v2", install)

    def test_documents_every_mode_and_artifact_handoff(self) -> None:
        workflow = self.text.split("## The workflow", 1)[1].split(
            "## Built on Agent Skills", 1
        )[0]
        for mode in ("init", "spec", "plan", "implement", "verify", "build-all", "status"):
            with self.subTest(mode=mode):
                self.assertIn(f"`{mode}`", workflow)
        for artifact in (
            "docs/tasks/TASK-{slug}.md",
            "docs/specs/SPEC-{slug}.md",
            "docs/plans/PLAN-{slug}.md",
        ):
            with self.subTest(artifact=artifact):
                self.assertIn(artifact, workflow)
        self.assertIn("skills/agent-task/assets/TASK.md", workflow)
        self.assertIn("`tasks/plan.md`", workflow)
        self.assertIn("do not mix", workflow)

    def test_explains_the_platform_boundary_and_router(self) -> None:
        section = self.text.split("## Built on Agent Skills", 1)[1].split(
            "## Authority and evidence", 1
        )[0]
        self.assertIn("https://github.com/addyosmani/agent-skills", self.text)
        self.assertIn("| Layer | Supplies | Owned by |", section)
        self.assertIn("$agent-skills:using-agent-skills", section)
        self.assertIn("Core Operating Behaviors", section)
        self.assertIn("Definition of Done", section)
        self.assertIn("Skills are workflows, not suggestions", section)
        self.assertIn("Nothing is vendored", section)

    def test_states_bounded_authority_without_conflating_shipment(self) -> None:
        section = self.text.split("## Authority and evidence", 1)[1].split(
            "## Jira integration", 1
        )[0]
        flat = " ".join(section.split())
        self.assertIn("A direct `implement` invocation grants", flat)
        self.assertIn("A direct `build-all` invocation grants", flat)
        self.assertIn("No phase approves its own output", flat)
        self.assertIn("Mandatory frontend quality gate", flat)
        self.assertIn("frontend-unit and Playwright end-to-end gates", flat)
        self.assertIn("merge-blocking", flat)
        self.assertIn("Merge is not shipment", flat)
        self.assertIn("exact merged revision", flat)

    def test_documents_durable_logs_and_one_way_jira_projection(self) -> None:
        self.assertIn("`logs/LOG-{slug}.md`", self.text)
        jira = self.text.split("## Jira integration", 1)[1].split(
            "## Evidence and further reading", 1
        )[0]
        self.assertIn("Atlassian Jira is the only currently supported bug tracker", jira)
        self.assertIn("sole resume state", jira)
        self.assertIn("one-way projection", jira)
        self.assertIn("one logical Jira comment per turn and corresponding ticket", jira)
        self.assertIn("`Turn status: In Progress`", jira)
        self.assertIn("`Last activity`", jira)

    def test_documents_the_ticket_surface_and_persistent_migration(self) -> None:
        for phrase in (
            "`jira-surface`",
            "`ticket-surface`",
            "`Ticket surface`",
            "change only its `Provides` value",
            "keep the `jira-surface` ID",
            "preserve the Jira-specific body",
            "rerun `init`",
            "never rewrites that persistent file",
        ):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, self.flat)

    def test_links_the_core_contracts_and_evidence(self) -> None:
        for target in (
            "skills/agent-task/SKILL.md",
            "skills/README.md",
            "skills/agent-task/references/implementation.md",
            "skills/agent-task/references/tickets.md",
            "skills/agent-task/references/turn-logging.md",
            "examples/sort-in-console-optimize.md",
            "examples/sort-in-console-save-load.md",
            "docs/reviews/evals/README.md",
            "docs/comparison/agent-tasks-vs-agent-skills.md",
            "ACTION_ITEMS.md",
        ):
            with self.subTest(target=target):
                self.assertIn(target, self.text)
                self.assertTrue((ROOT / target.split("#", 1)[0]).is_file())

    def test_readme_is_concise_and_has_no_duplicate_sections(self) -> None:
        words = len(self.text.split())
        self.assertLess(words, 2_500)
        headings = re.findall(r"^## (.+)$", self.text, re.MULTILINE)
        self.assertEqual(len(headings), len(set(headings)))
        self.assertEqual(1, self.text.count("Agent Skills makes the agent capable"))
        self.assertFalse((ROOT / "agent-tasks-pitch.md").exists())


if __name__ == "__main__":
    unittest.main()
