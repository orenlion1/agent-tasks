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
        self.require(
            LOGGING,
            "AgentO11y disablement or unavailability never suppresses supported local views",
        )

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

    def test_user_filter_uses_active_host_effective_metadata_before_discovery(self) -> None:
        self.require(
            LOGGING,
            "active coding host's effective AgentO11y configuration",
            "environment override precedence",
            "exact `user` tag",
            "server-side filter before any turn/conversation discovery request",
            "Apply the same user scope to every follow-up telemetry request",
            "never guess from OS identity, task examples, or cached values",
            "never fall back to an unfiltered request",
        )

    def test_missing_identity_or_unsupported_filtering_preserves_local_views(self) -> None:
        self.require(
            LOGGING,
            "Missing or ambiguous user identity",
            "unsupported server-side filtering",
            "skip only telemetry enrichment",
            "R1 must render the recorded local phase/interval timeline",
            "R8 must map local phases against actual source coverage",
            "Placeholder-only output is invalid when usable local evidence exists",
        )

    def test_task_wide_bake_is_independent_of_the_dependency_toggle(self) -> None:
        self.require(
            PROCESSING,
            "Neither `AgentO11y Enabled: false` nor unavailable telemetry disables the task-wide bake",
            "explicit timestamps already recorded in the log, GitHub, and Jira",
            "never from telemetry",
            "never move the cutoff",
            "never trigger a recursive bake",
        )


if __name__ == "__main__":
    unittest.main()
