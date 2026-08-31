#!/usr/bin/env python3
"""Contract checks for Jira-backed Ticket Inventory workflows."""

from pathlib import Path
import re
import unittest


ROOT = Path(__file__).resolve().parents[1]


def normalized(path: str) -> str:
    return re.sub(r"\s+", " ", (ROOT / path).read_text(encoding="utf-8")).strip()


class JiraSynchronizationContractTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.guard = normalized("ACTION_ITEMS-jira.md")
        cls.task_workflow = normalized("TASK-WORKFLOW.md")
        cls.task_flow = normalized("TASK-FLOW-DIAGRAM.md")
        cls.task_template = normalized("TASK.md")
        cls.ticket_table = normalized("TICKET-TABLE.md")
        cls.run_plan = normalized("RUN-PLAN.md")

    def test_planning_and_execution_entry_points_load_the_guard(self) -> None:
        for name, document in {
            "TASK-WORKFLOW.md": self.task_workflow,
            "TICKET-TABLE.md": self.ticket_table,
            "RUN-PLAN.md": self.run_plan,
        }.items():
            with self.subTest(document=name):
                self.assertIn("ACTION_ITEMS-jira.md", document)
        self.assertIn("planning-only path", self.task_workflow)
        self.assertIn("planning-only path", self.ticket_table)
        self.assertIn("execution/synchronization path", self.run_plan)
        self.assertIn("batch-wide duplicate", self.run_plan)

    def test_task_flow_routes_ticket_planning_through_the_guard(self) -> None:
        for name, document in {
            "TASK.md": self.task_template,
            "TASK-WORKFLOW.md": self.task_workflow,
            "TASK-FLOW-DIAGRAM.md": self.task_flow,
        }.items():
            with self.subTest(document=name):
                self.assertIn('jira["ACTION_ITEMS-jira.md', document)
                self.assertIn("workflow --> jira", document)
                self.assertIn("jira --> tickets", document)

    def test_planning_inventory_is_sync_ready_without_authorizing_jira_writes(self) -> None:
        self.assertIn("| Jira Key |", self.ticket_table)
        self.assertIn("| Status |", self.ticket_table)
        self.assertIn("Pending Jira sync", self.ticket_table)
        self.assertIn("Do not create external tracker issues", self.ticket_table)
        self.assertIn("do not create or transition Jira issues", self.guard)

    def test_terminal_authority_is_bounded_to_ticket_execution(self) -> None:
        self.assertIn(
            "authorizes Jira writes only when the requested scope executes or synchronizes "
            "the current Ticket Inventory",
            self.guard,
        )
        self.assertIn("Merging planning artifacts alone remains planning only", self.guard)

    def test_complete_duplicate_preflight_precedes_every_jira_write(self) -> None:
        preflight = "Complete this preflight for the entire inventory before the first Jira write"
        creation = "For every unmapped ticket, create exactly one child"
        self.assertIn(preflight, self.guard)
        self.assertIn("project-wide", self.guard)
        self.assertIn("parent-wide", self.guard)
        self.assertIn("stable local Ticket ID is the primary identity", self.guard)
        self.assertIn("ID and normalized summary resolve to different issues", self.guard)
        self.assertLess(self.guard.index(preflight), self.guard.index(creation))

    def test_verified_jira_key_is_the_first_lookup_on_rerun(self) -> None:
        self.assertIn(
            "A non-placeholder Jira Key already stored in the local inventory is the first lookup",
            self.guard,
        )
        self.assertIn("stored key conflicts with the local ID or verified parent", self.guard)

    def test_create_map_transition_and_inventory_updates_are_read_back(self) -> None:
        for required in (
            "Map one unambiguous existing child instead of creating a duplicate",
            "verify its Jira key, parent, issue type, summary, and status",
            "Persist that verified key and status to the local Ticket Inventory immediately",
            "Use only transitions returned as available by the live Jira workflow",
            "read the status back, and update the local row",
        ):
            with self.subTest(required=required):
                self.assertIn(required, self.guard)

    def test_parent_epic_tracks_execution_and_completion(self) -> None:
        self.assertIn("Transition the verified parent epic to `In Progress`", self.guard)
        self.assertIn(
            "Do not transition the parent epic to `Done` until every child is verified `Done`",
            self.guard,
        )

    def test_release_metadata_never_creates_a_fake_jira_version(self) -> None:
        self.assertIn("Never invent or create a version", self.guard)
        self.assertIn(
            "Only an explicit requirement that the Release be a Jira fixVersion makes it required",
            self.guard,
        )

    def test_late_reconciliation_preserves_truthful_transition_history(self) -> None:
        self.assertIn("If work began before Jira synchronization", self.guard)
        self.assertIn("do not backdate or fabricate transition evidence", self.guard)
        self.assertIn(
            "Never move an existing Jira issue backward solely to synthesize history",
            self.guard,
        )

    def test_partial_failure_and_local_divergence_fail_closed(self) -> None:
        for required in (
            "Validate that every local row is uniquely identified and writable before Jira mutation",
            "stop the batch before further mutation",
            "Report success and failure counts, all partial failures",
            "never describe a partially completed batch as synchronized or complete",
        ):
            with self.subTest(required=required):
                self.assertIn(required, self.guard)

    def test_done_requires_remote_merge_and_deployment_evidence_when_applicable(self) -> None:
        self.assertIn("pull request is merged through the protected path", self.guard)
        self.assertIn("exact deployed-revision", self.guard)
        self.assertIn("applicable live read-back evidence", self.guard)


if __name__ == "__main__":
    unittest.main()
