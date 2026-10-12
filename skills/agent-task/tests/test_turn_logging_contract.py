#!/usr/bin/env python3
"""Contracts for task-addressable turn logs and their scoped Jira projections."""

from pathlib import Path
import re
import unittest


ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "SKILL.md"
LOGGING = ROOT / "references" / "turn-logging.md"
PROCESSING = ROOT / "references" / "analysis-processing.md"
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

    def processing_contract(self) -> str:
        return normalized(PROCESSING)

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
            "`Model`",
            "`Reasoning Effort`",
            "`Started`",
            "`Last activity`",
            "`Turn status`",
            "`Ticket scope`",
        ):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, contract)
        self.assertIn("create the `logs/` directory", contract.lower())

    def test_headless_child_mode_uses_only_the_per_ticket_schema(self) -> None:
        contract = self.logging_contract()
        for phrase in (
            "Child logging: per-ticket",
            "logs/LOG-{slug}-{ticket}.md",
            "# Agent Task Child Turn Log: {slug}: {ticket}",
            "Schema: agent-task-child-turn-log/v1",
            "Outcome",
            "kept separate from the constrained `Turn status`",
            "use `unavailable` when a child or parent invocation did not start",
            "never initializes, reads for mutation, or appends the parent",
            "does not create a task-wide Timing Analysis",
            "A missing, conflicting, or schema-mismatched child log is a blocker",
        ):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, contract)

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

    def test_turn_entry_schema_sits_under_its_own_heading(self) -> None:
        text = LOGGING.read_text(encoding="utf-8")

        entry = text.index("\n## Turn Entry\n")
        schema = text.index("\n### Turn Entry Schema\n")
        self.assertLess(entry, schema)
        self.assertNotIn("\n## ", text[entry + 1:schema], "schema must nest under `## Turn Entry`")
        section = text[schema + 1:].split("\n### ", 1)[0]
        self.assertIn("`## Turn: {turn-id}`", section)
        fields = re.findall(r"^- `([^`]+)`:", section, re.MULTILINE)
        self.assertEqual(
            [
                "Mode", "Coding agent", "Model", "Reasoning Effort", "Effort",
                "budget_tokens", "Started", "Last activity", "Turn status", "Ticket scope",
                "Code repository", "Code repository link", "Branch", "Worktree",
            ],
            fields,
        )

    def test_turn_entry_schema_records_agent_and_repository_context(self) -> None:
        contract = self.logging_contract()

        for phrase in (
            "Claude Code Adaptive",
            "Claude Code Manual / Token Budget",
            "Fable 5.1",
            "Code repository link",
            "working branch",
            "local worktree path",
            "redacted/opaque",
            "Codex records its active model and reasoning effort",
            "schema examples",
            "live LOG replaces them with observed values",
            "unavailable",
            "~1024 - 2048",
            "~4096 - 8192",
            "~16000+",
        ):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, contract)

    def test_turn_entry_schema_records_exact_control_mappings(self) -> None:
        contract = self.logging_contract()

        for mapping in (
            '`reasoning_effort: "low"`, `effort: "low"`, `budget_tokens: ~1024 - 2048`',
            '`reasoning_effort: "medium"`, `effort: "medium"`, `budget_tokens: ~4096 - 8192`',
            '`reasoning_effort: "high"`, `effort: "high"` or `"max"`, `budget_tokens: ~16000+`',
        ):
            with self.subTest(mapping=mapping):
                self.assertIn(mapping, contract)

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

        self.assertIn("one new comment for each eligible feedback event", tickets)
        self.assertIn("create one comment per event with the two-line schema", tickets)
        self.assertIn("picked up or its status or evidence is changed", tickets)
        self.assertIn("Do not fan one turn out to unrelated inventory rows", tickets)
        self.assertIn("`ship` and `build-all`", tickets)

    def test_jira_projection_keeps_repeated_metadata_in_the_local_record(self) -> None:
        tickets = normalized(TICKETS)

        for phrase in (
            "in the local turn record",
            "`Started`",
            "`Last activity`",
            "exact resume invocation",
            "`Completed`, `Blocked`, or `Degraded`",
            "never prepend them to a comment",
            "existing `Runtime Metadata` block",
            "never proof of failure",
        ):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, tickets)
        self.assertIn("distinct from the Jira issue's workflow `Status`", tickets)

    def test_jira_projection_is_idempotent_complete_and_read_back(self) -> None:
        tickets = normalized(TICKETS)

        self.assertIn("agent-task-feedback:{slug}:{turn-id}:{jira-key}:{event-sequence}", tickets)
        self.assertIn("every event is append-only", tickets)
        self.assertIn("agent-task-feedback:{slug}:{turn-id}:{jira-key}:{event-sequence}", tickets)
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

    def test_timing_analysis_is_task_wide_and_distinct_from_the_analytics_prelude(self) -> None:
        contract = self.processing_contract()

        self.assertIn("## Timing Analysis", contract)
        self.assertIn("task-wide", contract)
        self.assertIn("With the validated setting enabled", contract)
        self.assertIn("every planned ticket", contract)
        self.assertIn("verified completion evidence", contract)
        self.assertIn(
            "distinct from the per-turn `## Analytics Prelude`",
            contract,
        )

    def test_timing_analysis_freezes_a_cutoff_and_never_recurses(self) -> None:
        contract = self.processing_contract()

        self.assertIn("Freeze the newest pre-bake event", contract)
        self.assertIn("Render the complete candidate outside the log", contract)
        self.assertIn("insert it once above the raw turns", contract)
        self.assertNotIn("append it once at current EOF", contract)
        self.assertIn("Later parent-closure and delivery events", contract)
        self.assertIn("never move the cutoff", contract)
        self.assertIn("never trigger a recursive bake", contract)

    def test_timing_analysis_enablement_is_fail_closed(self) -> None:
        contract = self.processing_contract()

        self.assertIn("disabled bake produces no Timing Analysis mutation", contract)
        self.assertIn("an enabled but unavailable log fails closed", contract)
        self.assertIn("exactly one task-wide `## Timing Analysis`", contract)
        self.assertIn("idempotent", contract)

    def test_timing_analysis_precedes_raw_turns_without_separating_their_preludes(self) -> None:
        contract = self.processing_contract()

        for phrase in (
            "after the log title and schema",
            "before the first raw `## Turn:`",
            "before the first turn's `## Analytics Prelude`",
            "any turn ID",
            "Later raw events still append at EOF",
        ):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, contract)

    def test_existing_timing_analysis_relocates_intact_without_rebaking(self) -> None:
        contract = self.processing_contract()

        for phrase in (
            "relocate the complete existing report byte-for-byte",
            "never recalculate it or change its frozen cutoff",
            "already in the required position is a no-op",
            "explicit presentation request may relocate an existing report",
            "even for a completed task or a disabled bake",
        ):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, contract)

    def test_timing_analysis_boundaries_exclude_fences_and_trailing_raw_events(self) -> None:
        contract = self.processing_contract()

        for phrase in (
            "outside fenced code blocks",
            "nested report headings belong to the report",
            "trailing raw feedback, skill events, and closure records do not",
            "Never use the next level-two heading or EOF alone",
            "multiple task-wide reports or ambiguous boundaries",
            "stop without mutation",
        ):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, contract)

    def test_timing_analysis_save_verifies_raw_bytes_and_concurrent_changes(self) -> None:
        contract = self.processing_contract()

        for phrase in (
            "Read the target as bytes",
            "stage the candidate outside the log",
            "raw bytes and their order are identical",
            "existing report bytes are identical",
            "re-read the target and compare it with the original snapshot",
            "concurrent changes abort the write",
            "Read the saved file back",
            "report the updated file path",
        ):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, contract)

    def test_missing_timing_analysis_requires_eligible_generation_and_missing_data_labels(self) -> None:
        contract = self.processing_contract()

        self.assertIn("If no report exists and the enabled bake is eligible", contract)
        self.assertIn("Clearly identify unavailable data in each affected view", contract)

    def test_timing_analysis_requires_only_effective_selected_views(self) -> None:
        contract = self.processing_contract()
        for phrase in (
            "effective_views",
            "Stock selects `End-to-end Gantt timeline` and `Evidence-driven sequence`",
            "disabled views generate no charts",
            "not a fixed six-view requirement",
        ):
            with self.subTest(phrase=phrase):
                self.assertTrue(phrase in contract, f"missing selection contract: {phrase}")
        source = PROCESSING.read_text(encoding="utf-8")
        for view in ("End-to-end Gantt timeline", "Evidence-driven sequence"):
            with self.subTest(view=view):
                self.assertRegex(source, rf"--view\s+['\"]{re.escape(view)}['\"]")

    def test_local_preparation_keeps_invocation_charts_optional_and_indexes_verified_assets(self) -> None:
        contract = self.processing_contract()
        for phrase in (
            "prepare_local_timing_analysis.py",
            "collect_local_usage.py",
            "Skill invocation charts are disabled by default",
            "only when explicitly effective",
            "Index only successfully written/read-back assets",
            "Supporting Artifacts",
            "Never invent a task or change delivery state",
            "Never prorate tokens across an arrow",
        ):
            with self.subTest(phrase=phrase):
                self.assertTrue(phrase in contract, f"missing local preparation contract: {phrase}")
        self.assertFalse("one mode chart and one skill chart pair for the log" in contract)

    def test_diagrams_name_evidence_and_preserve_temporal_boundaries(self) -> None:
        contract = self.logging_contract() + " " + self.processing_contract()

        for phrase in (
            "descriptive lifecycle and ticket-delivery labels",
            "exact timestamp sources and endpoints for each lane",
            "operating system's configured local timezone",
            "overlapping parent and child modes",
            "participant count follows the observed record",
            "action timestamps from later read-backs",
            "REST `201` proves request acceptance only",
            "from the first recorded mode start through the cutoff",
            "exclude events after the frozen cutoff",
        ):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, contract)
        self.assertNotIn("`Phase 1` through `Phase N`", contract)
        self.assertNotIn("five-entity sequence diagram", contract)

    def test_chart_clock_times_use_the_os_timezone_without_changing_evidence(self) -> None:
        processing = self.processing_contract()
        for phrase in (
            "operating system's configured local timezone",
            "axes, milestones, endpoints, cutoff annotations, and tooltips",
            "date-specific offsets",
            "original source timestamps",
            "instant-based elapsed arithmetic",
            "Duration-only charts and sequence intervals remain timezone-neutral",
            "`resolve_os_timezone()`",
            "`local_timestamp()`",
            "`timestamps`",
            "pin render workers to the resolved OS timezone",
            "epoch-based instants",
            "fail closed rather than substitute UTC",
        ):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, processing)
        self.assertNotIn("timezone (UTC in the chart)", self.logging_contract())

    def test_requested_rehydration_repairs_only_selected_derived_regions(self) -> None:
        processing = self.processing_contract()
        for phrase in (
            "explicit user request to rehydrate",
            "selected completed-turn `## Analytics Prelude` regions",
            "original prelude completion endpoint",
            "only explicitly selected derived regions",
            "unselected preludes",
        ):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, processing)
        self.assertIn("requested presentation repair", self.logging_contract())

    def test_chart_theme_fidelity_is_verified_separately_from_contrast(self) -> None:
        processing = self.processing_contract()
        for phrase in (
            "Theme fidelity and text contrast are separate acceptance criteria",
            "host's configured Mermaid theme",
            "not the operating system's color preference",
            "native large surfaces and unboxed colors",
            "targeted outside-label correction",
            "small paired boxes",
            "matching explicit canvas background",
            "same inherited source under light and dark host configurations",
            "opposite browser color preference",
            "mixed diagram order",
            "composited section bands",
        ):
            with self.subTest(phrase=phrase):
                self.assertTrue(phrase in processing, f"Missing shared theme rule: {phrase}")
        self.assertFalse("Gantt section bands use explicit neutral fills" in processing,
                         "The shared policy must not require fixed light section bands")
        logging = self.logging_contract()
        for phrase in (
            "theme fidelity separately from contrast",
            "inherited host theme",
            "matching export backgrounds",
            "small paired boxes",
        ):
            with self.subTest(phrase=phrase):
                self.assertTrue(phrase in logging, f"Missing prelude theme rule: {phrase}")

    def test_timing_analysis_calculation_rules_are_explicit(self) -> None:
        contract = self.processing_contract()

        for phrase in (
            "only explicit timestamps",
            "elapsed wall-clock time",
            "tool runtime",
            "label",
            "unobserved gap",
            "Omit an incomplete timing pair",
            "incomplete",
            "Never invent attribution",
        ):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, contract)

    def test_timing_analysis_render_tests_before_insertion_allows_log_rewrite_and_relocation(self) -> None:
        contract = self.processing_contract()

        self.assertIn("Render-test every required Mermaid block", contract)
        self.assertIn("before insertion", contract)
        self.assertIn("A render failure blocks the bake", contract)
        self.assertIn("mutates nothing", contract)
        self.assertIn("A successful bake may rewrite or relocate the selected task log itself", contract)
        self.assertIn("only the selected log and its task-stem chart assets", contract)
        self.assertNotIn("Mutate only the target log file", contract)

    def test_batch_closure_gates_the_parent_transition_on_the_task_wide_bake(self) -> None:
        tickets = normalized(TICKETS)

        self.assertIn("Evaluate task-wide `## Timing Analysis` bake eligibility", tickets)
        self.assertIn("only after every child and every scope-wide gate is verified", tickets)
        self.assertIn("before the parent Epic transition", tickets)
        self.assertIn(
            "A required bake failure leaves the parent open",
            tickets,
        )
        self.assertIn(
            "a successful bake or an explicit disabled skip permits the parent transition",
            tickets,
        )
        self.assertIn("rides the existing closure-evidence change", tickets)
        self.assertIn("never opens a standalone branch, commit, pull request, merge, or status-only carrier", tickets)

    def test_shipping_and_build_all_reach_the_task_wide_bake_exactly_once(self) -> None:
        shipping = normalized(SHIPPING)
        build_all = normalized(BUILD_ALL)

        self.assertIn("reaches the task-wide `## Timing Analysis` bake", shipping)
        self.assertIn("Batch Closure", shipping)
        self.assertIn("after ticket execution and before parent closure", shipping)
        self.assertIn("An enabled bake failure blocks completion", shipping)

        self.assertIn("reuses shipping's task-wide bake", build_all)
        self.assertIn("never runs, duplicates, or backfills an independent timing analysis", build_all)


if __name__ == "__main__":
    unittest.main()
