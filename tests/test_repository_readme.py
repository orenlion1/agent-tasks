#!/usr/bin/env python3
"""Contract for the repository's reader-focused introduction."""

from pathlib import Path
import re
import unittest


ROOT = Path(__file__).resolve().parents[1]
README = ROOT / "README.md"
SKILLS_README = ROOT / "skills" / "README.md"


class RepositoryReadmeTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.text = README.read_text(encoding="utf-8")

    def test_explains_why_an_engineer_should_use_agent_tasks(self) -> None:
        lead = self.text.split("## Quick Start", 1)[0]
        self.assertTrue(lead.startswith("# agent-tasks — the Agentic Development Lifecycle"))
        self.assertIn("Ship agent-written code you can vouch for.", lead)
        self.assertIn("Agent Skills makes the agent capable", lead)
        self.assertIn("agent-tasks makes the work follow your standards", lead)
        self.assertIn("defect or enhancement", lead)
        self.assertIn("customize", lead.lower())

    def test_states_the_quick_start_defaults_and_status_customization(self) -> None:
        section = self.text.split("## Quick Start", 1)[1].split(
            "## How the native plugin is packaged", 1
        )[0]
        # Quick Start is install-only: tracker defaults live with their customization.
        self.assertNotIn("bug tracker", section)
        self.assertNotIn("`Pull Request`", section)
        self.assertNotRegex(section, r"\d+\.\d+\.\d+")
        for block in (
            "codex plugin marketplace add addyosmani/agent-skills\n"
            "codex plugin add agent-skills@agent-skills\n"
            "codex plugin marketplace add orenlion1/agent-tasks\n"
            "codex plugin add agent-tasks@agent-tasks",
            "claude plugin marketplace add addyosmani/agent-skills\n"
            "claude plugin install agent-skills@addy-agent-skills\n"
            "claude plugin marketplace add orenlion1/agent-tasks\n"
            "claude plugin install agent-tasks@agent-tasks",
            "npx skills add addyosmani/agent-skills --global --agent opencode --yes\n"
            "opencode plugin add github:orenlion1/agent-tasks",
        ):
            with self.subTest(block=block):
                self.assertIn(f"```sh\n{block}\n```", section)
        customization = self.text.split("## Customize ticket statuses", 1)[1].split(
            "## Run the workflow", 1
        )[0]
        self.assertIn("bug tracker", customization)
        for status in ("To Do", "In Progress", "Blocked", "In Review", "Done"):
            with self.subTest(status=status):
                self.assertIn(status, customization)
        self.assertIn("~/.config/agent-task/ticket-statuses.md", customization)
        self.assertIn("Pull Request", customization)
        self.assertIn("In Review", customization)
        self.assertIn("never overwritten", customization)

    def test_codex_timeout_recovery(self) -> None:
        faq = self.text.split("## FAQ", 1)[1].split("\n## ", 1)[0]
        self.assertIn(
            "codex -c 'marketplaces.agent-tasks.sparse_paths="
            """[".agents/plugins","plugin"]' plugin marketplace upgrade agent-tasks""",
            faq,
        )

    def test_documents_installation_for_every_supported_host(self) -> None:
        install = self.text.split("## Quick Start", 1)[1].split(
            "## Customize prerequisites", 1
        )[0]
        self.assertLess(install.index("repository read access"), install.index("npx skills add"))
        self.assertIn("private forks or mirrors", install)
        for display_name, agent in (
            ("Codex", "codex"),
            ("Claude Code", "claude-code"),
            ("GitHub Copilot", "github-copilot"),
            ("OpenCode", "opencode"),
        ):
            with self.subTest(agent=agent):
                self.assertIn(display_name, install)
                self.assertIn(
                    "npx skills add orenlion1/agent-tasks --skill agent-task "
                    f"--global --agent {agent} --yes",
                    install,
                )
                self.assertIn(f"npx skills list --global --agent {agent}", install)
        self.assertIn("[skills guide](skills/README.md)", install)
        self.assertIn("[versioning and release guide](VERSIONING.md)", install)

    def test_points_to_the_one_prerequisite_customization_file(self) -> None:
        section = self.text.split("## Customize prerequisites", 1)[1].split(
            "## Run the workflow", 1
        )[0]
        self.assertIn("skills/agent-task/assets/prerequisites.md", section)
        self.assertIn("~/.config/agent-task/prerequisites.md", section)
        self.assertIn("first `init`", section)
        self.assertIn("persistent", section)

    def test_gives_the_shortest_complete_workflow_and_all_named_modes(self) -> None:
        workflow = self.text.split("## Run the workflow", 1)[1].split(
            "## Understand the outputs", 1
        )[0]
        self.assertIn("skills/agent-task/assets/TASK.md", workflow)
        self.assertIn("Use $agent-task init", workflow)
        self.assertIn("Use $agent-task build-all", workflow)
        for mode in ("init", "spec", "plan", "ship", "build-all", "timing-analysis"):
            with self.subTest(mode=mode):
                self.assertIn(f"`{mode}`", workflow)

    def test_names_the_durable_outputs(self) -> None:
        outputs = self.text.split("## Understand the outputs", 1)[1]
        flat_outputs = " ".join(outputs.split())
        for artifact in (
            "docs/tasks/TASK-{slug}.md",
            "docs/specs/SPEC-{slug}.md",
            "docs/plans/PLAN-{slug}.md",
            "logs/LOG-{slug}.md",
        ):
            with self.subTest(artifact=artifact):
                self.assertIn(artifact, outputs)
        self.assertIn("Bug-tracking issues", outputs)
        self.assertIn(
            "code, tests, review, pull request, merge, and deployment evidence",
            flat_outputs,
        )

    def test_documents_default_on_timing_analysis_without_disabling_turn_logging(self) -> None:
        section = " ".join(self.text.split("## Turn logging", 1)[1].split())
        self.assertIn("`spec`, `plan`, `ship`, and `build-all`", section)
        self.assertIn("`logs/LOG-{slug}.md`", section)
        self.assertIn("bug-tracking tickets", section)
        self.assertIn("enabled by default", section)
        self.assertIn("~/.config/agent-task/timing-analysis.md", section)
        self.assertIn("Raw logging and the per-turn `## Analytics Prelude` continue", section)
        self.assertIn("skills/agent-task/references/turn-logging.md", section)
        self.assertIn("## Timing Analysis", section)
        self.assertIn("every planned ticket completes", section)
        self.assertIn("explicit timestamps", section)
        self.assertIn("elapsed", section.lower())
        self.assertIn("runtime", section.lower())
        self.assertIn("unobserved gaps", section.lower())
        self.assertIn("render-tested", section.lower())

    def test_is_concise_and_avoids_the_old_reference_manual_shape(self) -> None:
        # Raised from 1,300 when the structured skill-invocation record was documented: a
        # reader who never opens the skill still needs its coverage boundaries stated here.
        # Raised again from 1,400 for the FAQ: "no token usage" is the question operators
        # actually arrive with, and the three conditions behind it are not guessable.
        # Raised from 1,500 for the per-agent update blocks: each must be copyable whole and
        # cover the agent-skills dependency, which costs two full commands per agent.
        self.assertLess(len(self.text.split()), 1_600)
        headings = re.findall(r"^## (.+)$", self.text, re.MULTILINE)
        self.assertEqual(len(headings), len(set(headings)))
        for removed_heading in (
            "Built on Agent Skills",
            "Authority and evidence",
            "Quality gates",
            "Jira integration",
            "Evidence and further reading",
        ):
            with self.subTest(removed_heading=removed_heading):
                self.assertNotIn(f"## {removed_heading}", self.text)
        self.assertFalse((ROOT / "agent-tasks-pitch.md").exists())


class SkillsReadmeTimingAnalysisTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.text = SKILLS_README.read_text(encoding="utf-8")

    def test_documents_the_enabled_post_ticket_timing_analysis(self) -> None:
        text = " ".join(self.text.split())
        self.assertIn("## Timing Analysis", text)
        self.assertIn("every planned ticket completes", text)
        self.assertIn("explicit timestamps", text)
        self.assertIn("elapsed", text.lower())
        self.assertIn("runtime", text.lower())
        self.assertIn("unobserved gaps", text.lower())
        self.assertIn("render-tested", text.lower())
        self.assertIn("only when", text.lower())
        self.assertIn("enabled", text.lower())
        self.assertIn("before the first raw `## Turn:`", text)
        self.assertIn("Existing reports move intact", text)
        self.assertIn("raw records remain byte-for-byte unchanged", text)
        self.assertNotIn("append one `## Timing Analysis`", text)


if __name__ == "__main__":
    unittest.main()
