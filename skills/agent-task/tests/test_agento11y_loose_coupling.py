#!/usr/bin/env python3
"""AgentO11y enriches timing evidence without gating its local sources."""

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

    def test_stock_defaults_both_independent_booleans_to_true(self) -> None:
        self.assertEqual(
            "# Timing Analysis\n\nSchema: `agent-task-timing-analysis/v1`\n\n"
            "- **Enabled:** `true`\n- **AgentO11y Enabled:** `true`\n",
            STOCK.read_text(encoding="utf-8"),
        )

    def test_legacy_v1_is_valid_without_rewriting_user_configuration(self) -> None:
        self.require(
            POLICY,
            "at most one `- **AgentO11y Enabled:**` field after `Enabled`",
            "A legacy v1 file containing only `Enabled` remains valid",
            "schema-defined default of `true`",
            "never layer stock defaults over an existing file",
            "never overwrite, merge, reset, refresh, or implicitly migrate",
        )

    def test_both_booleans_and_the_whole_document_are_validated(self) -> None:
        self.require(
            POLICY,
            "Validate both booleans independently",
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

    def test_disabled_dependency_does_not_discover_or_query_agento11y(self) -> None:
        self.require(
            POLICY,
            "With `AgentO11y Enabled: false`",
            "no AgentO11y enrichment discovery through `agento11y` or `gcx`",
            "no diagnostics, installation/configuration prompts, or telemetry queries",
            "does not affect unrelated uses of these tools",
        )
        self.require(
            LOGGING,
            "AgentO11y disablement or unavailability never suppresses supported local views",
        )

    def test_init_starts_optional_diagnostics_after_editor_without_loading_logging(self) -> None:
        initialization = self.contract(INITIALIZATION)
        self.assertNotIn("turn-logging.md", initialization)
        self.require(
            INITIALIZATION,
            "After the waiting editor opener starts",
            "[timing-analysis.md](timing-analysis.md)",
            "concurrently with the configured prerequisite preflight",
            "optional AgentO11y diagnostic is exempt from the stop-on-preflight-failure rule",
            "existing persistent prerequisite configurations",
            "does not load or perform turn logging",
        )

    def test_doctor_checks_actual_active_host_and_has_a_bounded_lifetime(self) -> None:
        self.require(
            POLICY,
            "run `agento11y doctor` with a 30-second timeout",
            "active coding host",
            "another host's installation does not satisfy this check",
            "A successful doctor exit alone does not prove the active host is configured",
            "Join or terminate every diagnostic job before init returns",
            "sanitized problems",
            "never reproduce doctor output or configuration verbatim",
        )

    def test_optional_failures_offer_setup_or_disable_without_blocking_local_work(self) -> None:
        self.require(
            POLICY,
            "Offer installation/configuration and explicit dependency disablement",
            "degraded telemetry capability",
            "do not block valid local initialization or timing work",
            "required unrelated prerequisites retain their gates",
        )

    def test_authorized_toggle_is_targeted_and_read_back(self) -> None:
        self.require(
            POLICY,
            "Only an explicit user choice authorizes persisting a dependency toggle",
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
