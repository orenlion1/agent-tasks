"""Metadata-only local usage notes for explicit sequence checkpoints."""

import importlib.util
from copy import deepcopy
from datetime import datetime, timedelta, timezone
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from historical_logs import historical_file


ROOT = Path(__file__).resolve().parents[1]
ASSET = historical_file("logs/assets/simplify-timing-analysis/ENRICHMENT-simplify-timing-analysis-local-sequence-v2.py")
TASK = "docs/tasks/TASK-simplify-timing-analysis.md"
CHECKPOINTS = (1, 10, 15, 48, 76, 153, 155)
FIELDS = ("input_tokens", "output_tokens", "cached_input_tokens", "reasoning_output_tokens",
          "cache_write_input_tokens", "total_tokens")


def at(seconds):
    origin = datetime(2026, 10, 13, tzinfo=timezone.utc)
    return (origin + timedelta(seconds=seconds)).isoformat().replace("+00:00", "Z")


def usage(input_tokens, output_tokens, cached, reasoning, cache_write=0):
    return dict(zip(FIELDS, (input_tokens, output_tokens, cached, reasoning,
                            cache_write, input_tokens + output_tokens)))


def response(identity, seconds, tokens, child=False):
    return {"host": "codex", "session_id": "root", "thread_id": "child" if child else "root",
            "turn_id": "child-turn" if child else "root-turn", "root_turn_id": "root-turn",
            "response_id": identity, "observed_at": at(seconds), "started_at": None,
            "phase_id": None, "step_id": None, "source_kind": "codex-native-response",
            "population": "task-child" if child else "task-root", "usage": tokens,
            "attribution": ({"kind": "parent_child", "parent_thread_id": "root",
                             "parent_turn_id": "root-turn", "source_line": 2} if child else
                            {"kind": "task_command", "source_line": 1, "record_sha256": "a" * 64}),
            "thread_cumulative_usage": usage(90000, 9000, 80000, 2000),
            "turn_cumulative_usage": usage(80000, 8000, 70000, 1000)}


def context(seconds, capacity, last_input, last_total, child=False, context_only=False):
    return {"host": "codex", "thread_id": "child" if child else "root",
            "turn_id": "child-turn" if child else "root-turn", "usage_timestamp": at(seconds),
            "population": "task-context-observation", "model_context_window": capacity,
            "last_input_tokens": last_input, "last_total_tokens": last_total,
            "input_capacity_percent": last_input * 100 / capacity,
            "total_capacity_percent": last_total * 100 / capacity,
            "request_usage_valid": not context_only,
            "context_semantics": "context-only-snapshot" if context_only else "latest-request-usage",
            "record_sha256": "b" * 64, "source_line": 3, "context_unavailable": {}}


def prepared():
    return {"schema": "agent-task-local-timing-preparation/v1", "status": "ready",
            "usage_status": "available", "reason": None, "task_artifact": TASK,
            "log_artifact": "logs/LOG-simplify-timing-analysis.md",
            "configuration": {"enabled": True, "effective_views": {"sequence": True},
                              "collect_usage": True, "usage_source": "local", "telemetry_required": False},
            "usage": {"schema": "agent-task-local-usage/v1", "task_artifact": TASK,
                      "window": {"from": at(0), "to": at(155)},
                      "task_usage": {
                          "responses": [response("r0", 0, usage(100, 20, 70, 5)),
                                        response("r1", 9.5, usage(200, 30, 100, 7, 3)),
                                        response("c0", 10, usage(40, 4, 10, 2), child=True),
                                        response("r2", 155, usage(60, 6, 0, 3))],
                          "context_snapshots": [context(9, 1000, 200, 230),
                                                context(9.9, 333, 111, 120, child=True),
                                                context(12, 2000, 400, 500, context_only=True)]},
                      "raw_snapshots": [], "exclusions": []}}


def inventory():
    return {"task_artifact": TASK, "cutoff": at(155),
            "events": [{"id": f"event-{number}", "checkpoint": number,
                        "at": at(0 if number == 1 else number)} for number in CHECKPOINTS]}


def load_asset():
    spec = importlib.util.spec_from_file_location("local_sequence_enrichment", ASSET)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


class LocalSequenceEnrichmentTest(unittest.TestCase):
    def test_asset_exposes_pure_enrichment_entry(self):
        self.assertTrue(ASSET.is_file(), "local sequence enrichment asset must exist")
        self.assertTrue(callable(load_asset().enrich))

    def enrich(self, source=None, events=None, checkpoints=CHECKPOINTS):
        return load_asset().enrich(source if source is not None else prepared(),
                                   events if events is not None else inventory(), checkpoints)

    def test_checkpoint_notes_are_cumulative_whole_task_responses_with_root_child_totals(self):
        result = self.enrich()
        self.assertEqual("agent-task-local-sequence-enrichment/v2", result["schema"])
        self.assertEqual("enriched", result["status"])
        self.assertIsNone(result["reason"])
        self.assertEqual(prepared()["usage"]["window"], result["window"])
        self.assertEqual(at(155), result["cutoff"])
        self.assertEqual(list(CHECKPOINTS), [row["checkpoint"] for row in result["notes"]])
        note = next(row for row in result["notes"] if row["checkpoint"] == 10)
        self.assertEqual(("event-10", at(10)), (note["id"], note["at"]))
        self.assertEqual((3, 2, 1), (note["response_count"], note["root_count"], note["child_count"]))
        self.assertEqual(usage(340, 54, 180, 14, 3), note["totals"])
        self.assertEqual(usage(300, 50, 170, 12, 3), note["root_totals"])
        self.assertEqual(usage(40, 4, 10, 2), note["child_totals"])
        self.assertEqual({field: 3 for field in FIELDS}, note["field_response_counts"])
        final = result["notes"][-1]
        self.assertEqual((4, 3, 1), (final["response_count"], final["root_count"], final["child_count"]))
        self.assertEqual(usage(400, 60, 180, 17, 3), final["totals"])
        self.assertEqual(final["totals"], result["reconciliation"]["totals"])
        self.assertEqual(4, result["reconciliation"]["response_count"])
        for note in result["notes"]:
            self.assertEqual("cumulative-admitted-task-usage-through-checkpoint", note["semantics"])
            self.assertIsNone(note["direct_step_usage"])
            self.assertEqual("direct_step_usage_unavailable_without_verified_checkpoint_join",
                             note["direct_step_reason"])

    def test_latest_root_context_is_same_record_and_preserves_context_only_semantics(self):
        result = self.enrich()
        first = next(row for row in result["notes"] if row["checkpoint"] == 10)["latest_root_context"]
        self.assertEqual(at(9), first["usage_timestamp"])
        self.assertEqual((1000, 200, 230, 20, 23),
                         tuple(first[key] for key in ("model_context_window", "last_input_tokens",
                                                     "last_total_tokens", "input_capacity_percent",
                                                     "total_capacity_percent")))
        later = next(row for row in result["notes"] if row["checkpoint"] == 15)["latest_root_context"]
        self.assertEqual((2000, 400, 500), tuple(later[key] for key in
                         ("model_context_window", "last_input_tokens", "last_total_tokens")))
        self.assertEqual("context-only-snapshot", later["context_semantics"])
        self.assertFalse(later["request_usage_valid"])
        self.assertEqual(25, later["total_capacity_percent"])
        self.assertIsNone(result["notes"][0]["latest_root_context"])
        self.assertTrue(result["notes"][0]["context_unavailable"])

    def test_context_from_another_turn_or_child_does_not_replace_admitted_root_context(self):
        source = prepared()
        foreign = context(14, 9999, 1111, 2222)
        foreign["turn_id"] = "unrelated-turn"
        source["usage"]["task_usage"]["context_snapshots"].append(foreign)
        latest = self.enrich(source)["notes"][-1]["latest_root_context"]
        self.assertEqual(at(12), latest["usage_timestamp"])
        self.assertEqual(2000, latest["model_context_window"])

    def test_identical_duplicates_and_cumulative_resets_cannot_inflate_usage(self):
        source = prepared()
        rows = source["usage"]["task_usage"]["responses"]
        rows[1]["thread_cumulative_usage"] = usage(2, 1, 1, 0)
        rows.append(deepcopy(rows[1]))
        result = self.enrich(source)
        self.assertEqual(4, result["reconciliation"]["response_count"])
        self.assertEqual(usage(400, 60, 180, 17, 3), result["reconciliation"]["totals"])

    def test_conflicting_duplicate_response_fails_closed(self):
        source = prepared()
        conflict = deepcopy(source["usage"]["task_usage"]["responses"][0])
        conflict["usage"]["input_tokens"] += 1
        conflict["usage"]["total_tokens"] += 1
        source["usage"]["task_usage"]["responses"].append(conflict)
        with self.assertRaises(ValueError):
            self.enrich(source)

    def test_foreign_lineage_and_unproved_populations_fail_closed(self):
        for patch in ({"session_id": "foreign"}, {"root_turn_id": "unrelated-turn"},
                      {"population": "raw-root"}, {"thread_id": "root"},
                      {"attribution": {"kind": "unproved"}}):
            with self.subTest(patch=patch):
                source = prepared()
                source["usage"]["task_usage"]["responses"][2].update(patch)
                with self.assertRaises(ValueError):
                    self.enrich(source)

    def test_mixed_raw_snapshots_and_private_payloads_are_not_projected(self):
        source = prepared()
        source["configuration"]["path"] = "/private/PRIVATE_SENTINEL"
        source["usage"]["raw_snapshots"] = [{"total_tokens": 99999999, "prompt": "PRIVATE_SENTINEL"}]
        source["usage"]["exclusions"] = [{"turn_id": "unrelated", "prompt": "PRIVATE_SENTINEL"}]
        source["usage"]["task_usage"]["responses"][0]["tool_payload"] = "PRIVATE_SENTINEL"
        result = self.enrich(source)
        self.assertEqual(460, result["reconciliation"]["totals"]["total_tokens"])
        self.assertNotIn("PRIVATE_SENTINEL", json.dumps(result))

    def test_no_checkpoint_usage_and_missing_fields_are_null_while_observed_zero_is_valid(self):
        source = prepared()
        source["usage"]["task_usage"]["responses"] = []
        source["usage"]["task_usage"]["context_snapshots"] = []
        # Declared available usage without a proven root cannot establish admission.
        with self.assertRaisesRegex(ValueError, "exact_root_turn_required"):
            self.enrich(source)
        source = prepared()
        for row in source["usage"]["task_usage"]["responses"]:
            row["observed_at"] = at(10)
        empty = self.enrich(source)["notes"][0]
        self.assertEqual(0, empty["response_count"])
        self.assertEqual({field: None for field in FIELDS}, empty["totals"])
        source = prepared()
        source["usage"]["task_usage"]["responses"][0]["usage"]["cached_input_tokens"] = None
        notes = self.enrich(source)["notes"]
        self.assertEqual(0, notes[0]["totals"]["cache_write_input_tokens"])
        self.assertIsNone(notes[-1]["totals"]["cached_input_tokens"])
        self.assertEqual(3, notes[-1]["field_response_counts"]["cached_input_tokens"])
        self.assertEqual(400, notes[-1]["totals"]["input_tokens"])

    def test_fractional_cutoff_includes_exact_endpoint_and_excludes_later_observations(self):
        source, events = prepared(), inventory()
        source["usage"]["window"]["to"] = events["cutoff"] = at(10.0005)
        events["events"] = [events["events"][0], {"id": "exact", "checkpoint": 155, "at": at(10.0005)}]
        rows = source["usage"]["task_usage"]["responses"]
        for row, seconds in zip(rows, (0, 10.0004, 10.0005, 10.0006)):
            row["observed_at"] = at(seconds)
        note = self.enrich(source, events, (1, 155))["notes"][-1]
        self.assertEqual(3, note["response_count"])
        self.assertEqual(usage(340, 54, 180, 14, 3), note["totals"])
        self.assertEqual(at(9), note["latest_root_context"]["usage_timestamp"])

    def test_same_instant_checkpoints_do_not_repeat_the_usage_note(self):
        events = inventory()
        events["events"][2]["at"] = events["events"][1]["at"]
        result = self.enrich(events=events)
        self.assertEqual([1, 10, 48, 76, 153, 155], [row["checkpoint"] for row in result["notes"]])
        self.assertEqual([15], [row["checkpoint"] for row in result["skipped_same_instant_checkpoints"]])
        self.assertEqual("same_instant_as_prior_selected_checkpoint",
                         result["skipped_same_instant_checkpoints"][0]["reason"])

    def test_forged_phase_and_start_metadata_never_create_a_checkpoint_join(self):
        source = prepared()
        source["usage"]["task_usage"]["responses"][1].update(
            started_at=at(1), phase_id="ship", step_id="event-10")
        result = self.enrich(source)
        self.assertEqual((1, 1, 1), tuple(result["coverage"][key] for key in
                         ("start_count", "phase_id_count", "step_id_count")))
        self.assertTrue(all(row["direct_step_usage"] is None for row in result["notes"]))

    def test_task_window_and_inventory_cutoff_must_match(self):
        for target, key, value in (("inventory", "cutoff", at(154)),
                                   ("inventory", "task_artifact", "docs/tasks/TASK-unrelated.md"),
                                   ("usage", "task_artifact", "docs/tasks/TASK-unrelated.md"),
                                   ("window", "from", at(1))):
            with self.subTest(target=target, key=key):
                source, events = prepared(), inventory()
                destination = events if target == "inventory" else source["usage"]
                if target == "window":
                    destination = destination["window"]
                destination[key] = value
                with self.assertRaises(ValueError):
                    self.enrich(source, events)

    def test_context_percentage_requires_the_same_snapshot_numerator_and_capacity(self):
        source = prepared()
        source["usage"]["task_usage"]["context_snapshots"][0]["input_capacity_percent"] = 99
        with self.assertRaises(ValueError):
            self.enrich(source)

    def test_configuration_gates_precede_inventory_access(self):
        for key, value, reason in (("enabled", False, "timing_analysis_disabled"),
                                   ("effective_views", {"sequence": False}, "sequence_view_disabled"),
                                   ("collect_usage", False, "usage_collection_disabled")):
            with self.subTest(key=key):
                source = prepared()
                source["configuration"][key] = value
                result = self.enrich(source, object())
                self.assertEqual(("skipped", reason, []),
                                 (result["status"], result["reason"], result["notes"]))
        source = prepared()
        source["configuration"]["usage_source"] = "telemetry"
        with self.assertRaisesRegex(ValueError, "local_usage_source_required"):
            self.enrich(source, object())

    def test_unavailable_preparation_keeps_its_precise_reason(self):
        source = prepared()
        source.update(usage_status="unavailable", reason="task_artifact_unavailable", usage=None)
        result = self.enrich(source, object())
        self.assertEqual(("unavailable", "task_artifact_unavailable", []),
                         (result["status"], result["reason"], result["notes"]))

    def test_unknown_preparation_status_or_error_is_fatal(self):
        for status, reason in (("unexpected", "source_unavailable"),
                               (None, None), ("unavailable", None),
                               ("unavailable", "unknown_source_error")):
            with self.subTest(status=status, reason=reason):
                source = prepared()
                source.update(usage_status=status, reason=reason, usage=None)
                with self.assertRaises(ValueError):
                    self.enrich(source, object())

    def cli(self, directory, source, events, baseline=None, missing_inputs=False):
        directory = Path(directory)
        raw = (json.dumps(source, sort_keys=True, separators=(",", ":")) + "\n").encode()
        prepared_path, inventory_path = directory / "prepared.json", directory / "inventory.json"
        baseline_path, output_path = directory / "baseline.json", directory / "output.json"
        prepared_path.write_bytes(raw)
        if not missing_inputs:
            inventory_path.write_text(json.dumps(events))
            if baseline is None:
                baseline = {"source_sha256": sha256(raw).hexdigest(),
                            **self.enrich(source, events)["reconciliation"]}
            baseline_path.write_text(json.dumps(baseline))
        command = [sys.executable, str(ASSET), "--prepared", str(prepared_path),
                   "--inventory", str(inventory_path), "--baseline-summary", str(baseline_path),
                   "--output", str(output_path), "--checkpoint", "1", "--checkpoint", "155"]
        return subprocess.run(command, text=True, capture_output=True), output_path, command, raw

    def test_disabled_cli_does_not_open_missing_inventory_or_baseline(self):
        source = prepared()
        source["configuration"]["enabled"] = False
        with TemporaryDirectory() as directory:
            result, output, _, _ = self.cli(directory, source, None, missing_inputs=True)
            self.assertEqual(0, result.returncode, result.stderr)
            data = json.loads(output.read_text())
            self.assertEqual(("skipped", "timing_analysis_disabled"), (data["status"], data["reason"]))
            self.assertEqual([], data["notes"])

    def test_cli_checks_frozen_source_hash_and_totals_then_writes_deterministic_metadata(self):
        with TemporaryDirectory() as directory:
            result, output, command, raw = self.cli(directory, prepared(), inventory())
            self.assertEqual(0, result.returncode, result.stderr)
            first = output.read_bytes()
            data = json.loads(first)
            self.assertEqual([1, 155], [row["checkpoint"] for row in data["notes"]])
            self.assertIn(sha256(raw).hexdigest(), data["provenance"].values())
            self.assertNotIn(directory, first.decode())
            repeated = subprocess.run(command, text=True, capture_output=True)
            self.assertEqual(0, repeated.returncode, repeated.stderr)
            self.assertEqual(first, output.read_bytes())
        for field in ("source_sha256", "response_count", "totals"):
            with self.subTest(field=field), TemporaryDirectory() as directory:
                source = prepared()
                raw = (json.dumps(source, sort_keys=True, separators=(",", ":")) + "\n").encode()
                baseline = {"source_sha256": sha256(raw).hexdigest(), **self.enrich()["reconciliation"]}
                if field == "source_sha256":
                    baseline[field] = "0" * 64
                elif field == "response_count":
                    baseline[field] += 1
                else:
                    baseline[field]["total_tokens"] += 1
                result, output, _, _ = self.cli(directory, source, inventory(), baseline)
                self.assertNotEqual(0, result.returncode)
                self.assertFalse(output.exists())
                self.assertNotIn(directory, result.stderr)

    def test_cli_rejects_byte_drift_even_when_prepared_json_is_semantically_identical(self):
        with TemporaryDirectory() as directory:
            result, output, command, _ = self.cli(directory, prepared(), inventory())
            self.assertEqual(0, result.returncode, result.stderr)
            original_output = output.read_bytes()
            source_path = Path(directory) / "prepared.json"
            original_source = json.loads(source_path.read_text())
            source_path.write_bytes(source_path.read_bytes() + b" \n")
            self.assertEqual(original_source, json.loads(source_path.read_text()))
            rejected = subprocess.run(command, text=True, capture_output=True)
            self.assertNotEqual(0, rejected.returncode)
            self.assertEqual(original_output, output.read_bytes())
            self.assertNotIn(directory, rejected.stdout + rejected.stderr)


if __name__ == "__main__":
    unittest.main()
