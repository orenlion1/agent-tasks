#!/usr/bin/env python3
"""Contracts for task-addressable turn logs and their scoped Jira projections."""

from pathlib import Path
import re
import unittest


ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "SKILL.md"
LOGGING = ROOT / "references" / "turn-logging.md"
ARTIFACTS = ROOT / "references" / "artifacts.md"
TASK_TEMPLATE = ROOT / "assets" / "TASK.md"
TICKETS = ROOT / "references" / "tickets.md"
SHIPPING = ROOT / "references" / "shipping.md"
BUILD_ALL = ROOT / "references" / "build-all.md"
PLANNING = ROOT / "references" / "planning.md"
MODE_LINE = re.compile(r"- For `([a-z-]+)`, (.*?)(?=\n- For `|\n\n## )", re.S)


def normalized(path: Path) -> str:
    return " ".join(path.read_text(encoding="utf-8").split())


class TurnLoggingContractTest(unittest.TestCase):
    def logging_contract(self) -> str:
        self.assertTrue(LOGGING.is_file(), "turn-logging.md must be distributed with the skill")
        return normalized(LOGGING)

    def test_only_scoped_modes_load_the_shared_contract(self) -> None:
        skill = SKILL.read_text(encoding="utf-8")
        mode_lines = {mode: " ".join(body.split()) for mode, body in MODE_LINE.findall(skill)}

        for mode in ("spec", "plan", "ship", "build-all"):
            with self.subTest(mode=mode):
                self.assertIn("references/turn-logging.md", mode_lines[mode])

        for mode in ("init",):
            with self.subTest(mode=mode):
                self.assertNotIn("references/turn-logging.md", mode_lines[mode])

    def test_local_log_uses_markdown_extension_and_is_append_only_and_turn_scoped(self) -> None:
        contract = self.logging_contract()

        for phrase in (
            "`logs/LOG-{slug}.md`",
            "Markdown",
            "append-only",
            "`# Agent Task Turn Log: {slug}`",
            "`Schema: agent-task-turn-log/v1`",
            "`## Turn: {turn-id}`",
            "`Mode`",
            "`Started`",
            "`Last activity`",
            "`Turn status`",
            "`Ticket scope`",
        ):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, contract)
        self.assertIn("create the `logs/` directory", contract.lower())

    def test_records_all_agent_feedback_but_no_tool_traffic_or_hidden_context(self) -> None:
        contract = self.logging_contract()

        self.assertIn("every user-visible agent feedback message", contract)
        self.assertIn("before sending it to the user", contract)
        self.assertIn("preserve its text", contract)
        for excluded in (
            "user, system, or developer messages",
            "hidden reasoning",
            "tool calls",
            "tool results",
        ):
            with self.subTest(excluded=excluded):
                self.assertIn(excluded, contract)

    def test_nested_skill_invocations_are_ordered_and_attributed(self) -> None:
        contract = self.logging_contract()

        self.assertIn("execution order", contract)
        self.assertIn("invoking parent", contract)
        self.assertIn("sub-invocation", contract)
        self.assertIn("already-observed root invocation", contract)
        self.assertIn("before any later eligible event", contract)
        for invocation in (
            "`$agent-task`",
            "`$agent-skills:using-agent-skills`",
            "`$agent-skills:documentation-and-adrs`",
            "`$agent-skills:context-engineering`",
        ):
            with self.subTest(invocation=invocation):
                self.assertIn(invocation, contract)

    def test_redaction_and_omissions_are_explicit(self) -> None:
        contract = self.logging_contract()

        for protected in (
            "credentials",
            "tokens",
            "customer data",
            "regulated data",
            "personal data",
        ):
            with self.subTest(protected=protected):
                self.assertIn(protected, contract)
        self.assertIn("`[REDACTED: {category}]`", contract)
        self.assertIn("before both recording and delivery", contract)
        self.assertIn("Never silently omit or truncate", contract)

    def test_task_template_makes_the_turn_log_discoverable(self) -> None:
        template = normalized(TASK_TEMPLATE)
        contract = self.logging_contract()

        self.assertIn("`logs/LOG-{slug}.md`", template)
        self.assertIn("`spec`, `plan`, `ship`, and `build-all`", template)
        self.assertIn("Initialization does not load or perform turn logging", template)
        self.assertIn("compatibility index for workflow artifacts", template)
        self.assertIn("under `## Supporting Artifacts`", contract)
        self.assertIn("replace the template's `- None.` entry", contract)

    def test_initialization_does_not_load_or_perform_turn_logging(self) -> None:
        contract = self.logging_contract()

        self.assertNotIn("During `init`", contract)
        self.assertNotIn("buffer eligible events", contract)
        self.assertNotIn("Keep `init`, `spec`, and `plan` file-only", contract)

    def test_markdown_log_is_a_named_artifact_exception(self) -> None:
        artifacts = normalized(ARTIFACTS)

        self.assertIn("named lifecycle artifact", artifacts)
        self.assertIn("Markdown `logs/LOG-{slug}.md`", artifacts)
        self.assertIn("[turn-logging.md](turn-logging.md)", artifacts)

    def test_jira_projection_is_live_turn_scoped_and_ticket_scoped(self) -> None:
        tickets = normalized(TICKETS)

        self.assertIn("one logical comment per turn and corresponding ticket", tickets)
        self.assertIn("as soon as the ticket scope is known", tickets)
        self.assertIn("refresh it with each user-visible status message", tickets)
        self.assertIn("picked up or its status or evidence is changed", tickets)
        self.assertIn("Do not fan one turn out to unrelated inventory rows", tickets)
        self.assertIn("`ship` and `build-all`", tickets)

    def test_jira_projection_exposes_current_status_and_resume_signal(self) -> None:
        tickets = normalized(TICKETS)

        for phrase in (
            "`Turn status: In Progress`",
            "`Started`",
            "`Last activity`",
            "exact resume invocation",
            "`Completed`, `Blocked`, or `Degraded`",
            "absence of newer status messages",
            "signal to inspect and resume",
            "never proof of failure",
        ):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, tickets)
        self.assertIn("distinct from the Jira issue's workflow `Status`", tickets)

    def test_jira_projection_is_idempotent_complete_and_read_back(self) -> None:
        tickets = normalized(TICKETS)

        self.assertIn("`agent-task-turn:{slug}:{turn-id}:{jira-key}`", tickets)
        self.assertIn("ordered append-only status segments", tickets)
        self.assertIn("`:event:{sequence}:part:{part}`", tickets)
        self.assertIn("bounded recent comments", tickets)
        self.assertIn("returned comment ID", tickets)
        self.assertIn("preserve all parts in order", tickets)
        self.assertIn("Never truncate", tickets)
        self.assertIn("`Feedback comment` evidence field", tickets)

    def test_direct_build_all_starts_projection_after_verified_planning_read_back(self) -> None:
        planning = normalized(PLANNING)
        build_all = normalized(BUILD_ALL)

        for contract in (planning, build_all):
            with self.subTest(contract=contract[:20]):
                self.assertIn("direct `build-all`", contract)
                self.assertIn("verified child Jira key", contract)
                self.assertIn("during planning", contract)
                self.assertIn("before the next user-visible feedback", contract)

    def test_initial_build_all_projection_backfills_the_complete_same_turn_history(self) -> None:
        contract = self.logging_contract()
        build_all = normalized(BUILD_ALL)

        for phrase in (
            "initial projection",
            "every eligible same-turn feedback",
            "every ordered skill invocation",
            "from the start of the same turn",
            "specification and planning",
        ):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, contract)
                self.assertIn(phrase, build_all)

        self.assertNotIn(
            "does not backfill its earlier specification or planning events",
            contract,
        )
        self.assertNotIn(
            "not the earlier specification or planning events",
            build_all,
        )

    def test_unprojectable_phases_stay_file_only_with_the_exact_gap(self) -> None:
        contract = self.logging_contract()

        for phrase in (
            "verified Jira key",
            "Jira-write authority",
            "file-only",
            "record the exact unprojected gap",
        ):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, contract)

    def test_shipping_paths_reach_the_live_projection(self) -> None:
        shipping = normalized(SHIPPING)
        build_all = normalized(BUILD_ALL)

        self.assertIn("before the first ticket-scoped feedback", shipping)
        self.assertIn("refresh its turn-log comment", shipping)
        self.assertIn("the first verified child Jira key", build_all)
        self.assertIn("turn-log Jira projection", build_all)


if __name__ == "__main__":
    unittest.main()
