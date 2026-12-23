#!/usr/bin/env python3
"""Project frozen, admitted local usage into cumulative sequence observations.

This test helper reads sanitized preparation evidence, never private conversations.
Checkpoint notes are repeated task subtotals, not usage assigned to the named step.
Its CLI is a hash-bound projection of this report's frozen preparation receipt,
not a replacement for the canonical private-source collector or its proof checks.
"""
import argparse
import hashlib
import importlib.util
import json
import math
from pathlib import Path


SCHEMA = "agent-task-local-sequence-enrichment/v2"
TASK = "docs/tasks/TASK-sample-sequence.md"
DEFAULT_CHECKPOINTS = (1, 10, 15, 48, 76, 153, 155)
MAX_BYTES = 64 * 1024 * 1024
CONTEXT_FIELDS = ("model_context_window", "last_input_tokens", "last_total_tokens",
                  "input_capacity_percent", "total_capacity_percent")


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def collector():
    path = Path(__file__).resolve().parents[3] / "skills/agent-task/scripts/collect_local_usage.py"
    spec = importlib.util.spec_from_file_location("sequence_local_usage", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def gate(prepared):
    require(isinstance(prepared, dict) and
            prepared.get("schema") == "agent-task-local-timing-preparation/v1", "invalid_preparation")
    config = prepared.get("configuration", {})
    require(isinstance(config, dict) and type(config.get("enabled")) is bool, "invalid_configuration_gate")
    if not config["enabled"]:
        return "timing_analysis_disabled"
    views = config.get("effective_views", {})
    require(isinstance(views, dict) and type(views.get("sequence")) is bool, "invalid_configuration_gate")
    if not views["sequence"]:
        return "sequence_view_disabled"
    require(type(config.get("collect_usage")) is bool, "invalid_configuration_gate")
    if not config["collect_usage"]:
        return "usage_collection_disabled"
    require(config.get("usage_source") == "local" and config.get("telemetry_required") is False,
            "local_usage_source_required")
    return None


def context_row(row, local):
    result = {key: row.get(key) for key in
              ("host", "thread_id", "turn_id", "usage_timestamp", "source_line", "record_sha256",
               "context_semantics", "request_usage_valid", *CONTEXT_FIELDS)}
    for field in CONTEXT_FIELDS[:3]:
        result[field] = local.count(result[field])
    window = result["model_context_window"]
    require(window is None or window > 0, "invalid_context_capacity")
    for field, numerator in (("input_capacity_percent", "last_input_tokens"),
                             ("total_capacity_percent", "last_total_tokens")):
        value = result[field]
        if value is not None:
            require(type(value) in (int, float) and math.isfinite(value) and window is not None
                    and result[numerator] is not None
                    and abs(value - result[numerator] * 100 / window) <= 1e-9,
                    "invalid_same_record_percentage")
    result["context_unavailable"] = {key: "field_unavailable_in_observed_context"
                                     for key in CONTEXT_FIELDS if result[key] is None}
    return result


def enrich(prepared, inventory, checkpoints=DEFAULT_CHECKPOINTS):
    result = {"schema": SCHEMA, "task_artifact": TASK, "status": "skipped", "reason": None, "notes": []}
    reason = gate(prepared)
    if reason:
        result["reason"] = reason
        return result
    if prepared.get("usage_status") != "available":
        allowed = {"binding_manifest_unavailable", "task_artifact_unavailable", "source_root_unavailable",
                   "selected_source_unavailable", "source_unavailable", "no_attributed_local_usage"}
        require(prepared.get("usage_status") == "unavailable" and prepared.get("reason") in allowed,
                "unrecoverable_usage_preparation")
        result.update(status="unavailable", reason=prepared["reason"])
        return result
    require(prepared.get("status") == "ready" and prepared.get("task_artifact") == TASK,
            "task_preparation_identity_mismatch")
    usage = prepared.get("usage")
    require(isinstance(usage, dict) and usage.get("schema") == "agent-task-local-usage/v1"
            and usage.get("task_artifact") == TASK, "invalid_local_usage")
    require(isinstance(inventory, dict) and isinstance(inventory.get("events"), list), "invalid_inventory")
    require(inventory.get("schema", "agent-task-own-timing-inventory/v1") ==
            "agent-task-own-timing-inventory/v1" and inventory.get("task_artifact", TASK) == TASK,
            "inventory_identity_mismatch")
    local = collector()
    window = usage.get("window", {})
    start, end = local.instant(window.get("from")), local.instant(window.get("to"))
    require(start < end and end == local.instant(inventory.get("cutoff")), "frozen_cutoff_mismatch")
    require(not usage.get("coverage", {}).get("counter_issues") and
            not usage.get("coverage", {}).get("source_gaps"), "incomplete_frozen_source_coverage")
    population = usage.get("task_usage", {})
    require(isinstance(population.get("responses"), list), "invalid_response_population")
    rows = {}
    for source in population["responses"]:
        require(isinstance(source, dict), "invalid_response_record")
        key = tuple(local.identifier(source.get(k)) for k in ("host", "thread_id", "turn_id", "response_id"))
        require(source.get("population") in ("task-root", "task-child"), "unproven_response_population")
        proof = source.get("attribution", {})
        require(isinstance(proof, dict) and proof.get("kind") in
                ("task_command", "artifact_link", "parent_child"), "unproven_response_attribution")
        row = {**source, "usage": local.usage(source.get("usage"))}
        local.identifier(row.get("session_id")); local.identifier(row.get("root_turn_id"))
        observed = local.instant(row.get("observed_at"))
        if not start <= observed <= end:
            continue
        if key in rows:
            require(rows[key] == row, "conflicting_response_duplicate")
        rows[key] = row
    rows = sorted(rows.values(), key=lambda r: (local.instant(r["observed_at"]),
                                               r["host"], r["thread_id"], r["response_id"]))
    roots = {(r["thread_id"], r["turn_id"]) for r in rows if r["population"] == "task-root"}
    require(len(roots) == 1, "exact_root_turn_required")
    root_thread, root_turn = next(iter(roots))
    for row in rows:
        require((row["session_id"], row["root_turn_id"]) == (root_thread, root_turn),
                "foreign_response_lineage")
        is_root = row["population"] == "task-root"
        require((row["thread_id"] == root_thread) == is_root and
                (not is_root or row["turn_id"] == root_turn), "foreign_response_lineage")
        require((row["attribution"]["kind"] == "parent_child") != is_root,
                "unproven_response_attribution")
    contexts = []
    for source in population.get("context_snapshots", []):
        require(isinstance(source, dict), "invalid_context_record")
        if (source.get("thread_id"), source.get("turn_id")) != (root_thread, root_turn):
            continue
        at = local.instant(source.get("usage_timestamp"))
        if start <= at <= end:
            contexts.append(context_row(source, local))
    contexts.sort(key=lambda r: (local.instant(r["usage_timestamp"]), r.get("source_line") or 0,
                                r.get("record_sha256") or ""))
    events = {}
    for event in inventory["events"]:
        require(isinstance(event, dict) and type(event.get("checkpoint")) is int
                and event["checkpoint"] > 0, "invalid_checkpoint")
        require(event["checkpoint"] not in events, "duplicate_checkpoint")
        local.identifier(event.get("id")); local.instant(event.get("at"))
        events[event["checkpoint"]] = event
    require(isinstance(checkpoints, (list, tuple)) and checkpoints
            and all(type(n) is int and n > 0 for n in checkpoints)
            and len(set(checkpoints)) == len(checkpoints), "invalid_checkpoint_selection")
    require(all(n in events for n in checkpoints), "selected_checkpoint_unavailable")
    selected = sorted((events[n] for n in checkpoints), key=lambda e: (local.instant(e["at"]), e["checkpoint"]))
    notes, skipped, last = [], [], None
    for event in selected:
        at = local.instant(event["at"])
        require(start <= at <= end, "checkpoint_outside_frozen_window")
        identity = {key: event[key] for key in ("checkpoint", "id", "at")}
        if at == last:
            skipped.append({**identity, "reason": "same_instant_as_prior_selected_checkpoint"})
            continue
        last = at
        observed = [r for r in rows if local.instant(r["observed_at"]) <= at]
        root_rows = [r for r in observed if r["population"] == "task-root"]
        child_rows = [r for r in observed if r["population"] == "task-child"]
        latest = [r for r in contexts if local.instant(r["usage_timestamp"]) <= at]
        notes.append({**identity, "semantics": "cumulative-admitted-task-usage-through-checkpoint",
                      "response_count": len(observed), "root_count": len(root_rows), "child_count": len(child_rows),
                      "totals": local.totals(observed), "root_totals": local.totals(root_rows),
                      "child_totals": local.totals(child_rows),
                      "field_response_counts": {k: sum(r["usage"][k] is not None for r in observed) for k in local.FIELDS},
                      "latest_root_context": latest[-1] if latest else None,
                      "context_unavailable": None if latest else "no_admitted_root_context_observed_through_checkpoint",
                      "direct_step_usage": None,
                      "direct_step_reason": "direct_step_usage_unavailable_without_verified_checkpoint_join"})
    result.update(status="enriched", window=dict(window), cutoff=inventory["cutoff"], notes=notes,
                  skipped_same_instant_checkpoints=skipped,
                  coverage={"response_count": len(rows),
                            "start_count": sum(r.get("started_at") is not None for r in rows),
                            "phase_id_count": sum(r.get("phase_id") is not None for r in rows),
                            "step_id_count": sum(r.get("step_id") is not None for r in rows)},
                  reconciliation={"response_count": len(rows), "totals": local.totals(rows),
                                  "root_totals": local.totals([r for r in rows if r["population"] == "task-root"]),
                                  "child_totals": local.totals([r for r in rows if r["population"] == "task-child"]),
                                  "observed_context_count": len(population.get("context_snapshots", []))})
    return result


def load(path):
    require(not path.is_symlink() and path.is_file(), "metadata_input_unavailable")
    require(path.stat().st_size <= MAX_BYTES, "metadata_input_too_large")
    raw = path.read_bytes()
    require(len(raw) <= MAX_BYTES, "metadata_input_too_large")
    return json.loads(raw), hashlib.sha256(raw).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--prepared", type=Path, required=True)
    parser.add_argument("--inventory", type=Path, required=True)
    parser.add_argument("--baseline-summary", type=Path, required=True)
    parser.add_argument("--checkpoint", type=int, action="append")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    try:
        prepared, source_hash = load(args.prepared)
        reason = gate(prepared)
        if reason or prepared.get("usage_status") != "available":
            result = enrich(prepared, None, args.checkpoint or DEFAULT_CHECKPOINTS)
        else:
            baseline, baseline_hash = load(args.baseline_summary)
            require(baseline.get("source_sha256") == source_hash, "frozen_preparation_hash_mismatch")
            inventory, inventory_hash = load(args.inventory)
            result = enrich(prepared, inventory, args.checkpoint or DEFAULT_CHECKPOINTS)
            for key in ("response_count", "totals", "root_totals", "child_totals"):
                require(key in baseline and baseline[key] == result["reconciliation"][key], "baseline_population_mismatch")
            if "observed_context_count" in baseline:
                require(baseline["observed_context_count"] == result["reconciliation"]["observed_context_count"],
                        "baseline_context_population_mismatch")
            if "window" in baseline:
                require(baseline["window"] == result["window"], "baseline_window_mismatch")
            result["provenance"] = {"prepared_sha256": source_hash, "inventory_sha256": inventory_hash,
                                    "baseline_summary_sha256": baseline_hash}
        output = json.dumps(result, sort_keys=True, indent=2, allow_nan=False) + "\n"
        if args.output:
            require(not args.output.is_symlink(), "unsafe_output_path")
            args.output.write_text(output, encoding="utf-8")
        else:
            print(output, end="")
        return 0
    except (OSError, ValueError, TypeError, KeyError):
        print("Local sequence enrichment failed: invalid or unavailable frozen metadata")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
