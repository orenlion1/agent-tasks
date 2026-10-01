#!/usr/bin/env python3
"""Presentation primitives preserve the meaning of explicit timing evidence."""

import importlib.util
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest


SCRIPT = Path(__file__).resolve().parents[1] / "scripts/timing_presentation.py"
SPEC = importlib.util.spec_from_file_location("timing_presentation", SCRIPT)
presentation = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(presentation)


class TimingPresentationTest(unittest.TestCase):
    def test_intervals_ignore_untimed_messages_and_keep_same_time_observations(self):
        checkpoints = [None, "2026-01-01T00:00:00Z", None,
                       "2026-01-01T00:01:00Z", "2025-12-31T19:01:00-05:00",
                       None, "2026-01-01T00:03:05Z"]
        before = checkpoints[:]
        self.assertEqual([None, "Start", None, "1m 00s", "Same recorded time",
                          None, "2m 05s"], presentation.sequence_intervals(checkpoints))
        self.assertEqual(before, checkpoints)

    def test_fractional_evidence_is_not_rewritten_or_mistaken_for_coincidence(self):
        checkpoints = ["2026-01-01T00:00:00.100Z", "2026-01-01T00:00:00.900Z",
                       "2026-01-01T00:01:02.100Z"]
        self.assertEqual(["Start", "<1s", "1m 01s"],
                         presentation.sequence_intervals(checkpoints))
        self.assertEqual("2026-01-01T00:00:00.100Z", checkpoints[0])

    def test_invalid_or_decreasing_checkpoints_fail_closed(self):
        for checkpoints in (["2026-01-01T00:00:00"], [True], "2026-01-01T00:00:00Z",
                            ["2026-01-01T00:00:00.900Z", "2026-01-01T00:00:00.100Z"]):
            with self.subTest(checkpoints=checkpoints), self.assertRaises(ValueError):
                presentation.sequence_intervals(checkpoints)
        self.assertEqual([], presentation.sequence_intervals([]))
        self.assertEqual([None, None], presentation.sequence_intervals([None, None]))

    def test_compact_counts_have_consistent_units_and_round_at_unit_boundaries(self):
        for count, expected in ((None, "unavailable"), (0, "0"), (999, "999"),
                                (1000, "1.0k"), (25448, "25.4k"),
                                (999949, "999.9k"), (999950, "1.00M"),
                                (1000000, "1.00M"), (3684966, "3.68M"),
                                (2596736, "2.60M")):
            with self.subTest(count=count):
                self.assertEqual(expected, presentation.compact_count(count))
        for count in (-1, True, 1.5, "1000"):
            with self.subTest(count=count), self.assertRaises(ValueError):
                presentation.compact_count(count)

    def test_phase_usage_distinguishes_unavailable_zero_and_cached_subset(self):
        self.assertEqual("3.68M input / 25.4k output / 3.57M cached",
                         presentation.phase_usage(3684966, 25448, 3570048))
        self.assertEqual("0 input / 0 output / 0 cached", presentation.phase_usage(0, 0, 0))
        self.assertEqual("input unavailable / output unavailable / cached unavailable",
                         presentation.phase_usage())
        self.assertEqual("5 input / 1 output / cached unavailable", presentation.phase_usage(5, 1))
        with self.assertRaises(ValueError):
            presentation.phase_usage(10, 1, 11)

    def test_issue_labels_preserve_recorded_title_key_and_missing_title(self):
        title = "Preserve Capitalization and the complete recorded issue title"
        label = presentation.issue_label("Task", title, "ABC-0902")
        self.assertEqual(f"Task / {title} (ABC-0902)", label)
        wrapped = presentation.mermaid_text(label, wrap=30)
        self.assertEqual(label, wrapped.replace("<br/>", " "))
        self.assertIn("<br/>", wrapped)
        self.assertEqual("Epic / title unavailable (ABC-7)",
                         presentation.issue_label("Epic", None, "ABC-7"))
        for args in (("E1", title, "ABC-7"), ("Task", "", "ABC-7"),
                     ("Task", title, "ABC-7\nsection injected")):
            with self.subTest(args=args), self.assertRaises(ValueError):
                presentation.issue_label(*args)

    def test_mermaid_text_escapes_control_syntax_and_keeps_literal_characters(self):
        source = 'Fix <script> & "quotes": [x], #35;'
        escaped = presentation.mermaid_text(source, wrap=0)
        self.assertNotIn("<script>", escaped)
        self.assertNotIn('"', escaped)
        self.assertNotIn(":", escaped)
        self.assertNotIn(",", escaped)
        decoded = re.sub(r"#(\d+);", lambda match: chr(int(match[1])), escaped)
        self.assertEqual(source, decoded)
        with self.assertRaises(ValueError):
            presentation.mermaid_text("title\nsection injected")

    def test_init_pairs_box_colors_without_overriding_unboxed_text(self):
        for theme in ("inherit", "light", "dark"):
            for kind in ("gantt", "sequence", "flowchart"):
                with self.subTest(theme=theme, kind=kind):
                    config = presentation.mermaid_config(kind, theme)
                    directive = presentation.mermaid_init(kind, theme)
                    self.assertEqual(config, json.loads(directive[len("%%{init: "):-len("}%%")]))
                    self.assertNotRegex(config["themeCSS"], r"(?:^|})\s*text\s*\{")
                    self.assertNotIn("lineColor", config["themeVariables"])
                    if theme == "inherit":
                        self.assertNotIn("theme", config)
                    else:
                        self.assertEqual("default" if theme == "light" else "dark", config["theme"])
        gantt = presentation.mermaid_config("gantt")
        self.assertEqual("#111827", gantt["themeVariables"]["taskTextColor"])
        self.assertEqual("#dbeafe", gantt["themeVariables"]["taskBkgColor"])
        self.assertEqual(360, gantt["gantt"]["leftPadding"])
        flow = presentation.mermaid_config("flowchart")
        self.assertIn(".node .label span", flow["themeCSS"])
        self.assertIn(".node .label text", flow["themeCSS"])

    def test_sequence_marker_and_layout_contract_is_explicit(self):
        config = presentation.mermaid_config("sequence")
        css = config["themeCSS"]
        for required in ("marker[id$=-sequencenumber] circle", "fill: #1d4ed8 !important",
                         "r: 10px", "font-size: 18px !important", "font-weight: 700 !important",
                         "stroke: none !important"):
            self.assertIn(required, css)
        self.assertEqual("#ffffff", config["themeVariables"]["sequenceNumberColor"])
        self.assertEqual(600, config["sequence"]["actorFontWeight"])
        self.assertEqual(600, config["sequence"]["noteFontWeight"])
        self.assertGreaterEqual(config["sequence"]["boxMargin"], 24)

    def test_all_gantt_section_bands_pair_unboxed_labels_with_neutral_surfaces(self):
        for theme in ("inherit", "light", "dark"):
            with self.subTest(theme=theme):
                config = presentation.mermaid_config("gantt", theme)
                variables = config["themeVariables"]
                self.assertEqual("#111827", variables["taskTextOutsideColor"])
                self.assertEqual("#e2e8f0", variables["sectionBkgColor"])
                self.assertEqual("#e2e8f0", variables["sectionBkgColor2"])
                self.assertEqual("#f1f5f9", variables["altSectionBkgColor"])
                self.assertIn(".section { opacity: 1 !important; }", config["themeCSS"])
                self.assertIn(".sectionTitle { fill: #111827 !important; }", config["themeCSS"])

    def test_only_bounded_known_layout_overrides_are_accepted(self):
        self.assertEqual(1900, presentation.mermaid_config("gantt", layout={"useWidth": 1900})["gantt"]["useWidth"])
        for kwargs in ({"kind": "pie"}, {"kind": "gantt", "theme": "unknown"},
                       {"kind": "gantt", "layout": {"useWidth": 10}},
                       {"kind": "gantt", "layout": {"fontSize": True}},
                       {"kind": "sequence", "layout": {"themeCSS": "text {}"}}):
            with self.subTest(kwargs=kwargs), self.assertRaises(ValueError):
                presentation.mermaid_config(**kwargs)

    def test_json_cli_is_read_only_and_rejects_partial_invalid_requests(self):
        request = {"intervals": [None, "2026-01-01T00:00:00Z"],
                   "usage": {"input_tokens": 1000, "output_tokens": 0},
                   "issue": {"issue_type": "Epic", "title": "A recorded title", "key": "XYZ-8"},
                   "diagram": {"kind": "sequence", "theme": "dark"}}
        result = subprocess.run([sys.executable, str(SCRIPT)], input=json.dumps(request),
                                text=True, capture_output=True)
        self.assertEqual(0, result.returncode, result.stderr)
        output = json.loads(result.stdout)
        self.assertEqual([None, "Start"], output["intervals"])
        self.assertEqual("Epic / A recorded title (XYZ-8)", output["issue"]["text"])
        self.assertEqual("1.0k input / 0 output / cached unavailable", output["usage"])
        self.assertTrue(output["diagram"].startswith("%%{init: "))
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "evidence.json"
            source.write_text(json.dumps(request))
            before = source.read_bytes()
            result = subprocess.run([sys.executable, str(SCRIPT), "--input", str(source)],
                                    text=True, capture_output=True)
            self.assertEqual(0, result.returncode, result.stderr)
            self.assertEqual(before, source.read_bytes())
        for invalid in ({"unknown": []}, {"usage": {"cached_input_tokens": -1}},
                        {"diagram": {"kind": "sequence", "layout": {"boxMargin": 0}}}):
            result = subprocess.run([sys.executable, str(SCRIPT)], input=json.dumps(invalid),
                                    text=True, capture_output=True)
            self.assertNotEqual(0, result.returncode)
            self.assertEqual("", result.stdout)
            self.assertNotIn("Traceback", result.stderr)


if __name__ == "__main__":
    unittest.main()
