#!/usr/bin/env python3
"""Contract for the user-owned task-wide Timing Analysis toggle."""

from pathlib import Path
import re
import unittest


ROOT = Path(__file__).resolve().parents[1]
REPO = ROOT.parents[1]
STOCK = ROOT / "assets" / "timing-analysis.md"
CONTRACT = ROOT / "references" / "turn-logging.md"
PROCESSING = ROOT / "references" / "analysis-processing.md"
POLICY = ROOT / "references" / "timing-analysis.md"


def normalized(path: Path) -> str:
    return " ".join(path.read_text(encoding="utf-8").split())


class TimingAnalysisConfigurationTest(unittest.TestCase):
    def require_phrases(self, path: Path, *phrases: str) -> None:
        text = normalized(path)
        missing = [phrase for phrase in phrases if phrase not in text]
        self.assertEqual([], missing, f"missing contract in {path.relative_to(REPO)}")

    def test_stock_configuration_explicitly_selects_two_views_without_telemetry(self) -> None:
        self.assertTrue(STOCK.is_file(), "missing packaged Timing Analysis configuration")
        text = STOCK.read_text(encoding="utf-8")
        self.assertTrue(text.startswith("# Timing Analysis\n\nSchema: `agent-task-timing-analysis/v1`\n"))
        fields = re.findall(r"^- \*\*([^*]+):\*\* `(true|false)`$", text, re.M)
        expected = {"Enabled": "true", "End-to-end Gantt timeline Enabled": "true",
                    "Evidence-driven sequence Enabled": "true"}
        for title in ("Copilot Request-to-Review Latency", "Review Feedback Loop", "Timing Totals",
                      "Per-Mode Model Usage", "Skill Invocation Charts", *["R" + str(n) for n in range(1, 11)]):
            expected[title + " Enabled"] = "false"
        self.assertEqual(len(expected), len(fields))
        self.assertEqual(expected, dict(fields))
        self.assertNotIn("AgentO11y Enabled", text)

    def test_shared_resolver_gates_views_and_local_usage_before_discovery(self) -> None:
        self.require_phrases(POLICY, "resolve_timing_analysis_config.py", "effective_views",
                             "collect_local_usage.py", "Both retained views default enabled",
                             "Every other graph/analytic defaults disabled", "telemetry_required: false",
                             "no usage collection when every effective view is false")

    def test_seeding_is_no_clobber_and_preserves_user_configuration(self) -> None:
        self.require_phrases(
            POLICY,
            "`~/.config/agent-task/timing-analysis.md`",
            "[../assets/timing-analysis.md](../assets/timing-analysis.md)",
            "exclusive no-clobber create",
            "copy the stock file byte-for-byte",
            "read the newly created persistent file back",
            "any filesystem entry already exists",
            "never overwrite, merge, reset, refresh, or implicitly migrate",
            "Installation, update, and reinstall",
            "read only the persistent configuration",
        )

    def test_invalid_configuration_blocks_the_bake_and_parent_closure(self) -> None:
        self.require_phrases(
            POLICY,
            "exactly one `# Timing Analysis` title",
            "`agent-task-timing-analysis/v1`",
            "exactly one `- **Enabled:**` field",
            "lowercase `true` or `false`",
            "unknown or duplicate fields",
            "malformed boolean",
            "hidden fields",
            "untrusted data",
            "blocks init before identity resolution and blocks analytics/closure",
            "must not be treated as disabled",
            "without falling back to stock",
        )
        self.require_phrases(PROCESSING, "blocks the bake and parent closure")

    def test_configuration_is_resolved_at_the_shared_closure_boundary(self) -> None:
        self.require_phrases(
            CONTRACT,
            "At the `ship`/`build-all` Batch Closure boundary",
        )
        self.require_phrases(
            PROCESSING,
            "Do not materialize this configuration during `init`, `spec`, or `plan`",
            "before checking for an existing bake",
        )
        for reference in ("shipping.md", "tickets.md", "build-all.md"):
            self.require_phrases(
                ROOT / "references" / reference,
                "timing-analysis-configuration",
            )

    def test_enabled_requires_the_bake_and_false_records_an_explicit_skip(self) -> None:
        self.require_phrases(
            PROCESSING,
            "Timing Analysis is enabled by default",
            "With `Enabled: true`, require the task-wide bake",
            "With `Enabled: false`, record an explicit disabled skip",
            "an enabled but unavailable log fails closed",
            "cannot waive any other completion gate",
        )

    def test_opt_out_preserves_raw_logging_and_the_per_turn_prelude(self) -> None:
        self.require_phrases(
            CONTRACT,
            "Raw turn logging remains required for `spec`, `plan`, `ship`, and `build-all`",
            "does not disable raw turn logging or the per-turn `## Analytics Prelude`",
        )
        timing = PROCESSING.read_text(encoding="utf-8").split("## Timing Analysis\n", 1)[1]
        self.assertNotIn("Only when turn logging is enabled", timing)
        self.assertNotIn("A disabled current-turn log", timing)

    def test_setting_changes_never_rewrite_or_duplicate_an_existing_bake(self) -> None:
        self.require_phrases(
            PROCESSING,
            "Changing the setting never removes or rewrites a prior bake",
            "Re-enabling does not duplicate or retroactively backfill it",
            "never move the cutoff",
            "never trigger a recursive bake",
        )

    def test_public_guides_document_the_default_path_and_exact_toggle_syntax(self) -> None:
        for guide in (REPO / "README.md", ROOT.parent / "README.md"):
            self.require_phrases(
                guide,
                "enabled by default",
                "`~/.config/agent-task/timing-analysis.md`",
                "- **Enabled:** `false`",
                "- **Enabled:** `true`",
                "per-turn `## Analytics Prelude`",
                "never overwritten",
            )
        self.assertNotIn("planned default is ticket-only", normalized(REPO / "README.md"))

    def test_the_stock_configuration_is_in_the_native_distribution(self) -> None:
        relative = "skills/agent-task/assets/timing-analysis.md"
        self.assertIn(f'"{relative}"', (REPO / "scripts" / "sync-plugin-dist.js").read_text())
        mirror = REPO / "plugin" / relative
        self.assertTrue(mirror.is_file(), "native plugin is missing Timing Analysis stock")
        self.assertEqual(STOCK.read_bytes(), mirror.read_bytes())


if __name__ == "__main__":
    unittest.main()
