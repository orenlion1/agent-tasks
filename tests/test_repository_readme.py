#!/usr/bin/env python3
"""Contract for the repository's public workflow overview."""

from pathlib import Path
import unittest


README = Path(__file__).resolve().parents[1] / "README.md"


class RepositoryReadmeTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.text = README.read_text(encoding="utf-8")
        cls.root = README.parent

    def test_describes_agent_skill_orchestration_and_supported_tracker(self) -> None:
        text = self.text
        self.assertIn("Agent Skills", text)
        self.assertIn("$agent-skills:using-agent-skills", text)
        self.assertIn("skills/agent-task/SKILL.md", text)
        self.assertIn("skills/README.md", text)
        for mode in ("init", "spec", "plan", "implement", "verify", "build-all", "status"):
            with self.subTest(mode=mode):
                self.assertIn(f"`{mode}`", text)
        self.assertIn("Atlassian Jira is the only currently supported bug tracker", text)

    def test_opens_with_a_positioning_lead_for_new_readers(self) -> None:
        lead = self.text.split("## The problem", 1)[0]
        self.assertTrue(lead.startswith("# agent-tasks"))
        self.assertIn("Agentic Development Lifecycle", lead)
        self.assertIn("Ship agent-written code you can vouch for.", lead)
        for agent in ("Codex", "Claude Code", "GitHub Copilot", "OpenCode"):
            with self.subTest(agent=agent):
                self.assertIn(agent, lead)
        self.assertIn("npx skills add orenlion1/agent-tasks --skill agent-task", lead)

    def test_documents_installation_for_every_supported_coding_agent(self) -> None:
        section = self.text.split("## Install", 1)[1].split("## The problem", 1)[0]
        for display_name, agent in (
            ("Codex", "codex"),
            ("Claude Code", "claude-code"),
            ("GitHub Copilot", "github-copilot"),
            ("OpenCode", "opencode"),
        ):
            with self.subTest(agent=agent):
                self.assertIn(f"### {display_name}", section)
                self.assertIn(
                    "npx skills add orenlion1/agent-tasks --skill agent-task "
                    f"--global --agent {agent} --yes",
                    section,
                )
                self.assertIn(
                    f"npx skills list --global --agent {agent}", section
                )

        self.assertIn("npx skills add orenlion1/agent-tasks --list", section)
        self.assertIn("Start a new", section)
        self.assertIn("[skills guide](skills/README.md)", section)

    def test_places_rehydration_guidance_upfront_for_every_supported_agent(self) -> None:
        upfront = self.text.split("## The problem", 1)[0]
        heading = "### Rehydrate an installed skill"
        self.assertIn(heading, upfront)
        self.assertLess(upfront.index("### OpenCode"), upfront.index(heading))
        self.assertLess(
            upfront.index(heading),
            upfront.index("### Configure initialization prerequisites"),
        )

        for agent in ("codex", "claude-code", "github-copilot", "opencode"):
            with self.subTest(agent=agent):
                self.assertIn(
                    "npx skills add orenlion1/agent-tasks --skill agent-task "
                    f"--global --agent {agent} --yes",
                    upfront,
                )

        self.assertIn("survives rehydration", upfront)
        self.assertIn("Start a new", upfront)
        self.assertIn(
            "[skills guide](skills/README.md#rehydrate-an-installed-skill)",
            upfront,
        )

    def test_lead_does_not_overclaim_enforcement(self) -> None:
        flat = " ".join(self.text.split())
        self.assertNotIn("cannot skip", flat)
        self.assertIn("contracts an agent is instructed to follow", flat)
        self.assertIn("review of the artifacts", flat)
        self.assertIn("recorded harness runs", flat)
        self.assertNotIn("writes back to it", flat)

    def test_private_repository_access_is_stated_before_install_commands(self) -> None:
        install = self.text.split("## Install", 1)[1].split("## The problem", 1)[0]
        first_command = install.index("npx skills add")
        access = install.index("private")
        self.assertLess(access, first_command)
        self.assertIn("access", install[access:first_command].lower())

    def test_documents_configurable_persistent_prerequisites(self) -> None:
        install = self.text.split("## Install", 1)[1].split("## The problem", 1)[0]
        self.assertIn("### Configure initialization prerequisites", install)
        self.assertIn("skills/agent-task/assets/prerequisites.md", install)
        self.assertIn("~/.config/agent-task/prerequisites.md", install)
        self.assertIn("`Schema: agent-task-prerequisites/v2`", install)
        self.assertIn("stable prerequisite ID", install)
        self.assertIn("only prerequisite source", install)
        self.assertIn("first `init`", install)
        self.assertIn("survives rehydration", install)
        self.assertIn("never overwrites", install)
        self.assertNotIn("Layer:", install)
        self.assertNotIn("Operation:", install)

        example = install.split("```markdown", 1)[1].split("```", 1)[0]
        self.assertIn("## Prerequisite: `repository-toolchain`", example)
        self.assertNotIn("# Prerequisites", example)
        self.assertNotIn("Schema:", example)

    def test_links_all_sort_in_console_examples(self) -> None:
        for example in (
            "examples/sort-in-console-optimize.md",
            "examples/sort-in-console-save-load.md",
        ):
            with self.subTest(example=example):
                self.assertIn(example, self.text)

    def test_explains_the_problems_the_lifecycle_addresses(self) -> None:
        text = self.text
        self.assertIn("## The problem", text)
        self.assertIn("## The approach", text)
        self.assertIn("| Failure mode | agent-tasks control | Evidence expected |", text)
        for failure_mode in (
            "Building the wrong behavior",
            "Large, tangled changes",
            "Tests written after assumptions harden",
            "Passing tests hide broader defects",
            "Concurrent work is overwritten",
            "Merge is mistaken for deployment",
        ):
            with self.subTest(failure_mode=failure_mode):
                self.assertIn(failure_mode, text)

    def test_documents_the_agent_skills_guardrails_and_per_stage_routing(self) -> None:
        section = self.text.split("## Built on Agent Skills", 1)[1].split(
            "## Review is five axes", 1
        )[0]
        self.assertIn("https://github.com/addyosmani/agent-skills", section)
        self.assertIn("| Layer | Supplies | Owned by |", section)
        self.assertIn("the platform", section)
        self.assertIn("Nothing is vendored", section)
        self.assertIn("Initialization Record", section)
        for guardrail in (
            "using-agent-skills",
            "Core Operating Behaviors",
            "Definition of Done",
            "skills are workflows, not suggestions",
        ):
            with self.subTest(guardrail=guardrail):
                self.assertIn(guardrail, section)
        self.assertIn("| Stage | Router branch |", section)
        for skill in (
            "spec-driven-development",
            "planning-and-task-breakdown",
            "incremental-implementation",
            "test-driven-development",
            "code-review-and-quality",
            "git-workflow-and-versioning",
        ):
            with self.subTest(skill=skill):
                self.assertIn(f"`{skill}`", section)

    def test_embeds_the_diagrams_that_ground_the_routing_claims(self) -> None:
        for diagram in ("TASK-FLOW-DIAGRAM", "PUSH-AND-MERGE-DIAGRAM"):
            for theme in ("light", "dark"):
                asset = f"docs/diagrams/{diagram}-{theme}.png"
                with self.subTest(asset=asset):
                    self.assertIn(asset, self.text)
                    self.assertTrue((self.root / asset).is_file())
        self.assertIn('media="(prefers-color-scheme: dark)"', self.text)
        self.assertIn("docs/diagrams/pull-request-flow-diagram.md", self.text)
        self.assertIn("illustrative", self.text)

    def test_states_where_the_definition_of_done_approval_is_satisfied(self) -> None:
        flat = " ".join(self.text.split())
        self.assertIn("a direct `implement` is that approval", flat)
        self.assertIn("a direct `build-all` is that approval for the complete lifecycle", flat)
        self.assertIn("no phase asks for a second approval", flat)

    def test_build_all_documents_complete_bounded_authority(self) -> None:
        flat = " ".join(self.text.split())
        self.assertIn("A direct `build-all` invocation grants", flat)
        self.assertIn("Jira-write, commit, push, protected-merge, configured release and deployment", flat)
        self.assertIn("exact-revision live-verification authority", flat)
        self.assertIn("without another authority prompt", flat)
        self.assertIn("Explicit limits in the instruction narrow that grant", flat)
        self.assertNotIn("`build-all` stops at the first operation whose authority", flat)

    def test_documents_that_artifact_paths_differ_from_the_platform_commands(self) -> None:
        self.assertIn("not where the platform's commands look", self.text)
        self.assertIn("`tasks/plan.md`", self.text)
        for removed in ("docs/agent-skills-evals.md", "docs/build-command/", "docs/build-all-command/", "comparison/codex/"):
            with self.subTest(removed=removed):
                self.assertNotIn(removed, self.text)
                self.assertFalse((self.root / removed).exists())

    def test_records_why_routing_is_router_only(self) -> None:
        self.assertIn("### Why the router, and not a fixed list of skills", self.text)
        self.assertIn("docs/archive/TURN-AUDITING.md", self.text)
        self.assertTrue((self.root / "docs/archive/TURN-AUDITING.md").is_file())

    def test_documents_ticket_enrichment_as_a_one_way_projection(self) -> None:
        self.assertIn("### Tickets are enriched with the evidence", self.text)
        self.assertIn("The projection runs one way", self.text)
        self.assertIn("sole resume state", self.text)
        self.assertIn("skills/agent-task/references/tickets.md", self.text)
        self.assertTrue((self.root / "skills/agent-task/references/tickets.md").is_file())

    def test_documents_turn_logs_and_live_jira_resume_signal(self) -> None:
        flat = " ".join(self.text.split())
        for phrase in (
            "`logs/LOG-{slug}.md`",
            "Initialization does not create or update this log",
            "`spec`, `plan`, `implement`, and `build-all`",
            "every user-visible agent feedback message",
            "nested skill invocation",
            "tool calls and tool results",
            "one logical Jira comment per turn and corresponding ticket",
            "`Turn status: In Progress`",
            "`Last activity`",
            "absence of newer status messages",
            "signal to inspect and resume",
        ):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, flat)
        self.assertIn("skills/agent-task/references/turn-logging.md", self.text)
        self.assertTrue(
            (self.root / "skills/agent-task/references/turn-logging.md").is_file()
        )

    def test_states_the_bounded_autonomy_and_shipment_contracts(self) -> None:
        self.assertIn("chain of evidence, not a sequence of prompts", self.text)
        self.assertIn("## Merge is not shipment", self.text)
        self.assertIn("agent-tasks ships no copy of them", self.text)
        self.assertNotIn("five-axis-review.md", self.text)
        self.assertNotIn("references/review.md", self.text)
        for axis in (
            "correctness",
            "readability and simplicity",
            "architecture",
            "security",
            "performance",
        ):
            with self.subTest(axis=axis):
                self.assertIn(axis, self.text)

    def test_records_the_review_and_its_recommendations(self) -> None:
        section = self.text.split("## Review and roadmap", 1)[1]
        self.assertIn("docs/reviews/independent-review-2026-09-03.md", section)
        self.assertTrue((self.root / "docs/reviews/independent-review-2026-09-03.md").is_file())
        self.assertIn("docs/reviews/INDEPENDENT-REVIEW-PROMPT.md", section)
        self.assertIn("skills/agent-task/evals/cases/agent-task.json", section)
        self.assertIn("docs/reviews/evals/", section)
        self.assertTrue((self.root / "docs/reviews/evals/README.md").is_file())
        self.assertIn("Open", section)
        self.assertIn("](ACTION_ITEMS.md)", section)
        self.assertTrue((self.root / "ACTION_ITEMS.md").is_file())

    def test_is_honest_about_the_recorded_evidence(self) -> None:
        section = self.text.split("## See it in practice", 1)[1].split("## Review and roadmap", 1)[0]
        self.assertIn("predate", section)
        self.assertIn("No recorded `agent-task` run", section)


if __name__ == "__main__":
    unittest.main()
