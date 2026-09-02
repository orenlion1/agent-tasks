#!/usr/bin/env python3
"""Contract checks for Jira-backed Ticket Inventory workflows."""

from pathlib import Path
import re
import subprocess
import unittest


ROOT = Path(__file__).resolve().parents[1]


def normalized(path: str) -> str:
    return re.sub(r"\s+", " ", (ROOT / path).read_text(encoding="utf-8")).strip()


class JiraSynchronizationContractTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.guard = normalized("PLAN-WORKFLOW.md")
        cls.build_all_workflow = normalized("BUILD-ALL-WORKFLOW.md")
        cls.planning = normalized("TICKET-WORKFLOW.md")
        cls.task_workflow = normalized("TASK-WORKFLOW.md")
        cls.task_flow = normalized("docs/diagrams/TASK-FLOW-DIAGRAM.md")
        cls.pr_flow = normalized("docs/diagrams/pull-request-flow-diagram.md")
        cls.init_flow = normalized("INIT-WORKFLOW.md")
        cls.spec_workflow = normalized("SPEC-WORKFLOW.md")
        cls.task_template = normalized("TASK.md")
        cls.raw_task_template = (ROOT / "TASK.md").read_text(encoding="utf-8")
        cls.raw_example = (ROOT / "example.md").read_text(encoding="utf-8")
        cls.raw_scheduled_task = (
            ROOT / "docs/tasks/TASK-scheduled-maintenance.md"
        ).read_text(encoding="utf-8")
        cls.ticket_table = normalized("TICKET-WORKFLOW.md")
        cls.run_plan = normalized("PLAN-WORKFLOW.md")

    def test_planning_and_execution_entry_points_load_the_guard(self) -> None:
        for name, document in {
            "TASK-WORKFLOW.md": self.task_workflow,
            "TICKET-WORKFLOW.md": self.ticket_table,
            "PLAN-WORKFLOW.md": self.run_plan,
        }.items():
            with self.subTest(document=name):
                self.assertNotIn("ACTION_ITEMS-jira.md", document)
        self.assertIn("Jira ticket creation and synchronization rules", self.task_workflow)
        self.assertIn("Jira ticket creation and synchronization rules", self.ticket_table)
        self.assertIn("execution/synchronization contract", self.run_plan)
        self.assertIn("batch-wide duplicate", self.run_plan)

    def test_workflow_contract_files_use_canonical_names(self) -> None:
        for current in ("TICKET-WORKFLOW.md", "PLAN-WORKFLOW.md"):
            with self.subTest(current=current):
                self.assertTrue((ROOT / current).is_file())
        for legacy in ("TICKET-TABLE.md", "RUN-PLAN.md"):
            with self.subTest(legacy=legacy):
                self.assertFalse((ROOT / legacy).exists())
        for active in (
            "TASK-WORKFLOW.md",
            "TASK.md",
            "TICKET-WORKFLOW.md",
            "PLAN-WORKFLOW.md",
        ):
            text = (ROOT / active).read_text(encoding="utf-8")
            with self.subTest(active=active):
                self.assertNotIn("TICKET-TABLE.md", text)
                self.assertNotIn("RUN-PLAN.md", text)

    def test_task_and_workflow_diagrams_route_ticket_planning_directly(self) -> None:
        for required in (
            "[Initialize defect/enhancement task]",
            "[Create specification]",
            "[Create plan and tickets]",
            "[Implement plan]",
            "[Verify deployment]",
        ):
            with self.subTest(required=required):
                self.assertIn(required, self.task_template)
        self.assertIn("Team activities", self.task_workflow)
        self.assertIn("Create plan/tickets", self.task_workflow)
        self.assertIn("Implement Plan", self.task_workflow)
        self.assertIn("Fully deployed", self.task_workflow)
        self.assertIn("spec-driven-development", self.task_workflow)
        self.assertIn("documentation-and-adrs", self.task_workflow)
        self.assertNotIn("ACTION_ITEMS-jira.md<br/>", self.task_workflow)
        self.assertIn("Team activities", self.task_flow)
        self.assertIn("Initialize Task - Defect/Enhancement", self.task_flow)
        self.assertIn("Create spec", self.task_flow)
        self.assertIn("Create plan/tickets", self.task_flow)
        self.assertIn("Implement Plan", self.task_flow)
        self.assertIn("Fully deployed", self.task_flow)
        self.assertIn("docs/specs/SPEC-{slug}.md", self.task_flow)
        self.assertIn("docs/plans/PLAN-{slug}.md", self.task_flow)
        self.assertIn('create_spec -->|"invokes"| using_skills', self.task_flow)
        self.assertIn('using_skills -->|"routes"| spec_driven', self.task_flow)
        self.assertIn('using_skills -->|"routes"| docs_adrs', self.task_flow)
        self.assertIn('using_skills -->|"routes"| browser_testing', self.task_flow)
        self.assertIn('using_skills -->|"routes"| api_design', self.task_flow)
        self.assertIn('spec_driven -->|"creates"| spec', self.task_flow)
        self.assertNotIn("ACTION_ITEMS-jira.md", self.task_flow)

    def test_task_template_is_standalone_and_retired_sources_are_absent(self) -> None:
        for retired in (
            "AGENT-WORKFLOW.md",
            "task-base.md",
            "task-spec-appender.md",
            "task-workflow-steps.md",
            "todo-jira.txt",
            "todo-plan.txt",
            "TURN-AUDIT-001.md",
            "TURN-AUDIT-002.md",
        ):
            with self.subTest(retired=retired):
                self.assertFalse((ROOT / retired).exists())
        self.assertIn("## Ticketing", self.raw_task_template)
        self.assertIn("## Workflow Steps", self.raw_task_template)

    def test_turn_auditing_workflows_are_archived(self) -> None:
        for filename in ("TURN-AUDITING.md", "TURN-WATCHER.md"):
            with self.subTest(filename=filename):
                self.assertFalse((ROOT / filename).exists())
                self.assertTrue((ROOT / "docs/archive" / filename).is_file())
        archived = ROOT / "docs/archive/TURN-AUDITING.md"
        self.assertNotIn("AGENT-WORKFLOW.md", archived.read_text(encoding="utf-8"))
        watcher = (ROOT / "docs/archive/TURN-WATCHER.md").read_text(encoding="utf-8")
        self.assertNotIn("sh TURN-WATCHER.md", watcher)
        self.assertIn("sh docs/archive/TURN-WATCHER.md", watcher)

    def test_diagram_artifacts_are_stored_under_docs(self) -> None:
        for filename in (
            "PUSH-AND-MERGE-DIAGRAM-dark.png",
            "PUSH-AND-MERGE-DIAGRAM-dark.svg",
            "PUSH-AND-MERGE-DIAGRAM-light.png",
            "PUSH-AND-MERGE-DIAGRAM-light.svg",
            "TASK-FLOW-DIAGRAM-dark.png",
            "TASK-FLOW-DIAGRAM-dark.svg",
            "TASK-FLOW-DIAGRAM-light.png",
            "TASK-FLOW-DIAGRAM-light.svg",
            "TASK-FLOW-DIAGRAM.md",
            "pull-request-flow-diagram.md",
        ):
            with self.subTest(filename=filename):
                self.assertFalse((ROOT / filename).exists())
                self.assertTrue((ROOT / "docs/diagrams" / filename).is_file())

    def test_epic_prompt_explains_incremental_ticket_grouping(self) -> None:
        guidance = (
            "Enter a unique Epic name or an existing Epic ticket ID. This workflow breaks the "
            "task into incremental tickets; a unique Epic name makes the tickets related to this "
            "task easier to identify."
        )
        self.assertIn(guidance, self.task_template)

    def test_target_quarter_prompt_follows_initiative_and_precedes_release(self) -> None:
        target_quarter = "### Target Quarter (Optional)"
        guidance = "Enter Target Quarter only when known; otherwise leave it unset."
        for name, document in {"TASK.md": self.task_template}.items():
            with self.subTest(document=name):
                self.assertIn(target_quarter, document)
                self.assertIn(guidance, document)
                self.assertLess(document.index("Initiative for Epic"), document.index(target_quarter))
                self.assertLess(document.index(target_quarter), document.index("Release (Optional)"))

    def test_optional_ticketing_fields_do_not_block_or_prompt(self) -> None:
        guidance = (
            "Optional Ticketing fields do not block execution. Do not prompt for missing optional "
            "values. Apply only stated defaults; otherwise leave them unset. Do not infer values."
        )
        for name, document in {"TASK.md": self.task_template}.items():
            with self.subTest(document=name):
                self.assertIn(guidance, document)
                self.assertLess(document.index(guidance), document.index("Jira Project (Mandatory)"))

    def test_task_is_staged_then_hydrated_and_renamed_before_commit(self) -> None:
        copy = "1.1. Copy `~/dev/adlc/TASK.md` to `docs/tasks/TASK.md`."
        hydrate = (
            "1.3. Prompt: Read and execute "
            "[INIT-WORKFLOW.md](~/dev/adlc/INIT-WORKFLOW.md) to create the task checkout "
            "and normalize `docs/tasks/TASK.md`."
        )
        hydration_contract = (
            "## Resolve Names",
            "Branch: `feature/{epic-or-ticket-id}`",
            "Sibling worktree: `../<repository>-{epic-or-ticket-id}`",
            "Task file: `docs/tasks/TASK-{slug}.md`",
            "create it from current `origin/main`",
            "Carry over only `docs/tasks/TASK.md`; leave the starting checkout untouched",
            "replace every `{epic-or-ticket-id}` and `{slug}` placeholder",
            "Do not inspect application code or invoke the production-code lifecycle",
            "commit, push, merge, reset, overwrite, or modify unrelated files",
            "Confirm neither placeholder remains in the task-file path or contents",
        )
        commit = (
            "1.4. Prompt: `commit and push` every file created or updated for this task so far, "
            "including its artifacts under `docs/tasks/`, `docs/specs/`, and `docs/plans/`."
        )
        self.assertIn(copy, self.task_template)
        self.assertIn(hydrate, self.task_template)
        self.assertIn(commit, self.task_template)
        self.assertLess(self.task_template.index(copy), self.task_template.index(hydrate))
        self.assertLess(self.task_template.index(hydrate), self.task_template.index(commit))
        for requirement in hydration_contract:
            with self.subTest(requirement=requirement):
                self.assertIn(requirement, self.init_flow)
        self.assertIn("Use the task's `# Task Title` as `{slug}`.", self.ticket_table)

    def test_step_1_3_delegates_to_the_shared_initialization_workflow(self) -> None:
        init_flow_path = ROOT / "INIT-WORKFLOW.md"
        self.assertTrue(init_flow_path.is_file())
        call = (
            "1.3. Prompt: Read and execute "
            "[INIT-WORKFLOW.md](~/dev/adlc/INIT-WORKFLOW.md) to create the task checkout "
            "and normalize `docs/tasks/TASK.md`."
        )
        self.assertIn(call, self.task_template)
        self.assertNotIn("**Resolve names**", self.task_template)

    def test_all_artifact_filenames_use_only_the_normalized_task_slug(self) -> None:
        resolved = self.raw_example.replace(
            "{epic-or-ticket-id}", "maintenance-window"
        ).replace("{slug}", "scheduled-maintenance")

        self.assertEqual(self.raw_scheduled_task, resolved)
        for expected in (
            "docs/tasks/TASK-scheduled-maintenance.md",
            "docs/specs/SPEC-scheduled-maintenance.md",
            "docs/plans/PLAN-scheduled-maintenance.md",
        ):
            self.assertIn(expected, resolved)
        for defective in (
            "TASK-maintenance-window-scheduled-maintenance.md",
            "SPEC-maintenance-window-scheduled-maintenance.md",
            "PLAN-maintenance-window-scheduled-maintenance.md",
        ):
            self.assertNotIn(defective, resolved)

    def test_step_1_3_resolves_names_without_cross_document_inference(self) -> None:
        naming_contract = (
            "Define `normalize(value)` by lowercasing the value, replacing each run of "
            "characters outside `a-z` and `0-9` with one hyphen, and trimming leading and "
            "trailing hyphens.",
            "`<repository>`: basename of the verified repository root.",
            "`{slug}`: `normalize(# Task Title)`.",
            "`{epic-or-ticket-id}`: `normalize(Ticketing.Epic)`.",
            "Stop if either normalized metadata value is empty.",
            "Identical `{slug}` and `{epic-or-ticket-id}` values are valid",
            "`Load--Search / Recommendations` becomes `load-search-recommendations`",
            "`SAMPLE-0623` becomes `adlc-123`",
            "`!!!` is invalid because it normalizes to an empty value",
        )
        for requirement in naming_contract:
            with self.subTest(requirement=requirement):
                self.assertIn(requirement, self.init_flow)
        self.assertNotIn(
            "Normalize `{slug}` and `{epic-or-ticket-id}` per",
            self.init_flow,
        )

    def test_step_1_3_uses_a_fixed_success_report(self) -> None:
        success = (
            "`Resolved: branch=<branch>; worktree=<path>; task=<path>; "
            "verification=passed`"
        )
        self.assertIn(success, self.init_flow)
        self.assertIn(
            "Provide additional explanation only when a stop condition occurs.",
            self.init_flow,
        )

    def test_clear_prompts_are_optional(self) -> None:
        optional_clear_prompts = (
            "2.1. Prompt (optional): `/clear`",
            "3.1. Prompt (optional): `/clear`",
            "4.1. Prompt (optional): `/clear`",
        )
        for name, document in {
            "TASK.md": self.task_template,
        }.items():
            with self.subTest(document=name):
                for prompt in optional_clear_prompts:
                    self.assertIn(prompt, document)
                self.assertNotIn("Prompt: `/clear`", document)
        self.assertEqual(2, self.task_workflow.count("Optionally run `/clear`, then prompt"))
        self.assertNotIn("After `/clear`", self.task_workflow)

    def test_build_all_text_cue_runs_required_steps_two_through_five(self) -> None:
        call = (
            "Cue: `build_all` Prompt: Read and execute "
            "[BUILD-ALL-WORKFLOW.md](~/dev/adlc/BUILD-ALL-WORKFLOW.md), using this "
            "hydrated task file as its input."
        )
        self.assertIn(call, self.task_template)
        self.assertLess(
            self.task_template.index("1.4. Prompt: `commit and push` every file"),
            self.task_template.index(call),
        )
        self.assertLess(
            self.task_template.index(call),
            self.task_template.index("2. `[Create specification]`"),
        )
        self.assertNotIn("1.5.", self.task_template)
        separate_lines = (
            "Cue: `build_all`\n\n"
            "Prompt: Read and execute "
            "[BUILD-ALL-WORKFLOW.md](~/dev/adlc/BUILD-ALL-WORKFLOW.md)"
        )
        self.assertIn(separate_lines, self.raw_task_template)

        workflow_contract = (
            "Execute Steps 2 through 5 in order.",
            "Execute each required substep exactly once.",
            "Skip only substeps explicitly marked optional.",
            "Treat the invoking task file as the sole definition of Steps 2 through 5.",
            "Resume from the first incomplete substep.",
            "does not broaden product scope or independently grant authority",
            "Preserve unrelated work.",
        )
        for requirement in workflow_contract:
            with self.subTest(requirement=requirement):
                self.assertIn(requirement, self.build_all_workflow)
        for duplicated_step in (
            "2. `[Create specification]`",
            "3. `[Create plan and tickets]`",
            "4. `[Implement plan]`",
            "5. `[Verify deployment]`",
        ):
            with self.subTest(duplicated_step=duplicated_step):
                self.assertNotIn(duplicated_step, self.build_all_workflow)

    def test_build_all_delegates_to_a_single_source_orchestration_workflow(self) -> None:
        workflow_path = ROOT / "BUILD-ALL-WORKFLOW.md"
        self.assertTrue(workflow_path.is_file())
        call = (
            "Prompt: Read and execute "
            "[BUILD-ALL-WORKFLOW.md](~/dev/adlc/BUILD-ALL-WORKFLOW.md), using this "
            "hydrated task file as its input."
        )
        self.assertIn(call, self.task_template)

    def test_spec_workflow_prepends_output_and_preserves_requirements(self) -> None:
        call = (
            "2.2. Prompt: Read and execute "
            "[SPEC-WORKFLOW.md](~/dev/adlc/SPEC-WORKFLOW.md), using "
            "`docs/tasks/TASK-{slug}.md` as its invoking hydrated task file."
        )
        commit = (
            "2.3. Prompt: `commit and push` every file created or updated for this task so far, "
            "including its artifacts under `docs/tasks/`, `docs/specs/`, and `docs/plans/`."
        )
        self.assertIn(call, self.task_template)
        self.assertIn(commit, self.task_template)
        self.assertLess(self.task_template.index("2.1. Prompt (optional): `/clear`"), self.task_template.index(call))
        self.assertLess(self.task_template.index(call), self.task_template.index(commit))
        for requirement in (
            "Resolve the output as `docs/specs/SPEC-{slug}.md`.",
            "Copy the exact, unchanged block from `## Problem` through `### Release (Optional)`",
            "Invoke `$agent-skills:using-agent-skills` to route specification creation",
            "Prepend the generated specification to the output file.",
            "Preserve the copied requirements unchanged at the end for reference.",
            "Do not duplicate the requirements block or generated specification.",
            "Do not commit, push, merge, or deploy",
        ):
            with self.subTest(requirement=requirement):
                self.assertIn(requirement, self.spec_workflow)
        self.assertNotIn("Create `docs/specs/SPEC-{slug}.md` as a requirements seed", self.task_template)
        self.assertIn("[SPEC-WORKFLOW.md](~/dev/adlc/SPEC-WORKFLOW.md)", self.task_workflow)

    def test_step_two_delegates_specification_creation_to_shared_workflow(self) -> None:
        workflow_path = ROOT / "SPEC-WORKFLOW.md"
        self.assertTrue(workflow_path.is_file())
        call = (
            "2.2. Prompt: Read and execute "
            "[SPEC-WORKFLOW.md](~/dev/adlc/SPEC-WORKFLOW.md), using "
            "`docs/tasks/TASK-{slug}.md` as its invoking hydrated task file."
        )
        self.assertIn(call, self.task_template)

    def test_commit_prompts_include_all_task_artifact_directories(self) -> None:
        scope = (
            "Prompt: `commit and push` every file created or updated for this task so far, "
            "including its artifacts under `docs/tasks/`, `docs/specs/`, and `docs/plans/`."
        )
        for name, document in {
            "TASK.md": self.task_template,
        }.items():
            with self.subTest(document=name):
                self.assertEqual(3, document.count(scope))

    def test_plan_creation_reads_step_two_spec_after_clear(self) -> None:
        clear = "3.1. Prompt (optional): `/clear`"
        step = (
            "3.2. Prompt: Invoke `$agent-skills:using-agent-skills` to route implementation "
            "planning. Read the Step 2 specification at "
            "`docs/specs/SPEC-{slug}.md` and create `docs/plans/PLAN-{slug}.md` from it. "
            "Create or update Jira Epics and tickets per "
            "[TICKET-WORKFLOW.md](~/dev/adlc/TICKET-WORKFLOW.md)."
        )
        for name, document in {
            "TASK.md": self.task_template,
        }.items():
            with self.subTest(document=name):
                self.assertIn(clear, document)
                self.assertIn(step, document)
                self.assertLess(document.index(clear), document.index(step))

    def test_plan_implementation_reads_step_three_plan_after_clear(self) -> None:
        clear = "4.1. Prompt (optional): `/clear`"
        step = (
            "4.2. Prompt: Invoke `$agent-skills:using-agent-skills` to route implementation of "
            "the Step 3 plan. Read and implement "
            "`docs/plans/PLAN-{slug}.md`; follow "
            "[PLAN-WORKFLOW.md](~/dev/adlc/PLAN-WORKFLOW.md) for its task-matched Ticket Inventory."
        )
        for name, document in {
            "TASK.md": self.task_template,
        }.items():
            with self.subTest(document=name):
                self.assertIn(clear, document)
                self.assertIn(step, document)
                self.assertLess(document.index(clear), document.index(step))

    def test_workflow_major_steps_are_leftmost_and_substeps_are_indented(self) -> None:
        major_steps = (
            "1. `[Initialize defect/enhancement task]`",
            "2. `[Create specification]`",
            "3. `[Create plan and tickets]`",
            "4. `[Implement plan]`",
            "5. `[Verify deployment]`",
        )
        substeps = (
            "1.1.", "1.2.", "1.3.", "1.4.",
            "2.1.", "2.2.", "2.3.",
            "3.1.", "3.2.", "3.3.",
            "4.1.", "4.2.", "4.3.",
        )
        for name, document in {
            "TASK.md": self.raw_task_template,
        }.items():
            with self.subTest(document=name):
                for step in major_steps:
                    self.assertRegex(document, rf"(?m)^{re.escape(step)}")
                for step in substeps:
                    self.assertRegex(document, rf"(?m)^    {re.escape(step)}")

    def test_push_and_merge_routes_review_before_git_workflow(self) -> None:
        self.assertIn('push_merge -->|"invokes"| using_skills', self.pr_flow)
        self.assertIn('using_skills -->|"routes"| code_review', self.pr_flow)
        self.assertIn('code_review -->|"invokes"| correctness', self.pr_flow)
        self.assertIn('subgraph axis_review["5 Axis code review"] direction LR', self.pr_flow)
        self.assertIn('correctness["correctness"] --> readability["readability"]', self.pr_flow)
        self.assertIn('readability --> architecture["architecture"]', self.pr_flow)
        self.assertIn('architecture --> security["security"]', self.pr_flow)
        self.assertIn('security --> performance["performance"]', self.pr_flow)
        self.assertIn('code_review -->|"routes"| git_workflow', self.pr_flow)

    def test_planning_inventory_is_sync_ready_with_jira_write_authorization(self) -> None:
        self.assertIn("| Jira Key |", self.ticket_table)
        self.assertIn("| Status |", self.ticket_table)
        self.assertIn("Pending Jira sync", self.ticket_table)
        self.assertIn("supports creating and modifying the corresponding Jira tickets", self.ticket_table)
        self.assertIn("Jira ticket creation, modification, parent-Epic creation, and transitions are permitted", self.ticket_table)

    def test_task_workflow_names_spec_and_plan_after_task_slug(self) -> None:
        self.assertIn("docs/specs/SPEC-{slug}.md", self.task_workflow)
        self.assertIn("docs/plans/PLAN-{slug}.md", self.task_workflow)
        self.assertIn("do not include it in artifact filenames", self.task_workflow)
        self.assertIn("append or update the `## Ticket Inventory` section", self.task_workflow)
        self.assertIn("live read-back Jira IDs and statuses", self.task_workflow)
        self.assertIn("docs/plans/PLAN-{slug}.md", self.planning)

    def test_task_md_routes_planning_and_implementation_from_canonical_targets(self) -> None:
        for required in (
            "docs/tasks/TASK-{slug}.md",
            "docs/specs/SPEC-{slug}.md",
            "docs/plans/PLAN-{slug}.md",
            "[TICKET-WORKFLOW.md](~/dev/adlc/TICKET-WORKFLOW.md)",
            "[PLAN-WORKFLOW.md](~/dev/adlc/PLAN-WORKFLOW.md)",
        ):
            with self.subTest(required=required):
                self.assertIn(required, self.task_template)
        self.assertIn("docs/tasks/TASK-{slug}.md: create plan from SPEC.md", self.task_workflow)
        self.assertIn(
            "docs/tasks/TASK-{slug}.md: implement plan from docs/plans/PLAN-{slug}.md",
            self.task_workflow,
        )
        self.assertIn("read `docs/tasks/TASK-{slug}.md` first", self.task_workflow)
        self.assertNotIn("docs/tasks/{epic-or-ticket-id}-{slug}.md", self.task_workflow)
        self.assertIn("Do not search for or create `tasks/plan.md` or", self.task_workflow)
        self.assertIn("Do not substitute generic `tasks/plan.md` or", self.task_workflow)

    def test_tracked_text_uses_plural_task_directory(self) -> None:
        legacy_directory = "docs/" + "task"
        result = subprocess.run(
            ["git", "grep", "-n", "-I", "-E", rf"{legacy_directory}([^s]|$)"],
            cwd=ROOT,
            check=False,
            capture_output=True,
            text=True,
        )
        self.assertEqual(1, result.returncode, result.stdout or result.stderr)

    def test_run_plan_reads_and_writes_the_task_slug_plan(self) -> None:
        self.assertIn("docs/plans/PLAN-{slug}.md", self.run_plan)
        self.assertNotIn("tasks/plan.md", self.run_plan)

    def test_active_contract_uses_the_canonical_plan_path(self) -> None:
        canonical = "docs/plans/PLAN-{slug}.md"
        legacy = "docs/plan/{epic-or-ticket-id}-{slug}.md"
        for name, document in {
            "TASK.md": self.task_template,
            "TASK-WORKFLOW.md": self.task_workflow,
            "docs/diagrams/TASK-FLOW-DIAGRAM.md": self.task_flow,
            "TICKET-WORKFLOW.md": self.ticket_table,
            "PLAN-WORKFLOW.md": self.run_plan,
        }.items():
            with self.subTest(document=name):
                self.assertIn(canonical, document)
                self.assertNotIn(legacy, document)

    def test_active_contract_uses_the_canonical_spec_path(self) -> None:
        canonical = "docs/specs/SPEC-{slug}.md"
        legacy = "docs/specs/{epic-or-ticket-id}-{slug}.md"
        for name, document in {
            "TASK.md": self.task_template,
            "TASK-WORKFLOW.md": self.task_workflow,
            "docs/diagrams/TASK-FLOW-DIAGRAM.md": self.task_flow,
            "TICKET-WORKFLOW.md": self.ticket_table,
        }.items():
            with self.subTest(document=name):
                self.assertIn(canonical, document)
                self.assertNotIn(legacy, document)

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
