#!/usr/bin/env python3
"""Regression contract for AgentO11y readiness and future mode identity."""

from pathlib import Path
from tempfile import TemporaryDirectory
import unittest


ROOT = Path(__file__).resolve().parents[1]
POLICY = ROOT / "references" / "timing-analysis.md"
LOGGING = ROOT / "references" / "turn-logging.md"
PROCESSING = ROOT / "references" / "analysis-processing.md"
STOCK_POLICY = ROOT / "assets" / "timing-analysis.md"


class ResolveAgentO11yReadinessTest(unittest.TestCase):
    def require(self, path: Path, *phrases: str) -> str:
        text = " ".join(path.read_text(encoding="utf-8").split())
        missing = [phrase for phrase in phrases if phrase not in text]
        self.assertFalse(missing, f"{path}: missing required phrases: {missing}")
        return text

    def test_timing_local_sources_require_no_export_setup_or_login(self) -> None:
        self.require(
            POLICY,
            "collect_local_usage.py",
            "does not install telemetry tools, initiate authentication, or change credentials",
            "Never emit prompts, tool arguments, credentials, or private source paths",
        )

    def test_readiness_and_exact_filter_precede_discovery(self) -> None:
        text = self.require(
            LOGGING,
            "active-session hook trust",
            "Verify the supported exact-user server-side query interface before any conversation discovery",
            "no unfiltered conversation discovery",
            "exact `user` tag",
            "configuration or explicitly set `AgentO11y Enabled` to `false`",
            "Bound the filtered search to the turn and its boundary-crossing candidates",
        )
        readiness = text.index("Verify the supported exact-user server-side query interface before any conversation discovery")
        discovery = text.index("Bound the filtered search to the turn and its boundary-crossing candidates")
        self.assertLess(readiness, discovery)

    def test_historical_retrieval_is_independent_of_active_capture_trust(self) -> None:
        policy = self.require(
            POLICY,
            "Local sources are private read-only inputs",
            "exact task, conversation, turn, and parent-child evidence",
            "cwd, branch, timestamps, or injected policy alone cannot admit activity",
        )
        self.assertNotIn("if either is unavailable", policy)
        logging = self.require(
            LOGGING,
            "historical retrieval readiness",
            "Unverified active-session hook trust limits new capture claims, not authorized historical reads",
            "Keep capture readiness, retrieval readiness, and the later conversation match separate",
        )
        self.assertNotIn("Verify active-session hook trust independently", logging)
        self.require(
            PROCESSING,
            "historical retrieval readiness",
            "Unknown active-session hook trust is not a reason to skip an authorized historical refresh",
            "later retrieval does not move the original analysis cutoff",
            "reconcile input, cached input, output, reasoning output, and total tokens exactly",
            "If any field, identity, scope, or equality check fails, do not make response-level mode or sequence claims",
        )

    def test_gcx_custom_span_user_filter_is_checked_with_a_scoped_query(self) -> None:
        text = self.require(
            LOGGING,
            "`span.agento11y.tag.user`",
            '`span.agento11y.tag.user = "<verified-user-tag>"`',
            "never a fixed example value",
            "help's filter-key list is not exhaustive",
            "bounded, read-only scoped query",
            "An empty result does not mean the filter is unsupported",
            "actual rejection of the scoped filter or a returned record outside the verified user scope",
            "never fall back to an unfiltered request",
        )
        self.assertLess(text.index("exact `user` tag"), text.index("`span.agento11y.tag.user`"))
        self.assertNotIn("example-user", text)
        self.require(
            POLICY,
            "Timing analysis performs no AgentO11y discovery, diagnostics, login, or telemetry queries",
        )

    def test_query_context_must_match_export_tenant_without_global_mutation(self) -> None:
        self.require(POLICY, "local usage requires no telemetry tenant, context, or credentials")
        self.require(
            LOGGING,
            "stack ID matches `AGENTO11Y_AUTH_TENANT_ID`",
            "if the active gcx context differs, pass the verified context via `--context`",
            "without changing global configuration",
        )
        self.require(PROCESSING, "verified `--context` (active gcx context by default)")

    def test_disabled_policy_suppresses_diagnostics_but_keeps_local_views(self) -> None:
        self.require(
            POLICY,
            "Either value of the legacy AgentO11y field is inert",
            "Missing local usage does not disable retained local timing views",
            "persistent configuration takes precedence",
        )

    def test_stock_and_persistent_policy_fixtures_document_precedence(self) -> None:
        stock = STOCK_POLICY.read_text(encoding="utf-8")
        self.assertNotIn("AgentO11y Enabled", stock)
        self.assertIn("- **End-to-end Gantt timeline Enabled:** `true`", stock)
        with TemporaryDirectory() as temporary:
            persistent = Path(temporary) / "timing-analysis.md"
            persistent.write_text(
                "# Timing Analysis\n"
                "Schema: `agent-task-timing-analysis/v1`\n"
                "- **Enabled:** `true`\n"
                "- **AgentO11y Enabled:** `false`\n",
                encoding="utf-8",
            )
            persistent_text = persistent.read_text(encoding="utf-8")
            self.assertIn("# Timing Analysis", persistent_text)
            self.assertIn("Schema: `agent-task-timing-analysis/v1`", persistent_text)
            self.assertIn("- **AgentO11y Enabled:** `false`", persistent_text)
            self.assertNotEqual(stock, persistent_text)
            reference = " ".join(POLICY.read_text(encoding="utf-8").split())
            self.assertIn("When no filesystem entry exists at the persistent path, validate and use stock only", reference)
            self.assertIn("When any filesystem entry already exists, read only that persistent configuration", reference)
            self.assertIn("never layer stock defaults over an existing file", reference)
            self.assertIn("persistent configuration takes precedence", reference)
            self.assertIn("Either value of the legacy AgentO11y field is inert", reference)
            self.assertLess(
                reference.index("When no filesystem entry exists at the persistent path"),
                reference.index("When any filesystem entry already exists"),
            )

    def test_future_modes_are_canonical_and_historical_records_stay_unattributed(self) -> None:
        self.require(
            LOGGING,
            "canonical invocation ID",
            "canonical parent invocation ID",
            "Historical records without canonical invocation and parent IDs",
            "remain local timing evidence",
            "Exclude them from per-mode telemetry attribution",
            "Deduplicate by source/context, conversation ID, and generation ID",
            "never invent missing IDs",
        )
        self.require(PROCESSING, "Without tags, require the unique cwd/branch/conversation match")

    def test_recorded_mode_fixture_preserves_canonical_parent_identity(self) -> None:
        log = Path(__file__).parents[3] / "logs" / "LOG-resolve-agento11y-enrichment-readiness-and-mode-attribution.md"
        text = log.read_text(encoding="utf-8")
        outer = "invocation `build-all`; parent `None`; lifecycle mode `build-all`"
        child = "invocation `build-all-spec`; parent `build-all`; lifecycle mode `spec`"
        self.assertIn(outer, text)
        self.assertIn(child, text)
        self.assertLess(text.index(outer), text.index(child))

    def test_untagged_fallback_accepts_unique_and_rejects_ambiguous_matches(self) -> None:
        observed = {"cwd": "/repo", "branch": "feature/task", "conversation": "conv-1"}

        def resolve(candidates):
            matches = [
                candidate
                for candidate in candidates
                if all(candidate.get(key) == value for key, value in observed.items())
            ]
            return matches[0] if len(matches) == 1 else None

        unique = [dict(observed, generation="gen-1")]
        ambiguous = unique + [dict(observed, generation="gen-2")]
        self.assertEqual("gen-1", resolve(unique)["generation"])
        self.assertIsNone(resolve(ambiguous))


if __name__ == "__main__":
    unittest.main()
