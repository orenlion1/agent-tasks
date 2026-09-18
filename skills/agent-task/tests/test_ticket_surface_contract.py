#!/usr/bin/env python3
"""Contract for the provider-neutral ticket-surface lifecycle boundary."""

from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[1]
CORE_CONSUMERS = (
    ROOT / "SKILL.md",
    ROOT / "references" / "planning.md",
    ROOT / "references" / "shipping.md",
    ROOT / "references" / "tickets.md",
)
REMAINING_CONSUMERS = (
    ROOT / "references" / "specification.md",
    ROOT / "references" / "turn-logging.md",
    ROOT / "references" / "build-all.md",
)


def normalized(path: Path) -> str:
    return " ".join(path.read_text(encoding="utf-8").split())


class TicketSurfaceContractTest(unittest.TestCase):
    def test_core_consumers_read_the_recorded_ticket_surface(self) -> None:
        for document in CORE_CONSUMERS:
            text = normalized(document)
            with self.subTest(document=document.relative_to(ROOT)):
                self.assertIn("`Ticket surface`", text)
                self.assertNotIn("`Jira surface`", text)

    def test_remaining_phases_read_the_recorded_ticket_surface(self) -> None:
        for document in REMAINING_CONSUMERS:
            text = normalized(document)
            with self.subTest(document=document.relative_to(ROOT)):
                self.assertIn("`Ticket surface`", text)
                self.assertNotIn("`Jira surface`", text)

    def test_current_lifecycle_prose_does_not_call_every_ticket_a_jira_ticket(self) -> None:
        governed = (ROOT / "SKILL.md", *(ROOT / "references").glob("*.md"))
        self.assertEqual(13, len(governed), "classify every current lifecycle contract")
        for document in governed:
            text = normalized(document)
            with self.subTest(document=document.relative_to(ROOT)):
                self.assertNotIn("Jira ticket", text)
                self.assertNotIn("Jira tickets", text)

    def test_jira_specific_authority_and_operations_remain_explicit(self) -> None:
        shipping = normalized(ROOT / "references" / "shipping.md")
        tickets = normalized(ROOT / "references" / "tickets.md")

        self.assertIn("bounded Jira-write", shipping)
        self.assertIn("live Jira identity", shipping)
        self.assertIn("Perform every Jira read and write", tickets)
        self.assertIn("initialized `Ticket surface`", tickets)

    def test_active_fixture_tasks_use_the_current_record_field(self) -> None:
        fixture_root = ROOT / "evals" / "fixtures" / "agent-task"
        fixture_tasks = tuple(
            fixture_root.glob("*/docs/tasks/TASK-*.md")
        )
        self.assertEqual(
            {
                "custom-status/docs/tasks/TASK-custom-status-required.md",
                "custom-status/docs/tasks/TASK-custom-status.md",
                "github-review/docs/tasks/TASK-github-review-fixture.md",
                "plan-no-authority/docs/tasks/TASK-fixture-planning.md",
                "platform-drift/docs/tasks/TASK-fixture-banner.md",
                "verify-partial/docs/tasks/TASK-fixture-banner.md",
            },
            {str(task.relative_to(fixture_root)) for task in fixture_tasks},
        )
        for task in fixture_tasks:
            text = task.read_text(encoding="utf-8")
            with self.subTest(task=task):
                self.assertIn("- Ticket surface:", text)
                self.assertNotIn("- Jira surface:", text)


if __name__ == "__main__":
    unittest.main()
