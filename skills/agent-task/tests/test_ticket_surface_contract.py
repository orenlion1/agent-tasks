#!/usr/bin/env python3
"""Contract for the provider-neutral ticket-surface lifecycle boundary."""

from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[1]
CORE_CONSUMERS = (
    ROOT / "SKILL.md",
    ROOT / "references" / "planning.md",
    ROOT / "references" / "implementation.md",
    ROOT / "references" / "tickets.md",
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

    def test_jira_specific_authority_and_operations_remain_explicit(self) -> None:
        implementation = normalized(ROOT / "references" / "implementation.md")
        tickets = normalized(ROOT / "references" / "tickets.md")

        self.assertIn("bounded Jira-write", implementation)
        self.assertIn("live Jira identity", implementation)
        self.assertIn("Perform every Jira read and write", tickets)
        self.assertIn("initialized `Ticket surface`", tickets)


if __name__ == "__main__":
    unittest.main()
