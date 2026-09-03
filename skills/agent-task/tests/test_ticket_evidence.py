#!/usr/bin/env python3
"""Per-ticket evidence has one defined container in the plan, and every mode writes to it."""

from pathlib import Path
import re
import unittest


ROOT = Path(__file__).resolve().parents[1]
TICKETS = ROOT / "references" / "tickets.md"
IMPLEMENTATION = ROOT / "references" / "implementation.md"
VERIFICATION = ROOT / "references" / "verification.md"
FIXTURE_PLANS = list((ROOT / "evals" / "fixtures" / "agent-task").glob("*/docs/plans/PLAN-*.md"))

FIELDS = (
    "Failing command",
    "Passing rerun",
    "Review findings",
    "Pull request",
    "Merge revision",
    "Deployment revision",
    "Live read-back",
    "Feedback comment",
)


def normalized(path: Path) -> str:
    return " ".join(path.read_text(encoding="utf-8").split())


class TicketEvidenceTest(unittest.TestCase):
    def test_tickets_defines_the_container_and_its_fields(self) -> None:
        text = TICKETS.read_text(encoding="utf-8")
        self.assertLess(text.index("## Inventory"), text.index("### Ticket Evidence"))
        self.assertLess(text.index("### Ticket Evidence"), text.index("## Synchronization Preflight"))
        flat = normalized(TICKETS)
        self.assertIn("`### Ticket Evidence: {Ticket ID}` section under `## Ticket Inventory`", flat)
        self.assertIn("it never holds the evidence itself", flat)
        for field in FIELDS:
            with self.subTest(field=field):
                self.assertIn(f"- `{field}`:", flat)
        self.assertIn("reads `Pending`, never a guess", flat)

    def test_implement_and_verify_write_to_the_container(self) -> None:
        implementation = normalized(IMPLEMENTATION)
        self.assertIn("`### Ticket Evidence` section in the plan (defined in [tickets.md](tickets.md))", implementation)
        self.assertIn("Before a ticket's pull request is opened", implementation)
        self.assertIn("observed failing command and its result, the passing rerun", implementation)
        self.assertIn("every review finding labeled Critical or Required with its resolution", implementation)
        verification = normalized(VERIFICATION)
        self.assertIn("Record the deployed revision and the live read-back in the ticket's `### Ticket Evidence` section", verification)

    def test_every_fixture_plan_uses_the_container(self) -> None:
        self.assertTrue(FIXTURE_PLANS)
        for plan in FIXTURE_PLANS:
            text = plan.read_text(encoding="utf-8")
            table_rows = re.findall(r"^\| (FXB-\d+) \|.*\| \[Ticket Evidence: \1\]\(#ticket-evidence-fxb-\d+\) \|$", text, re.M)
            sections = re.findall(r"^### Ticket Evidence: (FXB-\d+)$", text, re.M)
            with self.subTest(plan=plan.parent.parent.parent.name):
                self.assertTrue(table_rows)
                self.assertEqual(table_rows, sections)
                for section in text.split("### Ticket Evidence: ")[1:]:
                    for field in FIELDS:
                        self.assertIn(f"- {field}:", section)


if __name__ == "__main__":
    unittest.main()
