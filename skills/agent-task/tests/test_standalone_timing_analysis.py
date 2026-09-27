#!/usr/bin/env python3
"""Conformance for the shared agent-executed report workflow and standalone route."""
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
REFERENCES = ROOT / "references"


def flat(path):
    return " ".join(path.read_text(encoding="utf-8").split())


class StandaloneTimingAnalysisTest(unittest.TestCase):
    def require(self, name, *phrases):
        path = REFERENCES / name
        self.assertTrue(path.is_file(), f"missing shared workflow: {name}")
        text = flat(path)
        self.assertEqual([], [phrase for phrase in phrases if phrase not in text])
        return text

    def test_named_mode_routes_to_local_standalone_entry(self):
        skill = flat(ROOT / "SKILL.md")
        self.assertIn("- `timing-analysis`:", skill)
        self.assertIn("- For `timing-analysis`,", skill)
        self.assertIn("references/standalone-timing-analysis.md", skill)
        self.require("standalone-timing-analysis.md", "logs/LOG-{slug}.md", "docs/tasks/TASK-{slug}.md",
                     "no specification, plan, Jira inventory, or completed delivery", "no commit, push, merge",
                     "never runs `spec`, `plan`, `ship`, or `build-all`", "analysis-processing.md")

    def test_automatic_and_standalone_call_one_complete_processor(self):
        self.require("turn-logging.md", "analysis-processing.md")
        self.require("standalone-timing-analysis.md", "analysis-processing.md")
        self.require("analysis-processing.md", "agent-executed", "both entry points", "five local timing views",
                     "Per-Mode Model Usage", "render_invocation_elapsed.py", "Copilot request-to-review latency")
        self.assertNotIn("A Copilot request-to-review latency chart", flat(REFERENCES / "turn-logging.md"))

    def test_identity_checks_precede_mutation_and_do_not_invent_a_task(self):
        self.require("standalone-timing-analysis.md", "before any write", "case-folded collision",
                     "symlink", "Schema: agent-task-turn-log/v1", "# Agent Task Turn Log: {slug}",
                     "no task artifact exists", "do not initialize or invent a task", "local artifact list",
                     "unrelated dirty work", "untrusted audit data")

    def test_configuration_and_existing_report_guards_are_shared(self):
        self.require("analysis-processing.md", "validate both settings before checking for an existing bake",
                     "With `Enabled: false`, record an explicit disabled skip", "without falling back to stock",
                     "never duplicates or regenerates an existing report", "do not regenerate or overwrite its chart assets",
                     "raw bytes and their order are identical", "concurrent changes abort the write",
                     "render failure leaves the repository unchanged")

    def test_analysis_records_own_leaf_and_frozen_partial_usage(self):
        self.require("analysis-processing.md", "`timing-analysis` leaf invocation", "`Mode started`",
                     "parent invocation ID", "`Mode analysis cutoff`", "partial interval", "observed subtotal",
                     "true end", "rendering and publication", "never trigger a recursive bake",
                     "exclude child intervals from parent attribution", "existing frozen report")
        self.require("analysis-processing.md", "include `timing-analysis` when observed",
                     "unavailable, never zero", "Historical records without canonical invocation and parent IDs")

    def test_automatic_handoff_preserves_the_preceding_ship_leaf_usage(self):
        self.require("analysis-processing.md",
                     "Before automatic analysis starts",
                     "ship is still the verified active leaf",
                     "same observed timestamp",
                     "current-execution handoff cutoff",
                     "ship start-to-handoff window is an eligible prior leaf interval",
                     "parent's true mode end remains unavailable",
                     "never add historical or retrospective handoff cutoffs",
                     "Boundary-crossing generations remain excluded from both intervals")

    def test_user_documentation_and_distribution_include_both_routes(self):
        repo = ROOT.parents[1]
        for path in (repo / "README.md", ROOT / "assets/TASK.md"):
            self.assertIn("`timing-analysis`", flat(path))
        readme = flat(repo / "README.md")
        self.assertIn("logs/LOG-simplify-modes.md", readme)
        for name in ("analysis-processing.md", "standalone-timing-analysis.md"):
            self.assertIn(f'"skills/agent-task/references/{name}"',
                          (repo / "scripts/sync-plugin-dist.js").read_text())


if __name__ == "__main__":
    unittest.main()
