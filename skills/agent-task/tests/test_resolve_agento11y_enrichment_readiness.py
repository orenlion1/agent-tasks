#!/usr/bin/env python3
"""Local timing admission contracts and preserved historical telemetry regressions."""

from pathlib import Path
from tempfile import TemporaryDirectory
import sys
import unittest


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT.parents[1] / "tests"))
from historical_logs import historical_file
sys.path.pop(0)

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

    def require_paragraph(self, path: Path, *terms: str) -> None:
        paragraphs = [" ".join(part.split()).lower()
                      for part in path.read_text(encoding="utf-8").split("\n\n")]
        self.assertTrue(any(all(term.lower() in paragraph for term in terms)
                            for paragraph in paragraphs),
                        f"missing related contract terms in {path.name}: {terms}")

    def test_timing_local_sources_require_no_export_setup_or_login(self) -> None:
        self.require(
            POLICY,
            "collect_local_usage.py",
            "does not install telemetry tools, initiate authentication, or change credentials",
            "Never emit prompts, tool arguments, credentials, or private source paths",
        )

    def test_effective_view_resolution_precedes_private_source_discovery(self) -> None:
        text = self.require(PROCESSING, "prepare_local_timing_analysis.py",
                            "resolve_timing_analysis_config.py", "effective_views",
                            "before opening the manifest or any private source")
        self.assertLess(text.index("Resolve `effective_views` before opening"),
                        text.index("Set `AGENT_TASK_SKILL_ROOT`"))
        self.require_paragraph(LOGGING, "effective_views", "before any source", "usage collection")

    def test_historical_local_validation_preserves_original_evidence_and_cutoff(self) -> None:
        policy = self.require(
            POLICY,
            "Local sources are private read-only inputs",
            "exact task, conversation, turn, and parent-child evidence",
            "cwd, branch, timestamps, or injected policy alone cannot admit activity",
        )
        self.assertNotIn("if either is unavailable", policy)
        self.require_paragraph(PROCESSING, "historical", "separate versioned report", "assets",
                               "original report", "raw records", "cutoff", "byte-for-byte")
        self.require_paragraph(PROCESSING, "--raw-log", "original", "validation timestamp",
                               "append only a link", "receipt")
        self.require_paragraph(PROCESSING, "historical", "canonical ids", "task response totals")
        self.require_paragraph(PROCESSING, "identity/cutoff mismatch", "fail comparison")

    def test_exact_native_task_binding_and_ancestry_replace_timing_telemetry_queries(self) -> None:
        self.require_paragraph(PROCESSING, "private manifest", "task/native ids", "cutoff proof",
                               "exact host", "conversation", "turn", "ancestry")
        self.require_paragraph(PROCESSING, "child", "parent/root ancestry", "contributing root turn",
                               "inherited", "reused", "another turn")
        self.require_paragraph(PROCESSING, "unrelated turns", "excluded", "metadata only",
                               "never prompts", "secrets")
        self.require(
            POLICY,
            "Timing analysis performs no AgentO11y discovery, diagnostics, login, or telemetry queries",
        )

    def test_local_metadata_privacy_does_not_relax_unrelated_telemetry_security(self) -> None:
        self.require(POLICY, "local usage requires no telemetry tenant, context, or credentials")
        self.require(
            POLICY,
            "metadata-only",
            "Never emit prompts, tool arguments, credentials, or private source paths",
            "does not affect unrelated uses of these tools or their standalone utilities' security requirements",
            "required unrelated prerequisites retain their gates",
        )
        self.require_paragraph(PROCESSING, "private sources", "read-only", "metadata only",
                               "tool payloads", "source-store paths", "secrets")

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
            "never invent missing IDs",
        )
        self.require_paragraph(PROCESSING, "deduplicate", "codex response id/thread/turn",
                               "token_usage_record", "legacy counters")
        self.require_paragraph(PROCESSING, "per-mode/phase", "complete source response start/end",
                               "canonical", "insufficient", "unavailable")
        self.require_paragraph(PROCESSING, "cwd", "branch", "timestamps", "alone cannot bind")

    def test_recorded_mode_fixture_preserves_canonical_parent_identity(self) -> None:
        log = historical_file("logs/LOG-resolve-agento11y-enrichment-readiness-and-mode-attribution.md")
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
