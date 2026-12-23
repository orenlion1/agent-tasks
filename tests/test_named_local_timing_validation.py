#!/usr/bin/env python3
"""Acceptance: archived local timing evidence reconciles the frozen worktree table."""

import copy
import hashlib
import importlib.util
import json
from pathlib import Path
import re
import unittest

from historical_logs import historical_file


ROOT = Path(__file__).resolve().parents[1]
ASSET = historical_file("logs/assets/workflow-artifact-naming/REPORT-workflow-artifact-naming-local-timing-validation-v1.json")
# Byte-identical copies of the original documents, so docs/ can stay local.
FIXTURES = ROOT / "tests/fixtures/historical-docs"
REPORT_PATH = "docs/reports/REPORT-workflow-artifact-naming-local-timing-validation-v1.md"
REPORT = FIXTURES / "REPORT-workflow-artifact-naming-local-timing-validation-v1.md.txt"
LOG = historical_file("logs/LOG-workflow-artifact-naming.md")
TABLE = FIXTURES / "worktree-table.md.txt"


def module(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / "skills/agent-task/scripts" / f"{name}.py")
    result = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(result)
    return result


def references():
    text = TABLE.read_text(encoding="utf-8")
    timestamps = dict(re.findall(r"^\| `([^`]+)` \| `(\d{4}-[^`]+Z)` \|$", text, re.M))
    fields = ("input_tokens", "output_tokens", "cached_input_tokens", "total_tokens", "model_context_window",
              "last_input_tokens", "last_total_tokens", "input_capacity_percent", "total_capacity_percent")
    rows = []
    for line in text.splitlines():
        cells = [cell.strip() for cell in line.split("|")[1:-1]]
        if len(cells) != 10 or not cells[0].startswith("`"):
            continue
        identifier = cells[0].strip("`")
        row = {"conversation_id": identifier, "usage_timestamp": timestamps[identifier],
               "cutoff": timestamps[identifier]}
        for field, cell in zip(fields, cells[1:]):
            row[field] = float(cell[:-1]) if cell.endswith("%") else int(cell.replace(",", ""))
        rows.append(row)
    return rows


class NamedLocalTimingAcceptanceTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.summary = json.loads(ASSET.read_text(encoding="utf-8"))
        cls.evidence = cls.summary["evidence"]
        cls.usage = module("collect_local_usage")

    def test_all_four_raw_snapshots_match_each_additive_column_below_ten_percent(self):
        expected = references()
        self.assertEqual(4, len(expected))
        actual = self.evidence["raw_snapshots"]
        self.assertEqual({row["conversation_id"] for row in expected},
                         {row["conversation_id"] for row in actual})
        result = self.usage.compare_snapshots(actual, expected)
        self.assertTrue(result["passed"])
        self.assertEqual(self.evidence["comparison"], result)
        for metric in result["metrics"].values():
            self.assertLess(metric["deviation_percent"], 10)

    def test_exact_ten_percent_is_failure_in_the_named_population(self):
        expected = references()
        actual = copy.deepcopy(expected)
        # Multiplication preserves each row's input/output/cache partitions and
        # gives exactly 10 percent across the same four timestamps/populations.
        for row in actual:
            for field in self.usage.ADDITIVE:
                row[field] *= 11
            row["input_capacity_percent"] = row["last_input_tokens"] / row["model_context_window"] * 100
            row["total_capacity_percent"] = row["last_total_tokens"] / row["model_context_window"] * 100
        scaled_reference = copy.deepcopy(expected)
        for row in scaled_reference:
            for field in self.usage.ADDITIVE:
                row[field] *= 10
        result = self.usage.compare_snapshots(actual, scaled_reference)
        self.assertFalse(result["passed"])
        self.assertTrue(all(metric["deviation_percent"] == 10 for metric in result["metrics"].values()))

    def test_context_and_snapshot_timestamps_cannot_be_exchanged(self):
        for field, value in (("model_context_window", 1), ("usage_timestamp", "2026-10-12T19:00:00Z")):
            actual = copy.deepcopy(self.evidence["raw_snapshots"])
            actual[0][field] = value
            with self.subTest(field=field), self.assertRaises(ValueError):
                self.usage.compare_snapshots(actual, references())

    def test_task_totals_remain_separate_from_the_raw_reference_population(self):
        task = self.evidence["task_usage"]
        self.assertEqual(766, task["response_count"])
        self.assertEqual(888, task["context_observation_count"])
        for field in self.usage.FIELDS:
            self.assertEqual(task["totals"][field], task["root_totals"][field] + task["child_totals"][field])
        self.assertNotEqual(task["totals"]["total_tokens"], self.evidence["comparison"]["metrics"]["total_tokens"]["actual"])
        self.assertIn("01a1311d-7ed2-71b0-809e-4386aaaa5b6a", self.evidence["excluded_from_task_usage"])
        self.assertEqual({}, task["by_phase"])
        self.assertEqual([], task["counter_issues"])
        self.assertEqual([], task["source_gaps"])

    def test_original_log_table_and_historical_assets_are_preserved(self):
        prefix = LOG.read_bytes()[:self.evidence["original_log_bytes"]]
        self.assertEqual(self.evidence["original_log_sha256"], hashlib.sha256(prefix).hexdigest())
        self.assertEqual(self.evidence["reference_sha256"], hashlib.sha256(TABLE.read_bytes()).hexdigest())
        self.assertEqual(39, len(self.evidence["historical_assets"]))
        for relative, expected in self.evidence["historical_assets"].items():
            self.assertEqual(expected, hashlib.sha256(historical_file(relative).read_bytes()).hexdigest(), relative)

    def test_selected_report_keeps_the_original_raw_skill_inventory(self):
        raw = LOG.read_bytes()[:self.evidence["original_log_bytes"]].decode("utf-8")
        self.assertEqual({"build-all", "spec", "plan", "ship", "timing-analysis"},
                         module("validate_timing_analysis").validate_report(
                             REPORT.read_text(encoding="utf-8"), selected_views=self.evidence["selected_views"],
                             sequence_coverage=True, raw_source=raw))

    def test_derived_receipt_is_unique_and_artifacts_match_the_archive(self):
        self.assertEqual(1, LOG.read_text(encoding="utf-8").count("<!-- agent-task-local-timing-validation:v1 -->"))
        fingerprint = hashlib.sha256(json.dumps(self.evidence, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
        self.assertEqual(fingerprint, self.summary["fingerprint"])
        self.assertIn(fingerprint, LOG.read_text(encoding="utf-8"))
        self.assertIn(REPORT_PATH, self.summary["artifacts"])
        for relative, expected in self.summary["artifacts"].items():
            source = REPORT if relative == REPORT_PATH else historical_file(relative)
            self.assertEqual(expected, hashlib.sha256(source.read_bytes()).hexdigest(), relative)


if __name__ == "__main__":
    unittest.main()
