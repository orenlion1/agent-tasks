#!/usr/bin/env python3
"""Conformance tests for the agent-executed per-mode usage contract, not a runtime engine."""

from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[1]
POLICY = ROOT / "references" / "timing-analysis.md"
LOGGING = ROOT / "references" / "turn-logging.md"
PROCESSING = ROOT / "references" / "analysis-processing.md"
BUILD_ALL = ROOT / "references" / "build-all.md"


class PerModeModelUsageTest(unittest.TestCase):
    def require(self, path: Path, *phrases: str) -> str:
        text = " ".join(path.read_text(encoding="utf-8").split())
        self.assertEqual([], [phrase for phrase in phrases if phrase not in text])
        return text

    def test_both_toggles_gate_enrichment_including_the_prelude(self) -> None:
        policy = self.require(
            POLICY,
            "| `false` | Either | No enrichment queries, enriched graphs, or enrichment-based suggestions |",
            "| `true` | `false` | Local timing only; record AgentO11y disabled |",
            "| `true` | `true` | Enrich only after the readiness checks below |",
            "including per-turn prelude enrichment",
            "Init diagnostics remain independent of `Enabled`",
        )
        self.assertNotIn("enrichment independently, including when", policy)
        self.require(
            LOGGING,
            "Apply its two-toggle enrichment gate before any telemetry discovery or query",
            "the per-turn prelude still renders supported local views",
        )

    def test_missing_or_wrong_host_readiness_skips_only_enrichment(self) -> None:
        self.require(
            POLICY,
            "both `agento11y` and `gcx` must be installed",
            "configured for the active coding host",
            "Missing tools, wrong-host configuration, unavailable context, or retrieval failure",
            "do not install tools, initiate authentication, or change configuration to render a report",
            "leave enabled local timing analysis available",
        )

    def test_mode_boundaries_are_observed_append_only_events(self) -> None:
        self.require(
            LOGGING,
            "Append a `Mode started` event before each executed lifecycle phase",
            "`Mode ended` event only when that phase actually ends",
            "task slug, turn ID, invocation ID, parent invocation ID",
            "ISO 8601 timestamp with an explicit offset",
            "Preserve the outer turn's `Mode: build-all`",
            "Never infer missing boundaries from feedback wording or skill order",
            "reused phase outcomes are not newly executed intervals",
        )
        self.require(BUILD_ALL, "[mode-boundary events](turn-logging.md#mode-boundaries)")

    def test_attribution_requires_identity_and_one_explicit_leaf_analysis_interval(self) -> None:
        self.require(
            PROCESSING,
            "Require a verified task/conversation match before mode attribution",
            "direct task/turn/mode tags must agree with the recorded boundaries",
            "generation start must be at or after the mode start and before the analysis interval end",
            "generation completion must be at or before that same analysis interval end",
            "Conflicting tags, overlapping sibling intervals, missing endpoints",
            "boundary-crossing, outside, and ambiguous records",
            "exclude them from attributed per-mode totals",
            "Never prorate generation-level tokens, calls, or spans",
        )

    def test_active_ship_uses_an_observed_cutoff_without_claiming_mode_completion(self) -> None:
        self.require(
            LOGGING,
            "append a `Mode analysis cutoff` event for the currently active leaf invocation",
            "reuse its task, turn, invocation, and parent IDs",
            "freeze that observed timestamp as the report cutoff",
            "This checkpoint is not a `Mode ended` event",
            "true mode end remains unavailable",
            "Only whole completed generations within that observed start-to-cutoff interval",
            "label their attribution `partial interval` and their usage an observed subtotal",
            "Never infer a cutoff or add one retrospectively to an interrupted historical invocation",
            "later real `Mode ended` event does not rebake the frozen report",
        )

    def test_duplicate_and_parent_records_cannot_inflate_usage(self) -> None:
        self.require(
            PROCESSING,
            "Deduplicate by source/context, conversation ID, and generation ID",
            "conflicting duplicates or missing stable IDs are excluded",
            "Assign each generation once to one leaf mode",
            "`build-all` rollups are non-additive",
            "parent-only records remain unassigned",
            "never sum cumulative metadata again",
        )

    def test_discovery_and_usage_observation_do_not_relax_runtime_attribution(self) -> None:
        self.require(
            PROCESSING,
            "Discovery may extend to the verified containing host-turn completion",
            "without moving the frozen cutoff",
            "usage-recorded timestamps may support sequence observation windows",
            "not mode-attributed execution totals",
            "missing response start/completion pairs",
            "same identity, deduplication, compaction, and exact-field reconciliation",
        )

    def test_duration_and_cost_require_explicit_source_semantics(self) -> None:
        self.require(
            PROCESSING,
            "model execution duration only from an explicit source field",
            "known unit and measurement semantics",
            "source-reported cost with its currency",
            "Never estimate cost from tokens or pricing",
            "Do not sum different currencies or incompatible metric semantics",
            "generation spans remain end-to-end agent spans",
        )

    def test_partial_coverage_is_not_a_complete_total_or_zero(self) -> None:
        self.require(
            PROCESSING,
            "Missing values are unavailable, never zero; preserve explicit observed zero",
            "available/eligible generation counts for each metric",
            "Label partial aggregates as observed subtotals",
            "Incomplete pages, query failures, or missing fields",
            "never imply no activity",
            "local timing analysis still completes",
        )

    def test_report_groups_graphs_and_metrics_by_observed_mode_host_and_model(self) -> None:
        self.require(
            PROCESSING,
            "`### Per-Mode Model Usage` inside the task-wide Timing Analysis",
            "Group by observed lifecycle mode, coding host, provider, and model",
            "include `spec`, `plan`, and `ship` when observed",
            "generation-count and token-composition graphs",
            "adjacent exact-value and coverage table",
            "input, output, cached input, and reasoning usage",
            "source/context, query timestamp, analysis range, and frozen cutoff",
            "Never infer coding host from the model name",
        )

    def test_each_mode_has_a_measured_suggestion_or_a_specific_evidence_gap(self) -> None:
        self.require(
            PROCESSING,
            "For each observed mode, state an actionable suggestion",
            "name the supporting metric, value, coverage, and limitation",
            "When evidence is insufficient, say so and propose a specific next measurement",
            "do not claim model quality, productivity, savings, or causal improvements",
        )

    def test_enrichment_preserves_local_views_frozen_cutoff_and_raw_bytes(self) -> None:
        self.require(
            PROCESSING,
            "The five local timing views remain sourced only from explicit timestamps",
            "never from telemetry",
            "exclude generations completing after the frozen cutoff",
            "never backfill an existing report for newly available telemetry",
            "raw bytes and their order are identical",
            "Render-test every required Mermaid block",
        )


if __name__ == "__main__":
    unittest.main()
