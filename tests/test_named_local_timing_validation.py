#!/usr/bin/env python3
"""Compare four deterministic snapshots without access to archived conversations."""

import copy
import importlib.util
from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[1]


def module(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / "skills/agent-task/scripts" / f"{name}.py")
    result = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(result)
    return result


def references():
    return [
        dict(conversation_id=f"sample-{i}", usage_timestamp=f"2026-01-01T00:0{i}:00Z",
             input_tokens=100 * i, cached_input_tokens=20 * i, output_tokens=10 * i,
             total_tokens=110 * i, model_context_window=1000, last_input_tokens=50 * i,
             last_total_tokens=60 * i, input_capacity_percent=5 * i, total_capacity_percent=6 * i)
        for i in range(1, 5)
    ]


class NamedLocalTimingAcceptanceTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.usage = module("collect_local_usage")

    def test_all_four_raw_snapshots_match_each_additive_column_below_ten_percent(self):
        expected = references()
        self.assertEqual(4, len(expected))
        actual = list(reversed(references()))
        actual[0]["cached_input_tokens"] += 19
        self.assertEqual({row["conversation_id"] for row in expected},
                         {row["conversation_id"] for row in actual})
        result = self.usage.compare_snapshots(actual, expected)
        self.assertTrue(result["passed"])
        self.assertEqual(9.5, result["metrics"]["cached_input_tokens"]["deviation_percent"])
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
            actual = references()
            actual[0][field] = value
            with self.subTest(field=field), self.assertRaises(ValueError):
                self.usage.compare_snapshots(actual, references())

    def test_overlapping_task_totals_are_not_a_snapshot_population(self):
        with self.assertRaisesRegex(ValueError, "snapshot_population_mismatch"):
            self.usage.compare_snapshots(references()[:-1], references())

    def test_duplicate_conversation_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "duplicate_snapshot_conversation"):
            self.usage.compare_snapshots(references() + references()[:1], references())

    def test_cutoff_is_bound_to_each_snapshot(self):
        actual = references()
        actual[0]["cutoff"] = actual[1]["usage_timestamp"]
        with self.assertRaisesRegex(ValueError, "snapshot_cutoff_mismatch"):
            self.usage.compare_snapshots(actual, references())

    def test_invalid_capacity_is_rejected(self):
        actual = references()
        actual[0]["input_capacity_percent"] += 1
        with self.assertRaisesRegex(ValueError, "invalid_context_percentage"):
            self.usage.compare_snapshots(actual, references())


if __name__ == "__main__":
    unittest.main()
