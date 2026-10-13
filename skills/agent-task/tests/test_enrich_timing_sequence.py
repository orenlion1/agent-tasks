"""Runtime contracts for portable local sequence enrichment."""
import importlib.util
import hashlib
import json
import subprocess
import tempfile
import unittest
from copy import deepcopy
from datetime import datetime, timedelta, timezone
from pathlib import Path


SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
SCRIPT = SCRIPTS / "enrich_timing_sequence.py"
TASK = "custom/tasks/TASK-example.md"
FIELDS = ("input_tokens", "cached_input_tokens", "cache_write_input_tokens",
          "output_tokens", "reasoning_output_tokens", "total_tokens")


def at(seconds):
    return (datetime(2026, 1, 1, tzinfo=timezone.utc) + timedelta(seconds=seconds)).isoformat()


def usage(inputs, outputs, cached, reasoning=1):
    return dict(zip(FIELDS, (inputs, cached, 0, outputs, reasoning, inputs + outputs)))


def response(identity, seconds, tokens, child=False):
    return {"host": "codex", "session_id": "root", "root_turn_id": "root-turn",
            "thread_id": "child" if child else "root", "turn_id": "child-turn" if child else "root-turn",
            "response_id": identity, "observed_at": at(seconds), "usage_timestamp": at(0),
            "source_line": 2, "record_sha256": "a" * 64,
            "started_at": None, "phase_id": None, "step_id": None,
            "population": "task-child" if child else "task-root", "usage": tokens,
            "attribution": {"kind": "parent_child" if child else "task_command"},
            "thread_cumulative_usage": usage(90000, 9000, 80000)}


def prepared():
    return {"schema": "agent-task-local-timing-preparation/v1", "status": "ready",
            "usage_status": "available", "task_artifact": TASK,
            "configuration": {"enabled": True, "effective_views": {"sequence": True},
                              "collect_usage": True, "usage_source": "local", "telemetry_required": False},
            "usage": {"schema": "agent-task-local-usage/v1", "task_artifact": TASK,
                      "window": {"from": at(0), "to": at(10)},
                      "coverage": {"counter_issues": [], "source_gaps": []},
                      "task_usage": {"responses": [response("pre", 1, usage(100, 20, 70)),
                                                   response("spec", 2, usage(40, 4, 10), True),
                                                   response("plan", 5, usage(200, 30, 100)),
                                                   response("ship", 9.5, usage(80, 8, 30), True),
                                                   response("end", 10, usage(60, 6, 0))],
                                     "by_phase": {}, "context_snapshots": []}}}


def inventory():
    endpoints = ((1, 0, "checkpoint", None, None),
                 (2, 2, "mode_started", "spec", "spec-inv"),
                 (3, 5, "mode_ended", "spec", "spec-inv"),
                 (4, 5, "mode_started", "plan", "plan-inv"),
                 (5, 8, "mode_ended", "plan", "plan-inv"),
                 (6, 8, "mode_started", "ship", "ship-inv"),
                 (7, 10, "analysis_cutoff", "ship", "ship-inv"))
    return {"schema": "agent-task-timing-sequence-inventory/v1", "task_artifact": TASK,
            "cutoff": at(10), "requested_modes": ["init", "spec", "plan", "ship"],
            "events": [{"checkpoint": number, "id": "event-" + str(number), "at": at(seconds),
                        "kind": kind, "mode": mode, "invocation_id": invocation}
                       for number, seconds, kind, mode, invocation in endpoints],
            "mode_windows": [{"id": "spec-leaf", "mode": "spec", "start_checkpoint": 2,
                              "end_checkpoint": 3, "partial": False},
                             {"id": "plan-leaf", "mode": "plan", "start_checkpoint": 4,
                              "end_checkpoint": 5, "partial": False},
                             {"id": "ship-leaf", "mode": "ship", "start_checkpoint": 6,
                              "end_checkpoint": 7, "partial": True}]}


def load_module():
    spec = importlib.util.spec_from_file_location("timing_sequence_enrichment", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class EnrichTimingSequenceTest(unittest.TestCase):
    def enrich(self, source=None, events=None, checkpoints=None):
        return load_module().enrich(prepared() if source is None else source,
                                    inventory() if events is None else events, checkpoints)

    def test_generic_cumulative_notes_retain_all_six_fields_and_ignore_carried_counters(self):
        result = self.enrich(checkpoints=[3, 7])
        self.assertEqual("agent-task-timing-sequence-enrichment/v1", result["schema"])
        self.assertEqual(TASK, result["task_artifact"])
        self.assertEqual([3, 7], [row["checkpoint"] for row in result["notes"]])
        note = result["notes"][0]
        self.assertEqual((3, 2, 1), (note["response_count"], note["root_count"], note["child_count"]))
        self.assertEqual(usage(340, 54, 180, 3), note["totals"])
        self.assertEqual(usage(300, 50, 170, 2), note["root_totals"])
        self.assertEqual(usage(40, 4, 10), note["child_totals"])
        self.assertEqual({key: 3 for key in FIELDS}, note["field_response_counts"])
        self.assertEqual(usage(480, 68, 210, 5), result["reconciliation"]["totals"])

    def test_observed_windows_use_response_observed_at_not_context_timestamp(self):
        result = self.enrich()["observed_mode_windows"]
        self.assertEqual((1, 1, 2), tuple(result["by_mode"][mode]["response_count"]
                                         for mode in ("spec", "plan", "ship")))
        self.assertEqual(usage(140, 14, 30, 2), result["by_mode"]["ship"]["totals"])
        self.assertEqual((1, 1), (result["by_mode"]["ship"]["root_count"], result["by_mode"]["ship"]["child_count"]))
        self.assertEqual(1, result["unallocated"]["response_count"])
        self.assertEqual(usage(100, 20, 70), result["unallocated"]["totals"])
        self.assertEqual(5, result["reconciliation"]["response_count"])
        self.assertEqual(usage(480, 68, 210, 5), result["reconciliation"]["totals"])
        self.assertTrue(result["reconciliation"]["population_equal"])

    def test_interior_boundary_goes_to_next_mode_and_exact_cutoff_is_terminal_inclusive(self):
        windows = self.enrich()["observed_mode_windows"]["windows"]
        self.assertEqual(["[start,end)", "[start,end)", "[start,end]"],
                         [window["boundary_convention"] for window in windows])
        self.assertEqual([1, 1, 2], [window["response_count"] for window in windows])
        self.assertEqual([3, 3, 2], [window["duration_seconds"] for window in windows])
        self.assertTrue(windows[-1]["partial"])

    def test_absent_init_is_unavailable_and_never_receives_before_mode_residual(self):
        result = self.enrich()["observed_mode_windows"]
        init = result["by_mode"]["init"]
        self.assertEqual("unavailable", init["status"])
        self.assertIsNone(init["duration_seconds"])
        self.assertIsNone(init["response_count"])
        self.assertEqual({key: None for key in FIELDS}, init["totals"])
        self.assertEqual(1, result["unallocated_buckets"]["before_first_mode"]["response_count"])

    def test_duplicates_deduplicate_but_conflicting_duplicates_fail_closed(self):
        source = prepared()
        source["usage"]["task_usage"]["responses"].append(deepcopy(source["usage"]["task_usage"]["responses"][0]))
        self.assertEqual(5, self.enrich(source)["reconciliation"]["response_count"])
        source["usage"]["task_usage"]["responses"][-1]["usage"] = usage(101, 20, 70)
        with self.assertRaisesRegex(ValueError, "conflicting_response_duplicate"):
            self.enrich(source)

    def test_missing_field_propagates_null_with_denominator_while_observed_zero_remains_valid(self):
        source = prepared()
        source["usage"]["task_usage"]["responses"][3]["usage"]["cached_input_tokens"] = None
        ship = self.enrich(source)["observed_mode_windows"]["by_mode"]["ship"]
        self.assertIsNone(ship["totals"]["cached_input_tokens"])
        self.assertEqual(1, ship["field_response_counts"]["cached_input_tokens"])
        self.assertEqual(2, ship["response_count"])
        self.assertEqual(0, ship["totals"]["cache_write_input_tokens"])
        self.assertEqual(140, ship["totals"]["input_tokens"])
        plan = self.enrich(source)["observed_mode_windows"]["by_mode"]["plan"]
        self.assertEqual(0, plan["child_count"])
        self.assertEqual({key: None for key in FIELDS}, plan["child_totals"])

    def test_before_gap_and_after_window_residuals_reconcile_without_synthetic_mode(self):
        events = inventory()
        events["mode_windows"] = [events["mode_windows"][0]]
        result = self.enrich(events=events)["observed_mode_windows"]
        self.assertEqual(4, result["unallocated"]["response_count"])
        self.assertEqual(3, result["unallocated_buckets"]["after_last_mode"]["response_count"])
        events = inventory()
        events["mode_windows"].pop(1)
        result = self.enrich(events=events)["observed_mode_windows"]
        self.assertEqual(1, result["unallocated_buckets"]["between_mode_windows"]["response_count"])
        self.assertEqual(5, result["reconciliation"]["response_count"])

    def test_unknown_phase_ids_or_response_starts_never_create_strict_joins(self):
        source = prepared()
        source["usage"]["task_usage"]["responses"][1].update(started_at=at(2), phase_id="spec", step_id="event-3")
        result = self.enrich(source)
        self.assertEqual("unavailable", result["strict_phase_usage"]["status"])
        self.assertTrue(all(note["direct_step_usage"] is None for note in result["notes"]))

    def test_same_record_context_keeps_observation_time_capacity_hash_and_context_only_semantics(self):
        source = prepared()
        context = {"host": "codex", "thread_id": "root", "turn_id": "root-turn",
                   "usage_timestamp": at(4), "source_line": 9, "record_sha256": "b" * 64,
                   "model_context_window": 1000, "last_input_tokens": 200, "last_total_tokens": 250,
                   "input_capacity_percent": 20, "total_capacity_percent": 25,
                   "request_usage_valid": False, "context_semantics": "context-only-counter"}
        source["usage"]["task_usage"]["context_snapshots"] = [context]
        note = self.enrich(source, checkpoints=[3])["notes"][0]
        latest = note["latest_root_context"]
        self.assertEqual((at(4), 9, "b" * 64, 1000, 200, 250, 25),
                         tuple(latest[key] for key in ("usage_timestamp", "source_line", "record_sha256",
                                                       "model_context_window", "last_input_tokens", "last_total_tokens", "total_capacity_percent")))
        self.assertFalse(latest["request_usage_valid"])
        context["total_capacity_percent"] = 20
        with self.assertRaisesRegex(ValueError, "invalid_same_record_percentage"):
            self.enrich(source)

    def test_gates_run_before_inventory_access_and_unknown_errors_are_fatal(self):
        source = prepared()
        source["configuration"]["enabled"] = False
        self.assertEqual("skipped", self.enrich(source, object())["status"])
        source = prepared()
        source.update(usage_status="unavailable", reason="source_unavailable", usage=None)
        self.assertEqual("source_unavailable", self.enrich(source, object())["reason"])
        source["reason"] = "unknown_source_error"
        with self.assertRaisesRegex(ValueError, "unrecoverable_usage_preparation"):
            self.enrich(source, object())

    def test_overlap_parent_envelopes_or_boundary_identity_mismatch_are_fatal(self):
        for change in ("overlap", "mode", "invocation", "partial", "task", "cutoff"):
            with self.subTest(change=change):
                events = inventory()
                if change == "overlap":
                    events["mode_windows"].append(deepcopy(events["mode_windows"][0]))
                    events["mode_windows"][-1]["id"] = "parent"
                elif change in ("mode", "invocation"):
                    events["events"][2]["mode" if change == "mode" else "invocation_id"] = "foreign"
                elif change == "partial":
                    events["mode_windows"][-1]["partial"] = False
                elif change == "task":
                    events["task_artifact"] = "other/TASK-other.md"
                else:
                    events["cutoff"] = at(9)
                with self.assertRaises(ValueError):
                    self.enrich(events=events)

    def test_private_transcript_fields_and_raw_snapshots_never_escape_projection(self):
        source, events = prepared(), inventory()
        source["configuration"]["path"] = "/private/PRIVATE_SENTINEL"
        source["usage"]["raw_snapshots"] = [{"prompt": "PRIVATE_SENTINEL"}]
        source["usage"]["task_usage"]["responses"][0]["tools"] = "PRIVATE_SENTINEL"
        events["events"][0]["prompt"] = "PRIVATE_SENTINEL"
        self.assertNotIn("PRIVATE_SENTINEL", json.dumps(self.enrich(source, events)))

    def test_cli_runs_from_isolated_packaged_sibling_tree_and_disabled_inputs_stay_unopened(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for name in ("enrich_timing_sequence.py", "collect_local_usage.py"):
                (root / name).write_bytes((SCRIPTS / name).read_bytes())
            (root / "prepared.json").write_text(json.dumps(prepared()))
            (root / "inventory.json").write_text(json.dumps(inventory()))
            command = ["python3", "-B", str(root / SCRIPT.name), "--prepared", str(root / "prepared.json"),
                       "--inventory", str(root / "inventory.json")]
            result = subprocess.run(command, capture_output=True, text=True)
            self.assertEqual(0, result.returncode, result.stderr)
            self.assertEqual(5, json.loads(result.stdout)["reconciliation"]["response_count"])
            source = prepared()
            source["configuration"]["enabled"] = False
            (root / "prepared.json").write_text(json.dumps(source))
            (root / "inventory.json").unlink()
            result = subprocess.run(command, capture_output=True, text=True)
            self.assertEqual(0, result.returncode, result.stderr)
            self.assertEqual("skipped", json.loads(result.stdout)["status"])

    def test_fractional_cutoff_excludes_future_usage_and_context_without_rounding(self):
        source, events = prepared(), inventory()
        cutoff = at(10.0005)
        source["usage"]["window"]["to"] = events["cutoff"] = events["events"][-1]["at"] = cutoff
        rows = source["usage"]["task_usage"]["responses"]
        rows[-1]["observed_at"] = cutoff
        rows.append(response("future", 10.0006, usage(900, 90, 100)))
        source["usage"]["task_usage"]["context_snapshots"] = [
            {"host": "codex", "thread_id": "root", "turn_id": "root-turn", "usage_timestamp": at(10.0006),
             "source_line": 3, "record_sha256": "b" * 64, "context_semantics": "latest-request-usage",
             "request_usage_valid": True, "model_context_window": 1000, "last_input_tokens": 800,
             "last_total_tokens": 900, "input_capacity_percent": 80, "total_capacity_percent": 90}]
        result = self.enrich(source, events)
        self.assertEqual(5, result["reconciliation"]["response_count"])
        self.assertEqual(2, result["observed_mode_windows"]["by_mode"]["ship"]["response_count"])
        self.assertEqual(2.0005, result["observed_mode_windows"]["by_mode"]["ship"]["duration_seconds"])
        self.assertIsNone(result["notes"][-1]["latest_root_context"])

    def test_no_windows_leaves_all_admitted_usage_unallocated_and_requested_modes_unavailable(self):
        events = inventory()
        events["mode_windows"] = []
        observed = self.enrich(events=events)["observed_mode_windows"]
        self.assertEqual([], observed["windows"])
        self.assertEqual(5, observed["unallocated_buckets"]["no_mode_window"]["response_count"])
        self.assertTrue(all(row["status"] == "unavailable" for row in observed["by_mode"].values()))

    def test_repeated_ship_windows_aggregate_once_without_parent_envelope(self):
        events = inventory()
        for event in events["events"]:
            if event["mode"] == "plan":
                event["mode"] = "ship"
        events["mode_windows"][1]["mode"] = "ship"
        ship = self.enrich(events=events)["observed_mode_windows"]["by_mode"]["ship"]
        self.assertEqual((3, 2, 5), (ship["response_count"], ship["window_count"], ship["duration_seconds"]))
        self.assertEqual(usage(340, 44, 130, 3), ship["totals"])
        self.assertTrue(ship["partial"])

    def test_unproven_population_or_foreign_root_lineage_is_fatal(self):
        for patch in ({"session_id": "foreign"}, {"root_turn_id": "foreign"},
                      {"population": "raw-root"}, {"attribution": {"kind": "unknown"}}):
            with self.subTest(patch=patch):
                source = prepared()
                source["usage"]["task_usage"]["responses"][1].update(patch)
                with self.assertRaises(ValueError):
                    self.enrich(source)

    def test_supported_missing_context_fields_stay_null_and_private_context_labels_fail_closed(self):
        source = prepared()
        row = {"host": "codex", "thread_id": "root", "turn_id": "root-turn", "usage_timestamp": at(4),
               "source_line": 3, "record_sha256": "b" * 64, "context_semantics": "context-only-counter",
               "request_usage_valid": False, "model_context_window": 1000, "last_input_tokens": 200,
               "last_total_tokens": None, "input_capacity_percent": 20, "total_capacity_percent": None}
        source["usage"]["task_usage"]["context_snapshots"] = [row]
        latest = self.enrich(source, checkpoints=[3])["notes"][0]["latest_root_context"]
        self.assertEqual(200, latest["last_input_tokens"])
        self.assertIsNone(latest["last_total_tokens"])
        self.assertIsNone(latest["total_capacity_percent"])
        row["context_semantics"] = "PRIVATE_SENTINEL"
        with self.assertRaises(ValueError):
            self.enrich(source)

    def test_canonical_phase_receipt_reuses_upstream_join_and_rejects_count_or_boundary_mismatch(self):
        source = prepared()
        row = source["usage"]["task_usage"]["responses"][1]
        row.update(started_at=at(2), phase_id="spec")
        source["usage"]["task_usage"]["by_phase"] = {"spec": row["usage"]}
        source["usage"]["coverage"]["phase_attribution"] = "requires_observed_response_start_and_complete_leaf_window"
        strict = self.enrich(source)["strict_phase_usage"]
        self.assertEqual("partial", strict["status"])
        self.assertEqual(1, strict["by_phase"]["spec"]["response_count"])
        self.assertEqual(4, strict["unattributed"]["response_count"])
        row["started_at"] = None
        with self.assertRaisesRegex(ValueError, "complete_response_boundary_required"):
            self.enrich(source)
        row["started_at"] = at(3)
        with self.assertRaises(ValueError):
            self.enrich(source)
        row["started_at"] = at(2)
        source["usage"]["task_usage"]["by_phase"]["spec"] = usage(41, 4, 10)
        with self.assertRaisesRegex(ValueError, "canonical_phase_usage_mismatch"):
            self.enrich(source)

    def test_cli_hash_receipt_bounds_and_source_preservation_fail_closed(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / "prepared.json"
            source.write_text(json.dumps(prepared()))
            events = root / "inventory.json"
            events.write_text(json.dumps(inventory()))
            baseline = root / "baseline.json"
            baseline.write_text(json.dumps({"source_sha256": "0" * 64}))
            command = ["python3", "-B", str(SCRIPT), "--prepared", str(source), "--inventory", str(events)]
            digest = hashlib.sha256(source.read_bytes()).hexdigest()
            result = subprocess.run(command + ["--baseline-summary", str(baseline)], capture_output=True, text=True)
            self.assertNotEqual(0, result.returncode)
            self.assertNotIn(str(root), result.stderr)
            result = subprocess.run(command + ["--output", str(source)], capture_output=True, text=True)
            self.assertNotEqual(0, result.returncode)
            self.assertEqual(digest, hashlib.sha256(source.read_bytes()).hexdigest())
            with events.open("wb") as handle:
                handle.truncate(64 * 1024 * 1024 + 1)
            result = subprocess.run(command, capture_output=True, text=True)
            self.assertNotEqual(0, result.returncode)


if __name__ == "__main__":
    unittest.main()
