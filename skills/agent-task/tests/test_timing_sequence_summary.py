#!/usr/bin/env python3
"""Compact sequence provenance must retain the exhaustive evidence gate."""

from copy import deepcopy
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "validate_timing_analysis.py"
SPEC = importlib.util.spec_from_file_location("summary_validator", SCRIPT)
validator = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(validator)
FIXTURE_SPEC = importlib.util.spec_from_file_location(
    "coverage_fixture", Path(__file__).with_name("test_timing_sequence_coverage.py"))
fixture = importlib.util.module_from_spec(FIXTURE_SPEC)
FIXTURE_SPEC.loader.exec_module(fixture)


def reports():
    detail = fixture.sample()
    summary = detail.replace("\n".join(fixture.ARROWS), "\n".join([
        fixture.ARROWS[0], fixture.ARROWS[-1].replace("1m 00s", "+4m")]))
    summary = summary.replace("### Evidence-driven sequence\n", """### Evidence-driven sequence

**Key takeaway:** Key workflow milestones retain the complete source inventory.

**Key suggestion:** Read the [exhaustive sequence](detail.md) for individual calls.
""")
    mapping = {"schema": "agent-task-sequence-summary/v1", "milestones": [
        {"source_checkpoints": [1], "observed_checkpoint": 1},
        {"source_checkpoints": [5, 6], "observed_checkpoint": 6},
    ]}
    return summary, detail, mapping


class TimingSequenceSummaryTest(unittest.TestCase):
    def check(self, summary=None, detail=None, mapping=None):
        defaults = reports()
        return validator.validate_sequence_summary(
            defaults[0] if summary is None else summary,
            defaults[1] if detail is None else detail,
            defaults[2] if mapping is None else mapping)

    def test_compact_summary_reuses_full_inventory_and_displayed_milestone_gaps(self):
        self.check()
        summary, detail, mapping = reports()
        for label in ("+4m", "4m 00s", "+240s"):
            self.check(summary.replace("+4m", label), detail, mapping)
        self.check(summary.replace(" - ", " — "), detail, mapping)

    def test_original_exhaustive_flag_still_rejects_summarized_arrows(self):
        with self.assertRaisesRegex(ValueError, "different counts"):
            validator.validate_sequence_coverage(reports()[0])

    def test_detail_cannot_omit_raw_invocations(self):
        summary, detail, mapping = reports()
        detail = detail.replace(fixture.ARROWS[1] + "\n", "")
        with self.assertRaisesRegex(ValueError, "different counts"):
            self.check(summary, detail, mapping)

    def test_detail_cannot_reorder_or_rename_skill_calls(self):
        summary, detail, mapping = reports()
        detail = detail.replace("1m 00s - invoke $agent-skills:using-agent-skills",
                                "1m 00s - invoke $agent-skills:other")
        with self.assertRaises(ValueError):
            self.check(summary, detail, mapping)

    def test_frozen_cutoffs_and_full_inventory_must_match(self):
        summary, detail, mapping = reports()
        for broken in (summary.replace(fixture.CUTOFF, "2026-10-02T09:06:00-04:00"),
                       summary.replace("| router invoked |", "| changed checkpoint |")):
            with self.subTest(broken=broken), self.assertRaises(ValueError):
                self.check(broken, detail, mapping)

    def test_rebased_source_links_resolve_to_the_same_evidence_and_fragment(self):
        summary, detail, mapping = reports()
        summary = summary.replace("| turn start |", "| [turn start](assets/raw.md#L1) |")
        detail = detail.replace("| turn start |", "| [turn start](raw.md#L1) |")
        with tempfile.TemporaryDirectory() as temporary:
            base = Path(temporary)
            def check(candidate):
                return validator.validate_sequence_summary(
                    candidate, detail, mapping, source_path=base / "summary.md",
                    detailed_path=base / "assets" / "detail.md")
            check(summary)
            for broken in (summary.replace("#L1", "#L2"),
                           summary.replace("assets/raw.md", "other/raw.md"),
                           summary.replace("[turn start]", "[different source]")):
                with self.subTest(broken=broken), self.assertRaises(ValueError):
                    check(broken)

    def test_previous_raw_checkpoint_gap_cannot_replace_displayed_gap(self):
        with self.assertRaisesRegex(ValueError, "duration"):
            self.check(reports()[0].replace("+4m", "+1m"))

    def test_distinct_source_occurrences_can_have_the_same_recorded_time(self):
        summary, detail, _ = reports()
        summary = summary.replace("Actions->>Codex: +4m - GitHub Actions passed",
                                  fixture.ARROWS[1] + "\n" + fixture.ARROWS[2])
        mapping = {"schema": "agent-task-sequence-summary/v1", "milestones": [
            {"source_checkpoints": [index], "observed_checkpoint": index}
            for index in (1, 2, 3)]}
        self.check(summary, detail, mapping)

    def test_positive_subsecond_remainder_is_truncated_not_rounded(self):
        summary, detail, mapping = reports()
        summary = summary.replace("09:04:00-04:00", "09:04:00.999-04:00")
        detail = detail.replace("09:04:00-04:00", "09:04:00.999-04:00")
        self.check(summary, detail, mapping)
        with self.assertRaisesRegex(ValueError, "duration"):
            self.check(summary.replace("+4m", "+4m1s"), detail, mapping)

    def test_clock_timestamps_and_invocation_ids_are_not_displayed(self):
        for suffix in (" at 09:04", " 2026-10-02T09:04:00-04:00",
                       " parent_invocation_id=abc", " child invocation ID: abc",
                       " 01a10000-0000-7000-8000-a00000000013"):
            with self.subTest(suffix=suffix), self.assertRaises(ValueError):
                self.check(reports()[0].replace("+4m - GitHub Actions passed",
                                              "+4m - GitHub Actions passed" + suffix))

    def test_notes_also_keep_clock_timestamps_and_ids_out(self):
        for note in ("09:04", "parent invocation ID: abc"):
            with self.subTest(note=note), self.assertRaises(ValueError):
                self.check(reports()[0].replace("sequenceDiagram", "sequenceDiagram\n"
                           f"    Note over Codex: {note}", 1))

    def test_anchor_participants_must_match_the_mapped_source_event(self):
        with self.assertRaisesRegex(ValueError, "participants"):
            self.check(reports()[0].replace("Actions->>Codex: +4m", "Codex->>Actions: +4m"))

    def test_mapping_cannot_duplicate_invent_or_misorder_source_occurrences(self):
        mutations = [
            [{"source_checkpoints": [1], "observed_checkpoint": 1},
             {"source_checkpoints": [1, 6], "observed_checkpoint": 6}],
            [{"source_checkpoints": [0], "observed_checkpoint": 0}],
            [{"source_checkpoints": [7], "observed_checkpoint": 7}],
            [{"source_checkpoints": [1], "observed_checkpoint": 2}],
            [{"source_checkpoints": [True], "observed_checkpoint": True}],
            [{"source_checkpoints": [1, 1], "observed_checkpoint": 1}],
            [{"source_checkpoints": [6, 5], "observed_checkpoint": 6}],
            [{"source_checkpoints": [1, 2], "observed_checkpoint": 1},
             {"source_checkpoints": [6], "observed_checkpoint": 6}],
            [{"source_checkpoints": [6], "observed_checkpoint": 6},
             {"source_checkpoints": [1], "observed_checkpoint": 1}],
        ]
        for milestones in mutations:
            mapping = deepcopy(reports()[2])
            mapping["milestones"] = milestones
            with self.subTest(milestones=milestones), self.assertRaises(ValueError):
                self.check(mapping=mapping)

    def test_mapping_schema_and_cardinality_are_checked(self):
        for mapping in ({}, [], {"schema": "other", "milestones": []},
                        {"schema": "agent-task-sequence-summary/v1", "milestones": []}):
            with self.subTest(mapping=mapping), self.assertRaises(ValueError):
                self.check(mapping=mapping)

    def run_cli(self, summary, detail, mapping, extra=()):
        with tempfile.TemporaryDirectory() as temporary:
            base = Path(temporary)
            (base / "summary.md").write_text(summary, encoding="utf-8")
            (base / "detail.md").write_text(detail, encoding="utf-8")
            (base / "mapping.json").write_text(json.dumps(mapping), encoding="utf-8")
            return subprocess.run([
                sys.executable, "-B", str(SCRIPT), "--log", str(base / "summary.md"),
                "--view", "Evidence-driven sequence", "--sequence-summary",
                str(base / "mapping.json"), *extra,
            ], cwd=base, text=True, capture_output=True, check=False)

    def test_cli_validates_detail_and_requires_visible_local_link(self):
        summary, detail, mapping = reports()
        result = self.run_cli(summary, detail, mapping, ("--detailed-sequence", "detail.md"))
        self.assertEqual(0, result.returncode, result.stderr)
        for broken in (summary.replace("(detail.md)", "(other.md)"),
                       summary.replace("[exhaustive sequence](detail.md)",
                                       "`detail.md`"),
                       summary.replace("[exhaustive sequence](detail.md)",
                                       "`[exhaustive sequence](detail.md)`"),
                       summary.replace("[exhaustive sequence](detail.md)",
                                       "![exhaustive sequence](detail.md)")):
            with self.subTest(broken=broken):
                result = self.run_cli(broken, detail, mapping, ("--detailed-sequence", "detail.md"))
                self.assertNotEqual(0, result.returncode)
                self.assertIn("link", result.stderr)

    def test_cli_rejects_missing_detail_or_conflicting_coverage_flags(self):
        for extra in ((), ("--detailed-sequence", "detail.md", "--sequence-coverage")):
            result = self.run_cli(*reports(), extra=extra)
            self.assertNotEqual(0, result.returncode)


if __name__ == "__main__":
    unittest.main()
