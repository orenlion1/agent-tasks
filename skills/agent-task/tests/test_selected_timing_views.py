#!/usr/bin/env python3
"""Selected reports retain structural and raw-evidence guards without disabled views."""

from datetime import datetime
import importlib.util
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


SCRIPT = Path(__file__).resolve().parents[1] / "scripts/validate_timing_analysis.py"
SELECTED = ("End-to-end Gantt timeline", "Evidence-driven sequence")
START = "<!-- agent-task-timing-analysis:start -->"
END = "<!-- agent-task-timing-analysis:end -->"
PAIR = "**Key takeaway:** Exact observations remain bounded.\n\n**Key suggestion:** Record missing endpoints."


def module():
    spec = importlib.util.spec_from_file_location("selected_validator", SCRIPT)
    result = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(result)
    return result


def report():
    evidence = "| Mode | Start | End |\n| --- | --- | --- |\n| ship | observed | observed |\n\n"
    return (START + "\n## Timing Analysis\n\n"
            + "\n\n".join(f"### {name}\n\n{evidence if index == 0 else ''}{PAIR}"
                            for index, name in enumerate(SELECTED)) + "\n\n" + END + "\n")


def raw(body, heading="Skill invocation 1"):
    return ("# Agent Task Turn Log: sample\n\nSchema: agent-task-turn-log/v1\n\n"
            "## Turn: original\n\nCoding agent: codex\n\n"
            f"### {heading}: 2026-10-12T10:00:00Z\n\n{body}\n")


class SelectedViewsTest(unittest.TestCase):
    def setUp(self):
        self.validator = module()

    def test_two_selected_views_accept_local_mode_evidence_without_recommendations(self):
        self.assertEqual({"ship"}, self.validator.validate_report(report(), selected_views=SELECTED))

    def test_legacy_default_still_requires_the_full_historical_contract(self):
        with self.assertRaises(ValueError):
            self.validator.validate_report(report())

    def test_selection_rejects_empty_duplicate_unknown_and_invalid_values(self):
        for selected in ((), (SELECTED[0], SELECTED[0]), ("unknown",), "sequence", (None,)):
            with self.subTest(selection=selected), self.assertRaises(ValueError):
                self.validator.validate_report(report(), selected_views=selected)

    def test_disabled_known_view_is_rejected_at_any_heading_level(self):
        for level in ("###", "####"):
            source = report().replace(END, f"{level} Timing Totals\n\nDisabled graph\n\n{END}")
            with self.subTest(level=level), self.assertRaises(ValueError):
                self.validator.validate_report(source, selected_views=SELECTED)

    def test_selected_pairs_keep_nonempty_adjacent_and_direct_scope_rules(self):
        for source in (report().replace("Exact observations remain bounded.", "", 1),
                       report().replace("\n\n**Key suggestion:", "\n\nExtra paragraph.\n\n**Key suggestion:", 1),
                       report().replace("**Key takeaway:", "#### Nested\n\n**Key takeaway:", 1)):
            with self.subTest(source=source[:100]), self.assertRaises(ValueError):
                self.validator.validate_report(source, selected_views=SELECTED)

    def test_recommendation_processing_is_disabled_with_its_view(self):
        table = "| Mode | Metric | Value | Coverage | Limitation | Action |\n| --- | --- | --- | --- | --- | --- |\n| ship | tokens | 1 | direct | gap | measure |\n\n"
        with self.assertRaises(ValueError):
            self.validator.validate_report(report().replace(PAIR, table + PAIR, 1), selected_views=SELECTED)

    def test_sequence_coverage_cannot_be_requested_for_an_unselected_sequence(self):
        source = report().split("### Evidence-driven sequence", 1)[0] + END
        with self.assertRaises(ValueError):
            self.validator.validate_report(source, selected_views=(SELECTED[0],), sequence_coverage=True)

    def test_second_unmarked_two_view_report_is_ambiguous(self):
        source = report() + report().replace(START, "").replace(END, "")
        with self.assertRaises(ValueError):
            self.validator.validate_report(source, selected_views=SELECTED)

    def test_unknown_explicit_mode_still_fails_selected_reports(self):
        with self.assertRaises(ValueError):
            self.validator.validate_report(report(), observed_modes=("invented",), selected_views=SELECTED)

    def test_cli_selects_views_without_mutating_input(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "selected.md"
            path.write_text(report())
            before = path.read_bytes()
            command = [sys.executable, str(SCRIPT), "--log", str(path)]
            for name in SELECTED:
                command.extend(("--view", name))
            result = subprocess.run(command, capture_output=True, text=True)
            self.assertEqual(0, result.returncode, result.stderr)
            self.assertEqual(before, path.read_bytes())


class RawSkillFormatTest(unittest.TestCase):
    def setUp(self):
        self.validator = module()
        self.cutoff = datetime.fromisoformat("2026-10-12T11:00:00+00:00")

    def records(self, source):
        return self.validator._raw_skill_records(source, self.cutoff, allow_unmarked=True)

    def test_skill_field_supports_plain_and_code_names_without_parent_or_outcome_capture(self):
        for field in ("Skill: $agent-skills:test-driven-development", "- Skill: `$agent-skills:test-driven-development`"):
            source = raw(field + "\nInvoking parent: $agent-skills:using-agent-skills\nOutcome: $agent-tasks:agent-task")
            self.assertEqual([(datetime.fromisoformat("2026-10-12T10:00:00+00:00"),
                               "$agent-skills:test-driven-development", "codex")], self.records(source))

    def test_grouped_mixed_formats_preserve_cardinality_and_recorded_order(self):
        source = raw("Skill: $agent-tasks:agent-task\n- Invocation: `$agent-skills:using-agent-skills`\n$agent-skills:test-driven-development; parent: other",
                     "Skill invocations 1-3")
        self.assertEqual(["$agent-tasks:agent-task", "$agent-skills:using-agent-skills",
                          "$agent-skills:test-driven-development"], [item[1] for item in self.records(source)])

    def test_hidden_duplicate_and_malformed_skill_fields_do_not_supply_valid_singular_evidence(self):
        for body in ("<!-- Skill: $agent-tasks:agent-task -->", "```\nSkill: $agent-tasks:agent-task\n```",
                     "Skill: $agent-tasks:agent-task\nSkill: $agent-tasks:agent-task",
                     "Skill: $agent-tasks:agent-task arbitrary suffix"):
            with self.subTest(body=body), self.assertRaises(ValueError):
                self.records(raw(body))

    def test_after_cutoff_skill_is_excluded_without_hiding_pre_cutoff_failures(self):
        source = raw("Skill: $agent-tasks:agent-task")
        source += "\n### Skill invocation 2: 2026-10-12T12:00:00Z\n\nSkill: $unrelated\n"
        self.assertEqual(1, len(self.records(source)))


if __name__ == "__main__":
    unittest.main()
