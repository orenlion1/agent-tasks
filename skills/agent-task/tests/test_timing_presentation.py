#!/usr/bin/env python3
"""Presentation primitives preserve the meaning of explicit timing evidence."""

import importlib.util
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
from zoneinfo import TZPATH, ZoneInfo


SCRIPT = Path(__file__).resolve().parents[1] / "scripts/timing_presentation.py"
SPEC = importlib.util.spec_from_file_location("timing_presentation", SCRIPT)
presentation = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(presentation)


class TimingPresentationTest(unittest.TestCase):
    def test_os_timezone_ignores_process_override_and_reads_its_actual_rules(self):
        source = next(Path(root) / "America/New_York" for root in TZPATH
                      if (Path(root) / "America/New_York").is_file())
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            zone_file = root / "zoneinfo/America/New_York"
            zone_file.parent.mkdir(parents=True)
            zone_file.write_bytes(source.read_bytes())
            localtime = root / "localtime"
            localtime.symlink_to(zone_file)
            with patch.dict(os.environ, {"TZ": "Pacific/Honolulu"}):
                zone = presentation.resolve_os_timezone(localtime, root / "timezone")
            self.assertEqual("America/New_York", zone.key)
            self.assertEqual("2026-01-01T07:00:00-05:00", presentation.local_timestamp("2026-01-01T12:00:00Z", zone))
            self.assertEqual("2026-07-01T08:00:00-04:00", presentation.local_timestamp("2026-07-01T12:00:00Z", zone))

    def test_copied_os_timezone_file_requires_matching_zone_evidence(self):
        source = next(Path(root) / "America/New_York" for root in TZPATH
                      if (Path(root) / "America/New_York").is_file())
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            localtime, name = root / "localtime", root / "timezone"
            localtime.write_bytes(source.read_bytes())
            name.write_text("America/New_York\n")
            self.assertEqual("America/New_York", presentation.resolve_os_timezone(localtime, name).key)
            name.write_text("Pacific/Honolulu\n")
            with self.assertRaises(ValueError):
                presentation.resolve_os_timezone(localtime, name)
            with self.assertRaises(ValueError):
                presentation.resolve_os_timezone(root / "missing", name)

    def test_local_presentation_preserves_instants_at_dst_fold_and_spring_gap(self):
        zone = ZoneInfo("America/New_York")
        fold = ["2026-11-01T05:30:00.123456Z", "2026-11-01T06:30:00.123456Z"]
        local = [presentation.local_timestamp(value, zone) for value in fold]
        self.assertEqual(["2026-11-01T01:30:00.123456-04:00", "2026-11-01T01:30:00.123456-05:00"], local)
        self.assertEqual(["Start", "60m 00s"], presentation.sequence_intervals(local))
        spring = [presentation.local_timestamp(value, zone) for value in
                  ("2026-03-08T06:30:00Z", "2026-03-08T07:30:00Z")]
        self.assertEqual(["2026-03-08T01:30:00-05:00", "2026-03-08T03:30:00-04:00"], spring)
        self.assertEqual(["Start", "60m 00s"], presentation.sequence_intervals(spring))
        self.assertEqual("2026-01-01T17:45:00+05:45", presentation.local_timestamp(
            "2026-01-01T12:00:00Z", ZoneInfo("Asia/Kathmandu")))
        with self.assertRaises(ValueError):
            presentation.local_timestamp("2026-01-01T12:00:00", zone)

    def test_timestamp_cli_uses_os_zone_even_with_conflicting_process_timezone(self):
        request = {"timestamps": ["2026-07-01T12:00:00Z", None]}
        result = subprocess.run([sys.executable, str(SCRIPT)], input=json.dumps(request),
                                text=True, capture_output=True, env={**os.environ, "TZ": "Pacific/Honolulu"})
        self.assertEqual(0, result.returncode, result.stderr)
        zone = presentation.resolve_os_timezone()
        self.assertEqual({"timestamps": {"timezone": zone.key, "values": [
            presentation.local_timestamp(request["timestamps"][0], zone), None]}}, json.loads(result.stdout))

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

    def test_elapsed_durations_keep_partial_seconds_unavailable_and_hours_distinct(self):
        for seconds, expected in ((None, "unavailable"), (0, "0s"), (0.4, "<1s"),
                                  (73.645, "1m 13s"), (509, "8m 29s"),
                                  (60, "1m"), (3600, "1h"), (8400.384, "2h 20m")):
            with self.subTest(seconds=seconds):
                self.assertEqual(expected, presentation.elapsed_duration(seconds))
        for value in (True, -1, "60", float("nan"), float("inf")):
            with self.subTest(value=value), self.assertRaises(ValueError):
                presentation.elapsed_duration(value)

    def test_observed_mode_note_preserves_meaning_and_escapes_each_generated_line(self):
        usage = {"input_tokens": 3811382, "output_tokens": 18551,
                 "cached_input_tokens": 3722624, "total_tokens": 3829933}
        note = presentation.observed_mode_note("Spec", 509, usage)
        self.assertIn("Spec — 8m 29s", note)
        self.assertIn("3.83M total reported within observed window", note)
        self.assertIn("3.81M input / 18.6k output / 3.72M cached", note)
        six_fields = usage | {"cache_write_input_tokens": None, "reasoning_output_tokens": 12}
        self.assertEqual(note, presentation.observed_mode_note("Spec", 509, six_fields))
        for field in ("cache_write_input_tokens", "reasoning_output_tokens"):
            with self.subTest(field=field), self.assertRaises(ValueError):
                presentation.observed_mode_note("Spec", 509, six_fields | {field: True})
        partial = presentation.observed_mode_note("Ship", 8400.384, usage, partial=True)
        self.assertIn("2h 20m observed (partial)", partial)
        missing = presentation.observed_mode_note("Init", None, None)
        self.assertIn("duration unavailable", missing)
        self.assertIn("total unavailable", missing)
        self.assertNotIn("0", missing)
        zero = presentation.observed_mode_note("Plan", 0, dict.fromkeys(usage, 0))
        self.assertIn("0 total reported within observed window", zero)
        hostile = presentation.observed_mode_note("Bad <script>; Note over A,B: injected", 1, usage)
        self.assertNotIn("<script>", hostile)
        self.assertNotIn("A,B:", hostile)
        for patch in ({"total_tokens": 1}, {"cached_input_tokens": 4000000},
                      {"input_tokens": True}):
            with self.subTest(patch=patch), self.assertRaises(ValueError):
                presentation.observed_mode_note("Spec", 509, {**usage, **patch})
        for kwargs in ({"mode": ""}, {"mode": "Spec\nNote over A,B"}, {"partial": "yes"}):
            with self.subTest(kwargs=kwargs), self.assertRaises(ValueError):
                presentation.observed_mode_note(**{"mode": "Spec", "duration_seconds": 509,
                                                   "usage": usage, **kwargs})

    def test_compact_profiles_and_bounded_adjustments_keep_responsive_layouts(self):
        gantt = presentation.mermaid_config("gantt")
        expected = {"useWidth": 1400, "leftPadding": 300, "rightPadding": 40,
                    "barHeight": 24, "barGap": 12, "topPadding": 56, "fontSize": 16,
                    "sectionFontSize": 16, "bottomMarginAdj": 0, "useMaxWidth": True}
        self.assertEqual(expected, gantt["gantt"])
        self.assertIn("rotate(0deg)", gantt["themeCSS"])
        self.assertIn("font-size: 16px", gantt["themeCSS"])
        self.assertEqual(12, presentation.mermaid_config("gantt", layout={"fontSize": 12})["gantt"]["fontSize"])
        sequence = presentation.mermaid_config("sequence")["sequence"]
        for key, value in {"boxMargin": 8, "actorMargin": 28, "messageMargin": 28,
                           "width": 125, "noteMargin": 16, "mirrorActors": False,
                           "useMaxWidth": True}.items():
            self.assertEqual(value, sequence[key])
        self.assertEqual(18, presentation.mermaid_config("gantt", layout={"fontSize": 18})["gantt"]["fontSize"])
        self.assertTrue(presentation.mermaid_config("sequence", layout={"mirrorActors": True})["sequence"]["mirrorActors"])
        for kind, layout in (("gantt", {"fontSize": 11}), ("gantt", {"bottomMarginAdj": -1}),
                             ("sequence", {"width": 124}), ("sequence", {"boxMargin": 7}),
                             ("sequence", {"useMaxWidth": 1}), ("sequence", {"mirrorActors": "false"})):
            with self.subTest(kind=kind, layout=layout), self.assertRaises(ValueError):
                presentation.mermaid_config(kind, layout=layout)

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
        self.assertEqual(300, gantt["gantt"]["leftPadding"])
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
        self.assertEqual(config["sequence"]["boxMargin"], 8)

    def test_gantt_keeps_broad_surfaces_and_outside_text_with_selected_theme(self):
        for theme in ("inherit", "light", "dark"):
            with self.subTest(theme=theme):
                config = presentation.mermaid_config("gantt", theme)
                variables = config["themeVariables"]
                for native in ("sectionBkgColor", "sectionBkgColor2", "altSectionBkgColor",
                               "taskTextOutsideColor", "textColor", "titleColor"):
                    self.assertNotIn(native, variables)
                css = config["themeCSS"]
                self.assertNotRegex(css, r"\.section(?:Title)?\s*\{")
                self.assertNotIn("prefers-color-scheme", css)
                self.assertIn("text.taskTextOutsideLeft[class], text.taskTextOutsideRight[class] "
                              "{ fill: inherit !important; }", css)
                # Local task boxes stay paired while their surrounding surface follows the host.
                self.assertEqual("#111827", variables["taskTextDarkColor"])
                self.assertEqual("#dbeafe", variables["activeTaskBkgColor"])
                self.assertEqual("#f1f5f9", variables["doneTaskBkgColor"])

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
