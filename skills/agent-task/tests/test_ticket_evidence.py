#!/usr/bin/env python3
"""Per-ticket evidence has one defined container in the plan, and every mode writes to it."""

from pathlib import Path
import re
import unittest


ROOT = Path(__file__).resolve().parents[1]
TICKETS = ROOT / "references" / "tickets.md"
SHIPPING = ROOT / "references" / "shipping.md"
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

TICKET_ID = re.compile(r"^[A-Z]+-\d+$")
# Keep letter matching ASCII while sharing TICKET_ID's Unicode digit semantics.
TICKET_ID_CANDIDATE = re.compile(r"^[A-Za-z]+-\d+$")
TABLE_HEADER = ("Ticket ID", "Summary", "Jira Key", "Status", "Dependencies", "Evidence")
SEPARATOR_CELL = re.compile(r"^:?-{3,}:?$")


def validated_evidence_rows(text: str) -> list[str]:
    inventory_headings = list(
        re.finditer(r"(?m)^##[ \t]+Ticket[ \t]+Inventory.*$", text)
    )
    if len(inventory_headings) != 1 or inventory_headings[0].group() != "## Ticket Inventory":
        raise ValueError("plan must contain exactly one exact Ticket Inventory heading")
    inventory_heading = inventory_headings[0]
    remainder = text[inventory_heading.end() :]
    subtree_boundary = re.search(r"(?m)^#{1,2}(?!#)(?:[ \t]+.*)?$", remainder)
    subtree = remainder[: subtree_boundary.start()] if subtree_boundary else remainder
    evidence_heading = re.search(
        r"(?m)^#{3,}[ \t]+Ticket[ \t]+Evidence.*$", subtree
    )
    if evidence_heading is None:
        raise ValueError("Ticket Inventory must end at a Ticket Evidence heading")
    if re.fullmatch(r"### Ticket Evidence: [A-Z]+-\d+", evidence_heading.group()) is None:
        raise ValueError("Ticket Inventory must end at an exact Ticket Evidence heading")
    inventory = subtree[: evidence_heading.start()]
    ticket_ids: list[str] = []
    header_count = 0
    separator_count = 0
    for line in inventory.splitlines():
        stripped = line.strip()
        if stripped.startswith("|") and not line.startswith("|"):
            indented_cells = [cell.strip() for cell in stripped.split("|")[1:-1]]
            indented_lead = indented_cells[0] if indented_cells else ""
            has_indented_table_lead = (
                indented_lead == TABLE_HEADER[0]
                or TICKET_ID_CANDIDATE.fullmatch(indented_lead) is not None
                or SEPARATOR_CELL.fullmatch(indented_lead) is not None
            )
            if (
                has_indented_table_lead
                and stripped.count("|") >= 6
            ):
                raise ValueError(
                    "inventory table rows must start at the leading pipe delimiter"
                )
            continue
        if not line.startswith("|"):
            unindented = line.rstrip()
            first_cell = unindented.split("|", 1)[0].strip()
            has_table_lead = (
                first_cell == TABLE_HEADER[0]
                or TICKET_ID_CANDIDATE.fullmatch(first_cell) is not None
                or SEPARATOR_CELL.fullmatch(first_cell) is not None
            )
            if (
                has_table_lead
                and unindented.count("|") >= 5
            ):
                raise ValueError("inventory table rows must start with a pipe delimiter")
            continue
        if not line.endswith("|"):
            raise ValueError("every inventory table row must end with a pipe delimiter")
        cells = [cell.strip() for cell in line.split("|")[1:-1]]
        if tuple(cells) == TABLE_HEADER:
            header_count += 1
            if header_count > 1 or separator_count or ticket_ids:
                raise ValueError("inventory must contain exactly one exact table header first")
            continue
        if len(cells) == 6 and all(SEPARATOR_CELL.fullmatch(cell) for cell in cells):
            separator_count += 1
            if header_count != 1:
                raise ValueError("inventory must contain exactly one exact table header first")
            if separator_count > 1 or ticket_ids:
                raise ValueError(
                    "inventory must contain exactly one exact separator after its header"
                )
            continue
        if header_count != 1 or separator_count != 1:
            raise ValueError(
                "inventory data must follow exactly one exact table header and separator"
            )
        if not cells or not TICKET_ID.fullmatch(cells[0]):
            raise ValueError("every inventory data row must start with a valid Ticket ID")
        if len(cells) != 6:
            raise ValueError("every inventory row must have exactly six columns")
        ticket_id = cells[0]
        expected = f"[Ticket Evidence: {ticket_id}](#ticket-evidence-{ticket_id.lower()})"
        if cells[5].count("[Ticket Evidence:") != 1:
            raise ValueError("every inventory row must contain exactly one exact Ticket Evidence link")
        if cells[5] != expected:
            if f"[Ticket Evidence: {ticket_id}]" in cells[5]:
                raise ValueError("the evidence fragment must equal the lowercase Ticket ID")
            raise ValueError("every inventory row must contain exactly one exact Ticket Evidence link")
        ticket_ids.append(ticket_id)
    if header_count != 1 or separator_count != 1:
        raise ValueError("inventory must contain exactly one exact table header and separator")
    if len(ticket_ids) != len(set(ticket_ids)):
        raise ValueError("inventory Ticket IDs must be unique")
    evidence_headings = re.findall(
        r"(?m)^#{3,}[ \t]+Ticket[ \t]+Evidence.*$", subtree
    )
    if any(
        re.fullmatch(r"### Ticket Evidence: [A-Z]+-\d+", heading) is None
        for heading in evidence_headings
    ):
        raise ValueError("every Ticket Evidence heading in the subtree must be exact")
    evidence_ids = [
        heading.removeprefix("### Ticket Evidence: ") for heading in evidence_headings
    ]
    if ticket_ids != evidence_ids:
        raise ValueError("inventory rows must exactly match evidence sections in its subtree")
    return ticket_ids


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

    def test_ship_writes_every_evidence_stage_to_the_container(self) -> None:
        shipping = normalized(SHIPPING)
        self.assertIn("`### Ticket Evidence` section in the plan (defined in [tickets.md](tickets.md))", shipping)
        self.assertIn("Before a ticket's pull request is opened", shipping)
        self.assertIn("observed failing command and its result, the passing rerun", shipping)
        self.assertIn("every review finding labeled Critical or Required with its resolution", shipping)
        self.assertIn("Record deployed revision and live read-back", shipping)

    def test_every_fixture_plan_uses_the_container(self) -> None:
        self.assertTrue(FIXTURE_PLANS)
        for plan in FIXTURE_PLANS:
            text = plan.read_text(encoding="utf-8")
            table_rows = validated_evidence_rows(text)
            sections = re.findall(r"^### Ticket Evidence: ([A-Z]+-\d+)$", text, re.M)
            with self.subTest(plan=plan.parent.parent.parent.name):
                self.assertTrue(table_rows)
                self.assertEqual(table_rows, sections)
                for section in text.split("### Ticket Evidence: ")[1:]:
                    for field in FIELDS:
                        self.assertIn(f"- {field}:", section)

    def test_malformed_evidence_links_and_duplicate_ids_are_rejected(self) -> None:
        prefix = """\
## Ticket Inventory

| Ticket ID | Summary | Jira Key | Status | Dependencies | Evidence |
| --- | --- | --- | --- | --- | --- |
| BAD-1 | Valid | X-1 | Done | None | [Ticket Evidence: BAD-1](#ticket-evidence-bad-1) |
"""
        boundary = "\n### Ticket Evidence: BAD-1\n"
        cases = (
            (
                "missing",
                prefix + "| BAD-2 | Broken | X-2 | Done | None | Missing |\n" + boundary,
                "exactly one exact Ticket Evidence link",
            ),
            (
                "multiple",
                prefix
                + "| BAD-2 | Broken | X-2 | Done | None | [Ticket Evidence: WRONG-2](#ticket-evidence-wrong-2) [Ticket Evidence: BAD-2](#ticket-evidence-bad-2) |\n"
                + boundary,
                "exactly one exact Ticket Evidence link",
            ),
            (
                "wrong fragment",
                prefix
                + "| BAD-2 | Broken | X-2 | Done | None | [Ticket Evidence: BAD-2](#ticket-evidence-wrong-2) |\n"
                + boundary,
                "fragment must equal",
            ),
            (
                "duplicate",
                prefix
                + "| BAD-1 | Duplicate | X-2 | Done | None | [Ticket Evidence: BAD-1](#ticket-evidence-bad-1) |\n"
                + boundary,
                "Ticket IDs must be unique",
            ),
            (
                "invalid ID",
                prefix
                + "| bad-2 | Broken | X-2 | Done | None | [Ticket Evidence: bad-2](#ticket-evidence-bad-2) |\n"
                + boundary,
                "valid Ticket ID",
            ),
            (
                "five columns",
                prefix + "| BAD-2 | Broken | X-2 | Done | Missing |\n" + boundary,
                "exactly six columns",
            ),
            (
                "malformed separator",
                prefix + "| --- | broken | --- | --- | --- | --- |\n" + boundary,
                "valid Ticket ID",
            ),
            (
                "near-miss header",
                prefix.replace("| Ticket ID | Summary |", "| Ticket ID | Wrong |")
                + boundary,
                "exact table header",
            ),
            (
                "missing header",
                prefix.replace(
                    "| Ticket ID | Summary | Jira Key | Status | Dependencies | Evidence |\n",
                    "",
                )
                + boundary,
                "exact table header",
            ),
            (
                "duplicate header",
                prefix
                + "| Ticket ID | Summary | Jira Key | Status | Dependencies | Evidence |\n"
                + boundary,
                "exact table header",
            ),
            (
                "missing separator",
                prefix.replace("| --- | --- | --- | --- | --- | --- |\n", "")
                + boundary,
                "header and separator",
            ),
            (
                "duplicate separator",
                prefix + "| --- | --- | --- | --- | --- | --- |\n" + boundary,
                "exact separator",
            ),
            (
                "trailing table garbage",
                prefix
                + "| BAD-2 | Broken | X-2 | Done | None | [Ticket Evidence: BAD-2](#ticket-evidence-bad-2) | ignored\n"
                + boundary,
                "end with a pipe delimiter",
            ),
            (
                "missing leading delimiter",
                prefix
                + "BAD-2 | Broken | X-2 | Done | None | [Ticket Evidence: BAD-2](#ticket-evidence-bad-2) |\n"
                + boundary,
                "start with a pipe delimiter",
            ),
            (
                "missing leading delimiter with trailing whitespace",
                prefix
                + "BAD-2 | Broken | X-2 | Done | None | [Ticket Evidence: BAD-2](#ticket-evidence-bad-2) |  \n"
                + boundary,
                "start with a pipe delimiter",
            ),
            (
                "missing leading and closing delimiters",
                prefix
                + "BAD-2 | Broken | X-2 | Done | None | [Ticket Evidence: BAD-2](#ticket-evidence-bad-2)\n"
                + boundary,
                "start with a pipe delimiter",
            ),
            (
                "invalid ID missing leading delimiter",
                prefix
                + "bad-2 | Broken | X-2 | Done | None | [Ticket Evidence: bad-2](#ticket-evidence-bad-2) |\n"
                + boundary,
                "start with a pipe delimiter",
            ),
            (
                "Unicode digit ID missing leading delimiter",
                prefix
                + "BAD-٢ | Broken | X-2 | Done | None | [Ticket Evidence: BAD-٢](#ticket-evidence-bad-٢) |\n"
                + boundary,
                "start with a pipe delimiter",
            ),
            (
                "indented leading delimiter",
                prefix
                + "  | BAD-2 | Broken | X-2 | Done | None | [Ticket Evidence: BAD-2](#ticket-evidence-bad-2) |\n"
                + boundary,
                "start at the leading pipe delimiter",
            ),
            (
                "indented leading delimiter with trailing whitespace",
                prefix
                + "  | BAD-2 | Broken | X-2 | Done | None | [Ticket Evidence: BAD-2](#ticket-evidence-bad-2) |  \n"
                + boundary,
                "start at the leading pipe delimiter",
            ),
            (
                "indented row missing closing delimiter",
                prefix
                + "  | BAD-2 | Broken | X-2 | Done | None | [Ticket Evidence: BAD-2](#ticket-evidence-bad-2)\n"
                + boundary,
                "start at the leading pipe delimiter",
            ),
            (
                "indented invalid ID",
                prefix
                + "  | bad-2 | Broken | X-2 | Done | None | [Ticket Evidence: bad-2](#ticket-evidence-bad-2) |\n"
                + boundary,
                "start at the leading pipe delimiter",
            ),
            (
                "indented mixed-case invalid ID",
                prefix
                + "  | Bad-2 | Broken | X-2 | Done | None | [Ticket Evidence: Bad-2](#ticket-evidence-bad-2) |\n"
                + boundary,
                "start at the leading pipe delimiter",
            ),
            (
                "indented header",
                prefix
                + "  | Ticket ID | Summary | Jira Key | Status | Dependencies | Evidence |\n"
                + boundary,
                "start at the leading pipe delimiter",
            ),
            (
                "indented separator",
                prefix + "  | --- | --- | --- | --- | --- | --- |\n" + boundary,
                "start at the leading pipe delimiter",
            ),
            (
                "header missing leading delimiter",
                prefix
                + "Ticket ID | Summary | Jira Key | Status | Dependencies | Evidence |\n"
                + boundary,
                "start with a pipe delimiter",
            ),
            (
                "separator missing leading delimiter",
                prefix + "--- | --- | --- | --- | --- | --- |\n" + boundary,
                "start with a pipe delimiter",
            ),
        )
        for name, malformed, error in cases:
            with self.subTest(name=name), self.assertRaisesRegex(ValueError, error):
                validated_evidence_rows(malformed)

    def test_ticket_inventory_boundaries_must_be_exact_and_complete(self) -> None:
        valid_row = "| IN-1 | Valid | X-1 | Done | None | [Ticket Evidence: IN-1](#ticket-evidence-in-1) |"
        valid_table = (
            "| Ticket ID | Summary | Jira Key | Status | Dependencies | Evidence |\n"
            "| --- | --- | --- | --- | --- | --- |\n"
            f"{valid_row}"
        )
        for near_miss in (
            "### Ticket Inventory",
            "## Ticket Inventory extra",
            "## Ticket Inventory:",
            "## Ticket Inventory ",
            "## Ticket Inventory extra\n## Ticket Inventory",
            "##  Ticket Inventory\n## Ticket Inventory",
            "## Ticket Inventory\n##  Ticket Inventory",
        ):
            with self.subTest(near_miss=near_miss), self.assertRaisesRegex(
                ValueError, "exact Ticket Inventory"
            ):
                validated_evidence_rows(
                    f"{near_miss}\n\n{valid_row}\n\n### Ticket Evidence: IN-1\n"
                )
        with self.assertRaisesRegex(ValueError, "exactly one exact Ticket Inventory"):
            validated_evidence_rows(
                "## Ticket Inventory\n\n"
                f"{valid_row}\n\n### Ticket Evidence: IN-1\n\n"
                "## Ticket Inventory\n"
            )
        with self.assertRaisesRegex(ValueError, "must end at a Ticket Evidence"):
            validated_evidence_rows(f"## Ticket Inventory\n\n{valid_row}\n")
        for boundary in ("# Other Section", "## Other Section"):
            with self.subTest(boundary=boundary), self.assertRaisesRegex(
                ValueError, "must end at a Ticket Evidence"
            ):
                validated_evidence_rows(
                    "## Ticket Inventory\n\n"
                    f"{valid_row}\n\n{boundary}\n\n### Ticket Evidence: IN-1\n"
                )
        for near_miss in (
            "### Ticket Evidence garbage",
            "### Ticket Evidence:malformed",
            "### Ticket Evidence: lowercase-1",
            "### Ticket Evidence: IN-1 ",
            "### Ticket Evidence garbage\n### Ticket Evidence: IN-1",
            "### Ticket Evidence: IN-1\n### Ticket Evidence garbage",
            "### Ticket Evidence: IN-1\n#### Ticket Evidence: BAD-1",
            "###  Ticket Evidence: BAD-1\n### Ticket Evidence: IN-1",
            "### Ticket Evidence: IN-1\n#123\n### Ticket Evidence garbage",
        ):
            with self.subTest(near_miss=near_miss), self.assertRaisesRegex(
                ValueError, "exact Ticket Evidence|Ticket Evidence headings?.*exact"
            ):
                validated_evidence_rows(
                    f"## Ticket Inventory\n\n{valid_table}\n\n{near_miss}\n"
                )

    def test_evidence_sections_after_inventory_subtree_do_not_satisfy_rows(self) -> None:
        text = """\
## Ticket Inventory

| Ticket ID | Summary | Jira Key | Status | Dependencies | Evidence |
| --- | --- | --- | --- | --- | --- |
| IN-1 | First | X-1 | Done | None | [Ticket Evidence: IN-1](#ticket-evidence-in-1) |
| IN-2 | Second | X-2 | Done | None | [Ticket Evidence: IN-2](#ticket-evidence-in-2) |

### Ticket Evidence: IN-1

## Other Section

### Ticket Evidence: IN-2
"""
        with self.assertRaisesRegex(ValueError, "exactly match evidence sections"):
            validated_evidence_rows(text)

    def test_pipe_rows_outside_ticket_inventory_are_ignored(self) -> None:
        text = """\
| OUT-1 | Before inventory | X-0 | Done | None | Missing |

## Ticket Inventory

Use `A | B | C | D | E | F` to describe the state.
  | A | B | C | D | E | F |

| Ticket ID | Summary | Jira Key | Status | Dependencies | Evidence |
| --- | --- | --- | --- | --- | --- |
| IN-1 | Valid | X-1 | Done | None | [Ticket Evidence: IN-1](#ticket-evidence-in-1) |

### Ticket Evidence: IN-1

| OUT-2 | After inventory | X-2 | Done | None | Missing |
"""
        self.assertEqual(["IN-1"], validated_evidence_rows(text))


if __name__ == "__main__":
    unittest.main()
