#!/usr/bin/env python3
"""Contract for optional Sprint in the task template and Jira synchronization."""

from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[1]
TEMPLATE = ROOT / "assets" / "TASK.md"
TICKETS = ROOT / "references" / "tickets.md"


def flat(text: str) -> str:
    return " ".join(text.split())


class SprintTicketingContractTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.template = TEMPLATE.read_text(encoding="utf-8")
        cls.tickets = TICKETS.read_text(encoding="utf-8")

    def test_task_template_offers_optional_sprint_only(self) -> None:
        self.assertIn("### Sprint (Optional)", self.template)
        self.assertIn("exact Jira sprint name or ID", flat(self.template))
        self.assertLess(
            self.template.index("### Sprint (Optional)"),
            self.template.index("### Release (Optional)"),
        )
        self.assertNotIn("Target Quarter", self.template)

    def test_supplied_sprint_is_resolved_before_jira_writes(self) -> None:
        preflight = self.tickets.split("## Synchronization Preflight", 1)[1].split(
            "## Synchronization\n", 1
        )[0]
        preflight = flat(preflight)
        for requirement in (
            "task's optional Sprint",
            "configured Jira project",
            "paginate relevant boards and sprints",
            "exact name or ID",
            "one unique sprint ID",
            "writable for the Epic and every child issue type",
            "before the first Jira write",
        ):
            with self.subTest(requirement=requirement):
                self.assertIn(requirement, preflight)

    def test_supplied_sprint_is_written_and_read_back_for_every_issue(self) -> None:
        synchronization = self.tickets.split("## Synchronization\n", 1)[1].split(
            "### Ticket Header Schema", 1
        )[0]
        synchronization = flat(synchronization)
        for requirement in (
            "resolved sprint ID",
            "parent Epic and every child",
            "create or update",
            "read back each issue",
            "sprint ID and name",
            "stop synchronization on a mismatch",
        ):
            with self.subTest(requirement=requirement):
                self.assertIn(requirement, synchronization)

    def test_omitted_sprint_never_changes_existing_assignment(self) -> None:
        synchronization = flat(
            self.tickets.split("## Synchronization\n", 1)[1].split(
                "### Ticket Header Schema", 1
            )[0]
        )
        self.assertIn("When Sprint is blank", synchronization)
        self.assertIn("omit the Sprint field on create and update", synchronization)
        self.assertIn("preserve an existing sprint assignment", synchronization)
        self.assertIn("record any Sprint assigned by Jira without changing it", synchronization)
        self.assertNotIn("Target Quarter", self.tickets)


if __name__ == "__main__":
    unittest.main()
