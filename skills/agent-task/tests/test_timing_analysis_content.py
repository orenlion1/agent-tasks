#!/usr/bin/env python3
"""Validate report output, including the selected historical regression."""

from pathlib import Path
import importlib.util
import hashlib
import re
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT.parents[1] / "tests"))
from historical_logs import historical_file
sys.path.pop(0)

REPORT = historical_file("logs/LOG-simplify-ticket-headers.md")
START = "<!-- agent-task-timing-analysis:start -->"
END = "<!-- agent-task-timing-analysis:end -->"
VIEWS = (
    "End-to-end Gantt timeline",
    "Evidence-driven sequence",
    "Copilot Request-to-Review Latency",
    "Review Feedback Loop",
    "Timing Totals",
    "Per-Mode Model Usage",
)
SCRIPT = ROOT / "scripts" / "validate_timing_analysis.py"
PAIR = (
    "**Key takeaway:** The recorded interval is 30 seconds; runtime is unavailable.\n\n"
    "**Key suggestion:** Capture runtime endpoints before comparing execution cost."
)
RECOMMENDATIONS = "| Mode | Metric | Value | Coverage | Limitation | Action |\n| --- | --- | --- | --- | --- | --- |"


def fixture(modes=("spec", "ship"), unavailable=False):
    sections = [f"### {heading}\n\n{PAIR}\n" for heading in VIEWS]
    sections[-1] += "\n| Mode | Recorded elapsed interval | Input tokens |\n| --- | --- | --- |\n"
    for mode in modes:
        value = "Unavailable" if unavailable else "100"
        sections[-1] += f"| `{mode}` | 30 seconds | {value} |\n"
    sections[-1] += f"\n{RECOMMENDATIONS}\n"
    for mode in modes:
        value = "Unavailable" if unavailable else "100"
        sections[-1] += (
            f"| `{mode}` | Input tokens | {value} | One local invocation | "
            "No runtime attribution | Capture exact invocation spans next run |\n"
        )
    return f"{START}\n## Timing Analysis\n\n" + "\n".join(sections) + f"\n{END}\n"


def validator():
    spec = importlib.util.spec_from_file_location("validate_timing_analysis", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.validate_report


class SelectedReportRegressionTest(unittest.TestCase):
    def test_original_history_and_prelude_are_preserved(self):
        source = REPORT.read_bytes()
        prefix, rest = source.split(START.encode(), 1)
        _, suffix = rest.split(END.encode(), 1)
        self.assertEqual(
            "e0c7ddb28017842185cc7f196952489d99664d5d27ddd75afe5207fb691517b6",
            hashlib.sha256((prefix + suffix)[:37088]).hexdigest(),
        )

    def test_selected_report_has_its_own_interpretations(self):
        report = REPORT.read_text(encoding="utf-8").split(START, 1)[1].split(END, 1)[0]
        for heading in VIEWS:
            with self.subTest(view=heading):
                view = report.split(f"### {heading}\n", 1)[1].split("\n### ", 1)[0]
                self.assertEqual(1, len(re.findall(r"^\*\*Key takeaway:\*\* .+", view, re.M)))
                self.assertEqual(1, len(re.findall(r"^\*\*Key suggestion:\*\* .+", view, re.M)))

    def test_selected_report_validates_all_observed_modes(self):
        self.assertEqual(
            {"build-all", "spec", "plan", "ship"},
            validator()(REPORT.read_text(encoding="utf-8")),
        )


class TimingAnalysisContentTest(unittest.TestCase):
    def setUp(self):
        self.validate = validator()

    def assert_invalid(self, text, **kwargs):
        with self.assertRaises(ValueError):
            self.validate(text, **kwargs)

    def test_available_and_unavailable_telemetry_use_identical_content_contract(self):
        for unavailable in (False, True):
            for modes in (("build-all", "spec", "plan", "ship"), ("timing-analysis",)):
                with self.subTest(unavailable=unavailable, modes=modes):
                    self.assertEqual(set(modes), self.validate(fixture(modes, unavailable)))

    def test_missing_duplicate_and_reversed_pairs_are_rejected(self):
        takeaway, suggestion = PAIR.split("\n\n")
        for replacement in (takeaway, suggestion, PAIR + "\n\n" + PAIR,
                            suggestion + "\n\n" + takeaway):
            with self.subTest(replacement=replacement):
                self.assert_invalid(fixture().replace(PAIR, replacement, 1))

    def test_pairs_are_separate_nonempty_adjacent_paragraphs(self):
        for replacement in (
            "**Key takeaway:**\n\n**Key suggestion:** Do something.",
            "**Key takeaway:** A finding.\n\n**Key suggestion:**",
            PAIR.replace("\n\n", "\n"),
            PAIR.replace("\n\n", "\n\nAn intervening paragraph.\n\n"),
            PAIR.replace("\n\n", "\n\n<!-- hidden intervening content -->\n\n"),
            PAIR.replace("\n\n", "\n\n```\ncode\n```\n\n"),
        ):
            with self.subTest(replacement=replacement):
                self.assert_invalid(fixture().replace(PAIR, replacement, 1))

    def test_fences_comments_indented_code_and_quotes_cannot_supply_pairs(self):
        for replacement in (
            f"```markdown\n{PAIR}\n```",
            f"~~~~markdown\n{PAIR}\n~~~~",
            f"<!--\n{PAIR}\n-->",
            "\n".join("    " + line for line in PAIR.splitlines()),
            "\n".join("> " + line for line in PAIR.splitlines()),
        ):
            with self.subTest(replacement=replacement):
                self.assert_invalid(fixture().replace(PAIR, replacement, 1))

    def test_raw_turn_or_prelude_outside_report_cannot_supply_pairs(self):
        missing = fixture().replace(PAIR, "", 1)
        for heading in ("## Analytics Prelude", "## Turn: historical"):
            self.assert_invalid(missing + f"\n{heading}\n\n{PAIR}\n")
            self.assert_invalid(f"{heading}\n\n{PAIR}\n" + missing)

    def test_complete_report_cannot_be_placed_inside_a_raw_turn_or_prelude(self):
        for heading in ("## Analytics Prelude", "## Turn: historical"):
            self.assert_invalid(f"{heading}\n\n" + fixture())

    def test_duplicate_unmarked_task_wide_report_is_ambiguous(self):
        unmarked = fixture().replace(START, "").replace(END, "")
        self.assert_invalid(fixture() + unmarked)
        self.assert_invalid(unmarked + fixture())
        self.assertEqual({"spec", "ship"}, self.validate(
            fixture() + "\n## Turn: historical\n\n## Timing Analysis\n\nEarlier turn summary.\n"))

    def test_other_view_or_nested_heading_cannot_supply_pairs(self):
        for replacement in ("#### Subview\n\n" + PAIR,
                            "### Other view\n\n" + PAIR,
                            "Other report\n------------\n\n" + PAIR):
            self.assert_invalid(fixture().replace(PAIR, replacement, 1))
        self.assert_invalid(fixture().replace(PAIR, "", 1).replace(
            "### Evidence-driven sequence", "### Evidence-driven sequence\n\n" + PAIR, 1))

    def test_ambiguous_missing_or_reversed_report_boundaries_are_rejected(self):
        for text in (fixture() + fixture(), fixture().replace(START, ""),
                     fixture().replace(END, ""), END + "\n" + fixture(),
                     fixture().replace(START, "SWAP").replace(END, START).replace("SWAP", END)):
            with self.subTest(text=text[:80]):
                self.assert_invalid(text)

    def test_hidden_report_markers_cannot_create_a_report(self):
        for text in (f"```\n{fixture()}```\n", f"<!--\n{fixture()}-->\n"):
            self.assert_invalid(text)
        self.assertEqual({"spec", "ship"}, self.validate(f"```\n{fixture()}```\n" + fixture()))

    def test_html_blocks_cannot_supply_report_markers_or_prose_pairs(self):
        for tag in ("pre", "script", "style", "textarea", "div", "details"):
            with self.subTest(tag=tag):
                self.assert_invalid(f"<{tag}>\n{fixture()}\n</{tag}>")
                self.assert_invalid(fixture().replace(PAIR, f"<{tag}>\n{PAIR}\n</{tag}>", 1))
        self.assert_invalid(f"<div>\n<div>\n</div>\n{fixture()}\n</div>")

    def test_markdown_autolinks_are_not_html_blocks(self):
        for link in ("<https://example.org>", "<user@example.org>"):
            self.assertEqual({"spec", "ship"}, self.validate(link + "\n\n" + fixture()))

    def test_duplicate_missing_or_wrong_level_view_headings_are_rejected(self):
        for replacement in ("", "## Timing Totals", "#### Timing Totals",
                            "### Timing Totals\n\n" + PAIR + "\n\n### Timing Totals"):
            self.assert_invalid(fixture().replace("### Timing Totals", replacement))

    def test_raw_turn_and_prelude_heading_inside_region_are_rejected(self):
        for heading in ("## Analytics Prelude", "## Turn: hidden", "# Another report"):
            self.assert_invalid(fixture().replace(END, f"{heading}\n\n{END}"))

    def test_mode_coverage_comes_from_evidence_not_recommendations(self):
        text = fixture()
        row = next(line for line in text.splitlines() if line.startswith("| `ship` | Input tokens"))
        self.assert_invalid(text.replace(row + "\n", ""))
        # An explicit argument adds an obligation; it cannot narrow observed evidence.
        self.assert_invalid(text.replace(row + "\n", ""), observed_modes=("spec",))
        self.assert_invalid(text, observed_modes=("plan",))

    def test_duplicate_unknown_and_blank_recommendations_are_rejected(self):
        text = fixture()
        row = next(line for line in text.splitlines() if line.startswith("| `ship` | Input tokens"))
        for replacement in (row + "\n" + row, row.replace("`ship`", "`plan`"),
                            row.replace("| Input tokens |", "|  |"),
                            row.replace("Capture exact invocation spans next run", "")):
            self.assert_invalid(text.replace(row, replacement))

    def test_recommendation_table_must_be_visible_and_in_model_usage_view(self):
        text = fixture()
        prefix, table = text.split(RECOMMENDATIONS, 1)
        table = RECOMMENDATIONS + table.split(END)[0]
        missing = text.replace(table, "")
        for text in (missing + table,
                     missing.replace(PAIR, PAIR + "\n\n" + table, 1),
                     missing.replace(END, f"```\n{table}```\n{END}"),
                     missing.replace(END, f"<!--\n{table}-->\n{END}")):
            self.assert_invalid(text)
        self.assert_invalid(fixture().replace(END, f"### Other view\n\n{table}\n{END}"))
        self.assertEqual({"spec", "ship"}, self.validate(
            fixture().replace(RECOMMENDATIONS, "#### Recommendations\n\n" + RECOMMENDATIONS)))

    def test_unknown_observed_population_requires_explicit_local_evidence(self):
        text = re.sub(r"\| Mode \| Recorded elapsed interval.*?\n\n", "", fixture(), flags=re.S)
        self.assert_invalid(text)
        self.assertEqual({"spec", "ship"}, self.validate(text, observed_modes=("spec", "ship")))

    def test_local_interval_evidence_keeps_mode_obligations_without_usage_rows(self):
        text = fixture()
        evidence = "| Interval | Start | End |\n| --- | --- | --- |\n| `plan` | 10:00 | 10:30 |\n\n"
        self.assert_invalid(text.replace(PAIR, evidence + PAIR, 1))

    def test_extra_or_nested_view_evidence_still_requires_mode_recommendations(self):
        evidence = "| Mode | Elapsed |\n| --- | --- |\n| `plan` | 30 seconds |\n\n"
        for heading in ("#### More local evidence", "### Invocation evidence"):
            self.assert_invalid(fixture().replace(END, f"{heading}\n\n{evidence}{END}"))

    def test_unknown_modes_require_an_explicit_reason_without_invented_rows(self):
        source = fixture()
        prefix = source.split("| Mode | Recorded elapsed interval", 1)[0]
        limitation = "Observed modes: unavailable; the historical log has no mode boundaries."
        self.assertEqual(set(), self.validate(prefix + limitation + "\n\n" + END))
        self.assert_invalid(prefix + "Observed modes: unavailable;\n\n" + END)
        self.assert_invalid(source.replace(END, limitation + "\n\n" + END))

    def test_cli_is_read_only_and_has_useful_failure_exit(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "report.md"
            for source, expected in ((fixture(), 0), (fixture().replace(PAIR, "", 1), 1)):
                path.write_text(source, encoding="utf-8")
                before = path.read_bytes()
                result = subprocess.run([sys.executable, str(SCRIPT), "--log", str(path)],
                                        capture_output=True, text=True, check=False)
                self.assertEqual(expected, result.returncode, result.stderr)
                self.assertEqual(before, path.read_bytes())
                self.assertTrue(result.stdout if expected == 0 else result.stderr)


if __name__ == "__main__":
    unittest.main()
