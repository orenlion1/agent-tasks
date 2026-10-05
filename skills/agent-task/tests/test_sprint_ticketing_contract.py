#!/usr/bin/env python3
"""Contract for optional Sprint in the task template and Jira synchronization."""

import json
from pathlib import Path
import re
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
        cls.preflight = cls.tickets.split("## Synchronization Preflight", 1)[1].split(
            "## Synchronization\n", 1
        )[0]
        cls.synchronization = cls.tickets.split("## Synchronization\n", 1)[1].split(
            "### Ticket Header Schema", 1
        )[0]

    def require(self, text: str, *requirements: str) -> None:
        normalized = flat(text).casefold()
        missing = [phrase for phrase in requirements if flat(phrase).casefold() not in normalized]
        self.assertFalse(missing, f"Missing mandatory Sprint instructions: {missing}")

    def test_task_template_offers_optional_sprint_only(self) -> None:
        self.assertIn("### Sprint (Optional)", self.template)
        self.assertIn("exact Jira sprint name or ID", flat(self.template))
        self.assertLess(
            self.template.index("### Sprint (Optional)"),
            self.template.index("### Release (Optional)"),
        )
        self.assertNotIn("Target Quarter", self.template)

    def test_supplied_sprint_is_resolved_before_jira_writes(self) -> None:
        self.require(
            self.preflight,
            "Blank Sprint: skip discovery",
            "configured Jira project",
            "paginate boards and sprints",
            "exact name or ID",
            "one unique active/future sprint ID",
            "before the first Jira write",
            "never create a sprint or switch providers",
        )

    def test_project_board_discovery_includes_simple_and_deduplicates_sprints(self) -> None:
        self.require(
            self.preflight,
            "sprint-enabled `scrum`/`simple` boards",
            "deduplicate by sprint ID",
            "associated with the configured Jira project",
        )

    def test_sprint_eligibility_does_not_gate_or_assign_the_parent_epic(self) -> None:
        self.require(
            self.preflight,
            "Supplied Sprint: keep Epic Sprint; use independently schedulable children",
            "do not require Epic Sprint writability",
        )
        self.require(self.synchronization, "preserve the parent Epic's Sprint")
        self.assertNotIn("writable for the Epic and every child issue type", flat(self.preflight))
        self.assertNotIn("set the resolved sprint ID on the parent Epic", flat(self.synchronization))

    def test_live_field_identity_and_provider_capability_precede_writes(self) -> None:
        self.require(
            self.preflight,
            "Resolve the field ID from live metadata",
            "unique project issue Sprint ID/name/board matching live sprint reads",
            "never hardcode",
            "Check create/update separately",
            "metadata unavailable",
            "does not prove writability",
        )

    def test_acli_create_uses_its_native_custom_field_schema(self) -> None:
        self.require(
            self.tickets,
            "acli jira workitem create --generate-json",
            "additionalAttributes",
            "numeric sprint ID",
            "not `fields` or `customFields`",
        )

    def test_documented_acli_payload_is_valid_json_with_numeric_dynamic_sprint(self) -> None:
        payloads = [
            json.loads(match.group(1))
            for match in re.finditer(r"(?ms)^```json[ \t]*\n(.*?)^```[ \t]*$", self.tickets)
        ]
        sprint_payloads = [
            payload for payload in payloads
            if isinstance(payload, dict) and "additionalAttributes" in payload
        ]
        self.assertTrue(sprint_payloads, "Document a native ACLI JSON create payload")
        for payload in sprint_payloads:
            with self.subTest(payload=payload):
                self.assertNotIn("fields", payload)
                self.assertNotIn("customFields", payload)
                attributes = payload["additionalAttributes"]
                self.assertIsInstance(attributes, dict)
                sprint_fields = [
                    (field_id, value) for field_id, value in attributes.items()
                    if re.search(r"<[^>]+>", field_id)
                ]
                self.assertEqual(1, len(sprint_fields), "Use one verified Sprint field placeholder")
                field_id, sprint_id = sprint_fields[0]
                self.assertIs(type(sprint_id), int, "ACLI requires an ID, not a name, array, or string")
                self.assertGreater(sprint_id, 0)

    def test_existing_matching_child_preserves_sprint_without_assignment(self) -> None:
        self.require(
            self.preflight + self.synchronization,
            "Matching child: omit Sprint update; verify unchanged",
        )

    def test_existing_mismatched_child_blocks_unsupported_update_before_batch_writes(self) -> None:
        self.require(
            self.preflight + self.synchronization,
            "For mismatches, require edit/assignment support",
            "stop the whole batch before the first Jira write (including parent)",
            "do not invent custom-field edit support",
        )

    def test_assignment_is_explicit_and_read_back_with_the_sprint_field(self) -> None:
        self.require(
            self.synchronization,
            "numeric sprint ID",
            "eligible children",
            "read back each issue",
            "require ID/name match or stop sync",
            "ACLI defaults omit it",
            "--fields",
            "Description alone cannot assign Sprint",
        )
        self.assertIn("Historical closed sprint entries may remain", flat(self.synchronization))

    def test_omitted_sprint_never_changes_existing_assignment(self) -> None:
        synchronization = flat(self.synchronization)
        self.assertIn("When Sprint is blank", synchronization)
        self.assertIn("omit the Sprint field on create and update", synchronization)
        self.assertIn("preserve an existing sprint assignment", synchronization)
        self.assertIn("record any Sprint assigned by Jira without changing it", synchronization)
        self.assertNotIn("Target Quarter", self.tickets)


if __name__ == "__main__":
    unittest.main()
