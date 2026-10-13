#!/usr/bin/env python3
"""Project prepared local usage into cumulative notes and observed mode windows.

Consumes metadata only. Observed windows are timestamp partitions, never proof of
phase work. Canonical phase attribution remains the local collector's decision.
"""
import argparse
import hashlib
import importlib.util
import json
import math
import sys
from pathlib import Path


SCHEMA = "agent-task-timing-sequence-enrichment/v1"
INVENTORY_SCHEMA = "agent-task-timing-sequence-inventory/v1"
MAX_BYTES = 64 * 1024 * 1024
MAX_ITEMS = 1000
CONTEXT_FIELDS = ("model_context_window", "last_input_tokens", "last_total_tokens",
                  "input_capacity_percent", "total_capacity_percent")
UNAVAILABLE = {"binding_manifest_unavailable", "task_artifact_unavailable", "source_root_unavailable",
               "selected_source_unavailable", "source_unavailable", "no_attributed_local_usage"}


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def collector():
    path = Path(__file__).resolve().with_name("collect_local_usage.py")
    spec = importlib.util.spec_from_file_location("timing_sequence_local_usage", path)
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
    if prepared.get("usage_status") != "available":
        require(prepared.get("usage_status") == "unavailable" and prepared.get("reason") in UNAVAILABLE,
                "unrecoverable_usage_preparation")
        return prepared["reason"]
    return None


def population(rows, local):
    root = [row for row in rows if row["population"] == "task-root"]
    child = [row for row in rows if row["population"] == "task-child"]
    counts = lambda selected: {key: sum(row["usage"][key] is not None for row in selected) for key in local.FIELDS}
    totals = local.totals(rows)
    return {"response_count": len(rows), "root_count": len(root), "child_count": len(child),
            "totals": totals, "root_totals": local.totals(root), "child_totals": local.totals(child),
            "field_response_counts": counts(rows), "root_field_response_counts": counts(root),
            "child_field_response_counts": counts(child),
            "usage_unavailable": {key: "no_observed_responses" if not rows else "field_missing_in_population"
                                  for key in local.FIELDS if totals[key] is None}}


def response_rows(source, start, end, local):
    require(isinstance(source, list) and len(source) <= local.MAX_ROWS, "invalid_response_population")
    rows = {}
    metadata = ("host", "thread_id", "turn_id", "response_id", "session_id", "root_turn_id",
                "observed_at", "started_at", "phase_id", "step_id", "population", "record_sha256", "source_line")
    for item in source:
        require(isinstance(item, dict), "invalid_response_record")
        row = {key: item.get(key) for key in metadata}
        key = tuple(local.identifier(row[k]) for k in ("host", "thread_id", "turn_id", "response_id"))
        require(row["host"] in local.HOSTS and row["population"] in ("task-root", "task-child"),
                "unproven_response_population")
        proof = item.get("attribution", {})
        require(isinstance(proof, dict) and proof.get("kind") in
                ("task_command", "artifact_link", "parent_child"), "unproven_response_attribution")
        row["attribution_kind"] = proof["kind"]
        local.identifier(row["session_id"]); local.identifier(row["root_turn_id"])
        row["usage"] = local.usage(item.get("usage"))
        observed = local.instant(row["observed_at"])
        if not start <= observed <= end:
            continue
        if key in rows:
            require(rows[key] == row, "conflicting_response_duplicate")
        rows[key] = row
    rows = sorted(rows.values(), key=lambda row: (local.instant(row["observed_at"]),
                                                 row["host"], row["thread_id"], row["response_id"]))
    roots = {(row["host"], row["thread_id"], row["turn_id"])
             for row in rows if row["population"] == "task-root"}
    require(roots, "exact_root_turn_required")
    for row in rows:
        root = (row["host"], row["session_id"], row["root_turn_id"])
        require(root in roots, "foreign_response_lineage")
        is_root = row["population"] == "task-root"
        require((row["thread_id"] == row["session_id"]) == is_root and
                (not is_root or row["turn_id"] == row["root_turn_id"]), "foreign_response_lineage")
        require((row["attribution_kind"] == "parent_child") != is_root and
                (is_root or row["host"] == "codex"), "unproven_response_attribution")
    return rows, roots


def context_row(row, local):
    result = {key: row.get(key) for key in
              ("host", "thread_id", "turn_id", "usage_timestamp", "source_line", "record_sha256",
               "context_semantics", "request_usage_valid", *CONTEXT_FIELDS)}
    require(type(result["source_line"]) is int and result["source_line"] > 0
            and isinstance(result["record_sha256"], str) and len(result["record_sha256"]) == 64
            and all(character in "0123456789abcdef" for character in result["record_sha256"]),
            "invalid_context_provenance")
    require(type(result["request_usage_valid"]) is bool and result["context_semantics"] in
            ("latest-request-usage", "context-only-counter", "context-only-snapshot", "unavailable"),
            "invalid_context_semantics")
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


def inventory_events(inventory, task, end, local):
    require(isinstance(inventory, dict) and inventory.get("schema") == INVENTORY_SCHEMA
            and inventory.get("task_artifact") == task, "inventory_identity_mismatch")
    require(local.instant(inventory.get("cutoff")) == end, "frozen_cutoff_mismatch")
    sources = inventory.get("events")
    require(isinstance(sources, list) and len(sources) <= MAX_ITEMS, "invalid_inventory")
    events, identities = {}, set()
    for source in sources:
        require(isinstance(source, dict) and type(source.get("checkpoint")) is int
                and source["checkpoint"] > 0, "invalid_checkpoint")
        number = source["checkpoint"]
        identity = local.identifier(source.get("id"))
        require(number not in events and identity not in identities, "duplicate_checkpoint")
        local.instant(source.get("at"))
        events[number] = {key: source.get(key) for key in
                          ("checkpoint", "id", "at", "kind", "mode", "invocation_id")}
        identities.add(identity)
    return events


def checkpoint_notes(rows, roots, snapshots, events, checkpoints, start, end, local):
    require(isinstance(snapshots, list) and len(snapshots) <= local.MAX_ROWS, "invalid_context_population")
    contexts = {}
    for source in snapshots:
        require(isinstance(source, dict), "invalid_context_record")
        if (source.get("host"), source.get("thread_id"), source.get("turn_id")) not in roots:
            continue
        at = local.instant(source.get("usage_timestamp"))
        if start <= at <= end:
            row = context_row(source, local)
            key = (row["host"], row["thread_id"], row["turn_id"], row["usage_timestamp"], row["record_sha256"])
            require(key not in contexts or contexts[key] == row, "conflicting_context_duplicate")
            contexts[key] = row
    contexts = sorted(contexts.values(), key=lambda row: (local.instant(row["usage_timestamp"]),
                                                         row.get("source_line") or 0, row.get("record_sha256") or ""))
    if checkpoints is None:
        checkpoints = list(events)
    require(isinstance(checkpoints, (list, tuple)) and len(checkpoints) <= MAX_ITEMS
            and all(type(number) is int and number > 0 for number in checkpoints)
            and len(set(checkpoints)) == len(checkpoints), "invalid_checkpoint_selection")
    require(all(number in events for number in checkpoints), "selected_checkpoint_unavailable")
    selected = sorted((events[number] for number in checkpoints),
                      key=lambda event: (local.instant(event["at"]), event["checkpoint"]))
    notes, skipped, last = [], [], None
    for event in selected:
        at = local.instant(event["at"])
        require(start <= at <= end, "checkpoint_outside_frozen_window")
        identity = {key: event[key] for key in ("checkpoint", "id", "at")}
        if at == last:
            skipped.append({**identity, "reason": "same_instant_as_prior_selected_checkpoint"})
            continue
        last = at
        observed = [row for row in rows if local.instant(row["observed_at"]) <= at]
        latest = {}
        for row in contexts:
            if local.instant(row["usage_timestamp"]) <= at:
                latest[(row["host"], row["thread_id"], row["turn_id"])] = row
        latest_rows = [latest[key] for key in sorted(latest)]
        notes.append({**identity, **population(observed, local),
                      "semantics": "cumulative-admitted-task-usage-through-checkpoint",
                      "latest_root_context": latest_rows[0] if len(roots) == 1 and latest_rows else None,
                      "latest_root_contexts": latest_rows,
                      "context_unavailable": ("multiple_roots_use_latest_root_contexts" if len(roots) > 1
                                              else None if latest_rows else "no_admitted_root_context_observed_through_checkpoint"),
                      "direct_step_usage": None,
                      "direct_step_reason": "direct_step_usage_unavailable_without_verified_checkpoint_join"})
    return notes, skipped


def mode_windows(inventory, events, start, end, local):
    sources = inventory.get("mode_windows", [])
    require(isinstance(sources, list) and len(sources) <= MAX_ITEMS, "invalid_mode_windows")
    windows, identities = [], set()
    for source in sources:
        require(isinstance(source, dict) and type(source.get("partial")) is bool, "invalid_mode_window")
        identity, mode = local.identifier(source.get("id")), local.identifier(source.get("mode"))
        require(identity not in identities, "duplicate_mode_window")
        identities.add(identity)
        numbers = (source.get("start_checkpoint"), source.get("end_checkpoint"))
        require(all(type(number) is int and number in events for number in numbers), "mode_endpoint_unavailable")
        first, last = (events[number] for number in numbers)
        invocation = local.identifier(first.get("invocation_id"))
        require(first.get("mode") == last.get("mode") == mode
                and last.get("invocation_id") == invocation, "mode_boundary_identity_mismatch")
        end_kind = ("mode_handoff", "analysis_cutoff") if source["partial"] else ("mode_ended",)
        require(first.get("kind") == "mode_started" and last.get("kind") in end_kind,
                "mode_boundary_kind_mismatch")
        left, right = local.instant(first["at"]), local.instant(last["at"])
        require(start <= left < right <= end, "mode_window_outside_source_window")
        windows.append({"id": identity, "mode": mode, "from": first["at"], "to": last["at"],
                        "partial": source["partial"], "duration_seconds": (right - left).total_seconds(),
                        "boundary_convention": "[start,end]" if right == end else "[start,end)",
                        "start_checkpoint": first["checkpoint"], "end_checkpoint": last["checkpoint"],
                        "start_event_id": first["id"], "end_event_id": last["id"]})
    windows.sort(key=lambda window: (local.instant(window["from"]), window["id"]))
    for first, last in zip(windows, windows[1:]):
        require(local.instant(first["to"]) <= local.instant(last["from"]), "overlapping_mode_windows")
    return windows


def observed_windows(rows, windows, requested, end, local):
    require(isinstance(requested, list) and len(requested) <= MAX_ITEMS
            and len(set(local.identifier(mode) for mode in requested)) == len(requested), "invalid_requested_modes")
    members = [[] for _ in windows]
    residual = {key: [] for key in ("before_first_mode", "between_mode_windows", "after_last_mode", "no_mode_window")}
    for row in rows:
        at = local.instant(row["observed_at"])
        match = None
        for number, window in enumerate(windows):
            right = local.instant(window["to"])
            if local.instant(window["from"]) <= at and (at < right or at == right == end):
                require(match is None, "ambiguous_observed_window")
                match = number
        if match is not None:
            members[match].append(row)
        else:
            key = ("no_mode_window" if not windows else "before_first_mode" if at < local.instant(windows[0]["from"])
                   else "after_last_mode" if at >= local.instant(windows[-1]["to"]) else "between_mode_windows")
            residual[key].append(row)
    by_mode = {}
    for mode in dict.fromkeys(requested + [window["mode"] for window in windows]):
        pairs = [(window, member) for window, member in zip(windows, members) if window["mode"] == mode]
        selected = [row for _, member in pairs for row in member]
        by_mode[mode] = {**population(selected, local),
                         "status": "available" if selected else "unavailable",
                         "reason": None if selected else "no_observed_responses_in_mode_window" if pairs else "mode_window_unavailable",
                         "duration_seconds": sum(window["duration_seconds"] for window, _ in pairs) if pairs else None,
                         "partial": any(window["partial"] for window, _ in pairs) if pairs else None,
                         "window_count": len(pairs)}
        if not pairs:
            for key in ("response_count", "root_count", "child_count"):
                by_mode[mode][key] = None
    unallocated = [row for selected in residual.values() for row in selected]
    partition = [row for selected in members for row in selected] + unallocated
    identity = lambda row: (row["host"], row["thread_id"], row["turn_id"], row["response_id"])
    require(len(partition) == len(rows) and {identity(row) for row in partition} == {identity(row) for row in rows},
            "observed_population_mismatch")
    require(local.totals(partition) == local.totals(rows), "observed_usage_mismatch")
    return {"semantics": "admitted-response-usage-observed-during-mode-window-not-phase-attribution",
            "timestamp_field": "observed_at",
            "boundary_convention": "interior [start,end); terminal window ending source cutoff [start,end]",
            "windows": [{**window, **population(member, local)} for window, member in zip(windows, members)],
            "by_mode": by_mode, "unallocated": population(unallocated, local),
            "unallocated_buckets": {key: population(selected, local) for key, selected in residual.items()},
            "reconciliation": {**population(partition, local), "population_equal": True, "totals_equal": True}}


def strict_phases(rows, source, coverage, local):
    """Read canonical collector joins; never construct a join from observations."""
    canonical = source.get("by_phase", {})
    require(isinstance(canonical, dict) and len(canonical) <= MAX_ITEMS, "invalid_canonical_phase_usage")
    phases, admitted = {}, []
    for identity, metrics in canonical.items():
        local.identifier(identity)
        selected = [row for row in rows if row["phase_id"] == identity]
        require(local.usage(metrics) == local.totals(selected), "canonical_phase_usage_mismatch")
        if selected:
            require(coverage.get("phase_attribution") == "requires_observed_response_start_and_complete_leaf_window",
                    "canonical_phase_proof_required")
            require(all(row["started_at"] is not None and
                        local.instant(row["started_at"]) <= local.instant(row["observed_at"])
                        for row in selected), "complete_response_boundary_required")
        admitted.extend(selected)
        phases[identity] = population(selected, local)
    status = "available" if len(admitted) == len(rows) else "partial" if admitted else "unavailable"
    admitted_ids = {(row["host"], row["thread_id"], row["turn_id"], row["response_id"]) for row in admitted}
    return {"status": status, "semantics": "canonical-local-collector-phase-attribution",
            "reason": None if status == "available" else "some_responses_lack_canonical_phase_join" if admitted
            else "phase_usage_unavailable_without_observed_response_start_and_verified_complete_leaf_window",
            "by_phase": phases, "unattributed": population(
                [row for row in rows if (row["host"], row["thread_id"], row["turn_id"], row["response_id"]) not in admitted_ids], local)}


def enrich(prepared, inventory, checkpoints=None):
    """Pure metadata projection; callers must use the canonical local preparation."""
    reason = gate(prepared)
    result = {"schema": SCHEMA, "task_artifact": prepared.get("task_artifact"),
              "status": "skipped", "reason": reason, "notes": []}
    if reason:
        if prepared.get("usage_status") == "unavailable" and reason in UNAVAILABLE:
            result["status"] = "unavailable"
        return result
    task = prepared.get("task_artifact")
    require(prepared.get("status") == "ready" and isinstance(task, str) and task,
            "task_preparation_identity_mismatch")
    usage = prepared.get("usage")
    require(isinstance(usage, dict) and usage.get("schema") == "agent-task-local-usage/v1"
            and usage.get("task_artifact") == task, "invalid_local_usage")
    local = collector()
    window = usage.get("window", {})
    start, end = local.instant(window.get("from")), local.instant(window.get("to"))
    require(start < end, "invalid_workflow_window")
    coverage = usage.get("coverage", {})
    require(isinstance(coverage, dict) and not coverage.get("counter_issues")
            and not coverage.get("source_gaps"), "incomplete_source_coverage")
    source = usage.get("task_usage", {})
    require(isinstance(source, dict), "invalid_response_population")
    rows, roots = response_rows(source.get("responses"), start, end, local)
    events = inventory_events(inventory, task, end, local)
    notes, skipped = checkpoint_notes(rows, roots, source.get("context_snapshots", []), events,
                                      checkpoints, start, end, local)
    windows = mode_windows(inventory, events, start, end, local)
    result.update(status="enriched", window={"from": window["from"], "to": window["to"]},
                  cutoff=inventory["cutoff"], notes=notes, skipped_same_instant_checkpoints=skipped,
                  observed_mode_windows=observed_windows(rows, windows, inventory.get("requested_modes", []), end, local),
                  strict_phase_usage=strict_phases(rows, source, coverage, local),
                  reconciliation=population(rows, local),
                  coverage={"response_count": len(rows),
                            "start_count": sum(row["started_at"] is not None for row in rows),
                            "phase_id_count": sum(row["phase_id"] is not None for row in rows),
                            "step_id_count": sum(row["step_id"] is not None for row in rows)})
    return result


def load(path):
    require(not path.is_symlink() and path.is_file(), "metadata_input_unavailable")
    require(path.stat().st_size <= MAX_BYTES, "metadata_input_too_large")
    with path.open("rb") as handle:
        raw = handle.read(MAX_BYTES + 1)
    require(len(raw) <= MAX_BYTES, "metadata_input_too_large")
    return json.loads(raw), hashlib.sha256(raw).hexdigest()


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--prepared", type=Path, required=True)
    parser.add_argument("--inventory", type=Path, required=True)
    parser.add_argument("--checkpoint", type=int, action="append")
    parser.add_argument("--baseline-summary", type=Path)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args(argv)
    try:
        prepared, prepared_hash = load(args.prepared)
        if gate(prepared):
            result = enrich(prepared, None, args.checkpoint)
        else:
            inventory, inventory_hash = load(args.inventory)
            result = enrich(prepared, inventory, args.checkpoint)
            result["provenance"] = {"prepared_sha256": prepared_hash, "inventory_sha256": inventory_hash}
            if args.baseline_summary:
                baseline, baseline_hash = load(args.baseline_summary)
                require(baseline.get("source_sha256") == prepared_hash, "preparation_hash_mismatch")
                for key in ("response_count", "totals", "root_totals", "child_totals"):
                    require(baseline.get(key) == result["reconciliation"][key], "baseline_population_mismatch")
                result["provenance"]["baseline_summary_sha256"] = baseline_hash
        output = json.dumps(result, sort_keys=True, indent=2, allow_nan=False) + "\n"
        require(len(output.encode("utf-8")) <= MAX_BYTES, "metadata_output_too_large")
        if args.output:
            require(not any(path.is_symlink() for path in (args.output, *args.output.parents)), "unsafe_output_path")
            for source in (args.prepared, args.inventory, args.baseline_summary):
                if source:
                    require(args.output.resolve() != source.resolve() and
                            not (args.output.exists() and source.exists() and args.output.samefile(source)),
                            "output_conflicts_with_source")
            args.output.write_text(output, encoding="utf-8")
        else:
            print(output, end="")
        return 0
    except (OSError, UnicodeError, ValueError, TypeError, KeyError):
        print("Local timing sequence enrichment failed; invalid, unavailable or conflicting metadata.", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
