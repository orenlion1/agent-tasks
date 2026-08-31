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
        cls.guard = normalized("RUN-PLAN.md")
        cls.planning = normalized("TICKET-TABLE.md")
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
                self.assertNotIn("ACTION_ITEMS-jira.md", document)
        self.assertIn("Jira ticket creation and synchronization rules", self.task_workflow)
        self.assertIn("Jira ticket creation and synchronization rules", self.ticket_table)
        self.assertIn("execution/synchronization contract", self.run_plan)
        self.assertIn("batch-wide duplicate", self.run_plan)

    def test_task_and_workflow_diagrams_route_ticket_planning_directly(self) -> None:
        for name, document in {
            "TASK.md": self.task_template,
            "TASK-WORKFLOW.md": self.task_workflow,
        }.items():
            with self.subTest(document=name):
                self.assertIn("Team activities", document)
                self.assertIn("Create plan/tickets", document)
                self.assertIn("Implement Plan", document)
                self.assertIn("Fully deployed", document)
                self.assertIn("spec-driven-development", document)
                self.assertIn("documentation-and-adrs", document)
                self.assertNotIn("ACTION_ITEMS-jira.md<br/>", document)
        self.assertIn("Team activities", self.task_flow)
        self.assertIn("Initialize Task - Defect/Enhancement", self.task_flow)
        self.assertIn("Create spec", self.task_flow)
        self.assertIn("Create plan/tickets", self.task_flow)
        self.assertIn("Implement Plan", self.task_flow)
        self.assertIn("Fully deployed", self.task_flow)
        self.assertIn("docs/specs/{epic-or-ticket-id}-{slug}.md", self.task_flow)
        self.assertIn("docs/plan/{epic-or-ticket-id}-{slug}.md", self.task_flow)
        self.assertIn('create_spec -->|"invokes"| using_skills', self.task_flow)
        self.assertIn('using_skills -->|"routes"| spec_driven', self.task_flow)
        self.assertIn('using_skills -->|"routes"| docs_adrs', self.task_flow)
        self.assertIn('using_skills -->|"routes"| browser_testing', self.task_flow)
        self.assertIn('using_skills -->|"routes"| api_design', self.task_flow)
        self.assertIn('spec_driven -->|"creates"| spec', self.task_flow)
        self.assertNotIn("ACTION_ITEMS-jira.md", self.task_flow)

    def test_push_and_merge_routes_review_before_git_workflow(self) -> None:
        self.assertIn('push_merge -->|"invokes"| using_skills', self.task_flow)
        self.assertIn('using_skills -->|"routes"| code_review', self.task_flow)
        self.assertIn('code_review -->|"invokes"| correctness', self.task_flow)
        self.assertIn('subgraph axis_review["5 Axis code review"] direction LR', self.task_flow)
        self.assertIn('correctness["correctness"] --> readability["readability"]', self.task_flow)
        self.assertIn('readability --> architecture["architecture"]', self.task_flow)
        self.assertIn('architecture --> security["security"]', self.task_flow)
        self.assertIn('security --> performance["performance"]', self.task_flow)
        self.assertIn('code_review -->|"routes"| git_workflow', self.task_flow)

    def test_planning_inventory_is_sync_ready_with_jira_write_authorization(self) -> None:
        self.assertIn("| Jira Key |", self.ticket_table)
        self.assertIn("| Status |", self.ticket_table)
        self.assertIn("Pending Jira sync", self.ticket_table)
        self.assertIn("supports creating and modifying the corresponding Jira tickets", self.ticket_table)
        self.assertIn("Jira ticket creation, modification, parent-Epic creation, and transitions are permitted", self.ticket_table)

    def test_task_workflow_names_spec_and_plan_after_epic_or_ticket_identity(self) -> None:
        self.assertIn("docs/specs/{epic-or-ticket-id}-{slug}.md", self.task_workflow)
        self.assertIn("docs/plan/{epic-or-ticket-id}-{slug}.md", self.task_workflow)
        self.assertIn("same identity prefix", self.task_workflow)
        self.assertIn("append or update the `## Ticket Inventory` section", self.task_workflow)
        self.assertIn("live read-back Jira IDs and statuses", self.task_workflow)
        self.assertIn("docs/plan/{epic-or-ticket-id}-{slug}.md", self.planning)

    def test_task_md_routes_planning_and_implementation_from_canonical_targets(self) -> None:
        for required in (
            "docs/task/{epic-or-ticket-id}-{slug}.md: create plan from SPEC.md",
            "docs/task/{epic-or-ticket-id}-{slug}.md: implement plan from docs/plan/{epic-or-ticket-id}-{slug}.md",
            "Read `docs/task/{epic-or-ticket-id}-{slug}.md` first",
            "Execute [RUN-PLAN.md](~/dev/adlc/RUN-PLAN.md) against that identity-matched plan",
            "do not search for or create `tasks/plan.md` or",
            "do not substitute generic `tasks/plan.md` or",
        ):
            with self.subTest(required=required):
                self.assertIn(required, self.task_template)
        self.assertIn("docs/task/{epic-or-ticket-id}-{slug}.md: create plan from SPEC.md", self.task_flow)
        self.assertIn(
            "docs/task/{epic-or-ticket-id}-{slug}.md: implement plan from docs/plan/{epic-or-ticket-id}-{slug}.md",
            self.task_flow,
        )
        self.assertIn("docs/task/{epic-or-ticket-id}-{slug}.md: create plan from SPEC.md", self.task_workflow)
        self.assertIn(
            "docs/task/{epic-or-ticket-id}-{slug}.md: implement plan from docs/plan/{epic-or-ticket-id}-{slug}.md",
            self.task_workflow,
        )

    def test_run_plan_reads_and_writes_the_identity_bearing_plan(self) -> None:
        self.assertIn("docs/plan/{epic-or-ticket-id}-{slug}.md", self.run_plan)
        self.assertNotIn("tasks/plan.md", self.run_plan)

    def test_terminal_authority_is_bounded_to_ticket_execution(self) -> None:
        self.assertIn("may create the configured parent Epic when it is missing", self.guard)

    def test_missing_parent_epic_is_created_once_and_read_back(self) -> None:
        for required in (
            "If no matching Epic exists, create exactly one parent Epic",
            "read it back, and verify its key, project, summary, and status",
            "When the parent Epic was missing, create it exactly once before creating children",
        ):
            with self.subTest(required=required):
                self.assertIn(required, self.guard)

    def test_complete_duplicate_preflight_precedes_every_jira_write(self) -> None:
        preflight = "Complete the entire read-only preflight before the first Jira write"
        creation = "create exactly one child under the verified parent"
        self.assertIn(preflight, self.guard)
        self.assertIn("project-wide stable-ID searches", self.guard)
        self.assertIn("parent-wide child-ID", self.guard)
        self.assertIn("stable local ID is the primary identity", self.guard)
        self.assertIn("If candidates disagree, multiply, or have the wrong", self.guard)
        self.assertLess(self.guard.index(preflight), self.guard.index(creation))

    def test_verified_jira_key_is_the_first_lookup_on_rerun(self) -> None:
        self.assertIn(
            "Look up each non-placeholder Jira Key already stored in the inventory first",
            self.guard,
        )
        self.assertIn("If it conflicts with the local ID or verified parent", self.guard)

    def test_create_map_transition_and_inventory_updates_are_read_back(self) -> None:
        for required in (
            "Map one unambiguous existing child instead of creating a duplicate",
            "read back and verify key, parent, issue type, summary, and status",
            "persist the verified key, status, and mapping evidence",
            "Use only live-available transitions",
            "read it back before implementation",
        ):
            with self.subTest(required=required):
                self.assertIn(required, self.guard)

    def test_parent_epic_tracks_execution_and_completion(self) -> None:
        self.assertIn("verify or transition the parent to `In Progress`", self.guard)
        self.assertIn(
            "Do not mark the parent `Done` until every child",
            self.guard,
        )

    def test_release_metadata_never_creates_a_fake_jira_version(self) -> None:
        self.assertIn("never invent a version, key,", self.guard)
        self.assertIn(
            "If an explicitly required fixVersion is absent, stop before",
            self.guard,
        )

    def test_late_reconciliation_preserves_truthful_transition_history(self) -> None:
        self.assertIn("If work began before synchronization", self.guard)
        self.assertIn("Never backdate, fabricate, or move an issue backward", self.guard)

    def test_partial_failure_and_local_divergence_fail_closed(self) -> None:
        for required in (
            "Verify every local row has a unique stable Ticket ID and that the inventory is writable",
            "stop before further mutation",
            "Report every local ID as mapped or created",
            "A partial batch is never synchronized or complete",
        ):
            with self.subTest(required=required):
                self.assertIn(required, self.guard)

    def test_done_requires_remote_merge_and_deployment_evidence_when_applicable(self) -> None:
        self.assertIn("pull request is merged through the protected path", self.guard)
        self.assertIn("exact deployed-revision", self.guard)
        self.assertIn("live read-back evidence", self.guard)


if __name__ == "__main__":
    unittest.main()
