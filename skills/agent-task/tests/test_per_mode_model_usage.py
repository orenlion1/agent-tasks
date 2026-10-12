#!/usr/bin/env python3
"""Consumer contracts for local observed usage and optional per-mode attribution."""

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

    def require_paragraph(self, path: Path, *terms: str) -> None:
        paragraphs = [" ".join(part.split()).lower()
                      for part in path.read_text(encoding="utf-8").split("\n\n")]
        self.assertTrue(any(all(term.lower() in paragraph for term in terms)
                            for paragraph in paragraphs),
                        f"missing related contract terms in {path.name}: {terms}")

    def test_master_and_effective_views_gate_local_enrichment_including_the_prelude(self) -> None:
        policy = self.require(
            POLICY,
            "`Enabled` is the master gate",
            "`effective_views` is false for every view when it is false",
            "no usage collection when every effective view is false",
            "disabled views trigger no chart, token, or telemetry processing",
            "`## Analytics Prelude`",
            "records do not enable disabled graphs or enrichment",
        )
        self.assertNotIn("enrichment independently, including when", policy)
        logging = self.require(LOGGING, "effective_views", "## Analytics Prelude")
        self.assertNotRegex(LOGGING.read_text(encoding="utf-8"),
                            r"python3\s+[^\n]*retrieve_agento11y_usage\.py")
        self.require_paragraph(LOGGING, "disabled", "usage", "view")

    def test_local_sources_do_not_require_telemetry_readiness(self) -> None:
        self.require(
            POLICY,
            "collect_local_usage.py",
            "local usage requires no telemetry tenant, context, or credentials",
            "does not install telemetry tools, initiate authentication, or change credentials",
            "Missing local usage does not disable retained local timing views",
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

    def test_task_admission_requires_exact_native_identity_and_cutoff(self) -> None:
        self.require(PROCESSING, "collect_local_usage.py", "--manifest")
        self.require_paragraph(PROCESSING, "task", "native", "ids", "cutoff")
        self.require_paragraph(PROCESSING, "unrelated", "excluded")

    def test_usage_is_available_without_unsupported_mode_and_step_joins(self) -> None:
        self.require_paragraph(PROCESSING, "usage", "cutoff", "response start")
        self.require_paragraph(PROCESSING, "mode", "phase", "unavailable")
        self.require_paragraph(PROCESSING, "never prorate", "arrow")
        self.require_paragraph(PROCESSING, "boundary-crossing", "excluded", "interval")

    def test_active_ship_uses_an_observed_cutoff_without_claiming_mode_completion(self) -> None:
        self.require(
            LOGGING,
            "append a `Mode analysis cutoff` event for the currently active leaf invocation",
            "reuse its task, turn, invocation, and parent IDs",
            "freeze that observed timestamp as the report cutoff",
            "This checkpoint is not a `Mode ended` event",
            "true mode end remains unavailable",
            "Never infer a cutoff or add one retrospectively to an interrupted historical invocation",
            "later real `Mode ended` event does not rebake the frozen report",
        )
        self.require_paragraph(LOGGING, "partial interval", "observed subtotal")
        self.require_paragraph(LOGGING, "usage", "cutoff", "response start")

    def test_duplicate_and_parent_records_cannot_inflate_usage(self) -> None:
        self.require_paragraph(PROCESSING, "deduplicate", "response", "id")
        self.require_paragraph(PROCESSING, "cumulative", "sum")
        self.require_paragraph(PROCESSING, "parent", "non-additive")
        self.require_paragraph(PROCESSING, "child", "ancestry", "inherited")
        self.require_paragraph(PROCESSING, "reused", "child", "turn")

    def test_response_usage_and_context_snapshots_are_separate_populations(self) -> None:
        self.require_paragraph(PROCESSING, "root", "child", "context", "separate")
        self.require_paragraph(PROCESSING, "context", "observation", "sum")
        self.require_paragraph(PROCESSING, "compaction", "context")

    def test_duration_and_cost_require_explicit_source_semantics(self) -> None:
        self.require(
            PROCESSING,
            "model execution duration only from an explicit source field",
            "known unit and measurement semantics",
            "source-reported cost with its currency",
            "Never estimate cost from tokens or pricing",
            "Do not sum different currencies or incompatible metric semantics",
        )
        self.require_paragraph(PROCESSING, "execution", "unavailable")

    def test_partial_coverage_is_not_a_complete_total_or_zero(self) -> None:
        self.require(PROCESSING, "unavailable, never zero", "observed subtotals")
        self.require_paragraph(PROCESSING, "coverage", "denominator")
        self.require_paragraph(PROCESSING, "missing", "no activity")
        self.require_paragraph(PROCESSING, "missing", "timing", "completes")

    def test_optional_views_do_not_become_default_processing_dependencies(self) -> None:
        self.require_paragraph(PROCESSING, "per-mode", "disabled", "default")
        self.require_paragraph(PROCESSING, "skill invocation", "disabled", "default")
        self.require_paragraph(PROCESSING, "host", "model", "observed")
        processing = " ".join(PROCESSING.read_text(encoding="utf-8").split())
        for obsolete_requirement in ("both observed-elapsed views remain mandatory",
                                     "five local timing views", "five local views"):
            with self.subTest(obsolete_requirement=obsolete_requirement):
                self.assertFalse(obsolete_requirement in processing,
                                 f"obsolete default requirement: {obsolete_requirement}")

    def test_each_mode_has_a_measured_suggestion_or_a_specific_evidence_gap(self) -> None:
        self.require_paragraph(PROCESSING, "suggestion", "metric", "coverage", "limitation")
        self.require_paragraph(PROCESSING, "insufficient", "measurement")
        self.require_paragraph(PROCESSING, "quality", "productivity", "savings", "causal")

    def test_enrichment_preserves_local_views_frozen_cutoff_and_raw_bytes(self) -> None:
        self.require(PROCESSING, "raw bytes and their order are identical",
                     "Render-test every required Mermaid block")
        self.require_paragraph(PROCESSING, "timing", "explicit", "timestamps")
        self.require_paragraph(PROCESSING, "cutoff", "excluded")
        self.require_paragraph(PROCESSING, "frozen", "report", "reuse")


if __name__ == "__main__":
    unittest.main()
