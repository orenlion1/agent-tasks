#!/usr/bin/env python3
"""Timing selection uses local sources; legacy telemetry settings are inert."""

from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[1]
POLICY = ROOT / "references" / "timing-analysis.md"
LOGGING = ROOT / "references" / "turn-logging.md"
PROCESSING = ROOT / "references" / "analysis-processing.md"
INITIALIZATION = ROOT / "references" / "initialization.md"
STOCK = ROOT / "assets" / "timing-analysis.md"


class AgentO11yLooseCouplingTest(unittest.TestCase):
    def contract(self, path: Path) -> str:
        self.assertTrue(path.is_file(), f"missing contract: {path.name}")
        return " ".join(path.read_text(encoding="utf-8").split())

    def require(self, path: Path, *phrases: str) -> None:
        text = self.contract(path)
        self.assertEqual([], [phrase for phrase in phrases if phrase not in text])

    def require_paragraph(self, path: Path, *terms: str) -> None:
        paragraphs = [" ".join(part.split()).lower()
                      for part in path.read_text(encoding="utf-8").split("\n\n")]
        self.assertTrue(any(all(term.lower() in paragraph for term in terms)
                            for paragraph in paragraphs),
                        f"missing related contract terms in {path.name}: {terms}")

    def test_stock_selects_local_retained_views_without_a_telemetry_dependency(self) -> None:
        text = STOCK.read_text(encoding="utf-8")
        for field in ("Enabled", "End-to-end Gantt timeline Enabled", "Evidence-driven sequence Enabled"):
            self.assertIn(f"- **{field}:** `true`", text)
        self.assertNotIn("AgentO11y Enabled", text)

    def test_legacy_v1_is_valid_without_rewriting_user_configuration(self) -> None:
        self.require(
            POLICY,
            "at most one `- **AgentO11y Enabled:**` field after `Enabled`",
            "A legacy v1 file containing only `Enabled` remains valid",
            "absent legacy field resolves to null",
            "never layer stock defaults over an existing file",
            "never overwrite, merge, reset, refresh, or implicitly migrate",
        )

    def test_both_booleans_and_the_whole_document_are_validated(self) -> None:
        self.require(
            POLICY,
            "Validate every present boolean independently",
            "lowercase `true` or `false`",
            "unknown or duplicate fields",
            "hidden fields",
            "blocks init before identity resolution and blocks analytics/closure",
            "raw logging continues",
            "must not be treated as disabled",
        )

    def test_init_and_analytics_read_policy_without_creating_it(self) -> None:
        self.require(
            POLICY,
            "For init and per-turn analytics, resolve the configuration read-only",
            "validate and use stock only for that read",
            "Do not create the persistent file during these reads",
            "At the `ship`/`build-all` Batch Closure boundary",
            "exclusive no-clobber create",
            "read the newly created persistent file back",
        )

    def test_timing_never_discovers_or_queries_agento11y_for_either_legacy_value(self) -> None:
        self.require(
            POLICY,
            "Either value of the legacy AgentO11y field is inert",
            "Timing analysis performs no AgentO11y discovery, diagnostics, login, or telemetry queries",
            "does not affect unrelated uses of these tools",
        )
        self.require_paragraph(LOGGING, "missing local usage", "timing views", "field gaps")
        self.require_paragraph(LOGGING, "no mandatory agento11y", "credential diagnostics")

    def test_init_validates_configuration_after_editor_without_loading_logging_or_telemetry(self) -> None:
        initialization = self.contract(INITIALIZATION)
        self.assertNotIn("turn-logging.md", initialization)
        self.require(
            INITIALIZATION,
            "After the waiting editor opener starts",
            "[timing-analysis.md](timing-analysis.md)",
            "concurrently with the configured prerequisite preflight",
            "init runs no timing telemetry diagnostics",
            "existing persistent prerequisite configurations",
            "does not load or perform turn logging",
        )

    def test_local_discovery_is_bounded_and_metadata_only(self) -> None:
        self.require(
            POLICY,
            "10,000 candidate files",
            "64 MiB per selected source",
            "2 MiB per usage/identity line",
            "50,000 output records",
            "metadata-only",
            "Never emit prompts, tool arguments, credentials, or private source paths",
        )

    def test_usage_gaps_preserve_timing_and_required_prerequisite_gates(self) -> None:
        self.require(
            POLICY,
            "Missing local usage does not disable retained local timing views",
            "unavailable rather than zero or an estimate",
            "required unrelated prerequisites retain their gates",
        )

    def test_authorized_toggle_is_targeted_and_read_back(self) -> None:
        self.require(
            POLICY,
            "Only an explicit user choice authorizes persisting settings changes",
            "preserve `Enabled` and every unrelated byte",
            "read back and validate the complete file",
            "never silently repair an invalid configuration",
        )

    def test_effective_views_gate_local_preparation_before_private_sources(self) -> None:
        self.require(LOGGING, "effective_views", "prepare_local_timing_analysis.py",
                     "collect_local_usage.py")
        self.require_paragraph(LOGGING, "effective_views", "before any source", "disabled views")
        self.require_paragraph(PROCESSING, "effective_views", "before opening", "private", "source")
        self.require_paragraph(PROCESSING, "collect_local_usage.py", "task bindings")

    def test_missing_fields_preserve_supported_timing_without_default_optional_views(self) -> None:
        self.require_paragraph(LOGGING, "missing local usage", "supported local timing", "field gaps")
        self.require_paragraph(LOGGING, "never generate default r1", "invocation charts")
        self.require_paragraph(LOGGING, "each optional view", "disabled", "effective flag")
        self.require_paragraph(PROCESSING, "absent fields", "unavailable", "explicit zero")

    def test_task_wide_bake_preserves_timestamps_and_frozen_versioned_boundaries(self) -> None:
        self.require(PROCESSING, "never move the cutoff", "never trigger a recursive bake")
        self.require_paragraph(PROCESSING, "timing", "explicit timestamps", "read-back")
        self.require_paragraph(PROCESSING, "historical", "separate versioned report", "assets",
                               "original", "cutoff", "byte-for-byte", "link", "receipt")
        self.require_paragraph(PROCESSING, "legacy agento11y", "inert", "no telemetry setup")


if __name__ == "__main__":
    unittest.main()
