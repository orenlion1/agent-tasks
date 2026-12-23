#!/usr/bin/env python3
"""Read-only local usage attribution contracts, using synthetic host exports."""

import copy
from datetime import datetime, timedelta, timezone
import hashlib
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "collect_local_usage.py"
TASK = "docs/tasks/TASK-example.md"
ROOT = "01a10000-0000-7000-8000-a00000000001"
TURN = "01a10000-0000-7000-8000-a00000000002"
CHILD = "01a10000-0000-7000-8000-a00000000003"
CHILD_TURN = "01a10000-0000-7000-8000-a00000000004"
OTHER = "01a10000-0000-7000-8000-a00000000005"
OTHER_TURN = "01a10000-0000-7000-8000-a00000000006"
PROMPT = "01a10000-0000-7000-8000-a00000000007"


def at(seconds):
    return (datetime(2026, 1, 1, tzinfo=timezone.utc) + timedelta(seconds=seconds)).isoformat().replace("+00:00", "Z")


def digest(record):
    return hashlib.sha256(json.dumps(record, sort_keys=True, separators=(",", ":")).encode("utf-8")).hexdigest()


def usage(input_tokens=100, cached_input_tokens=80, output_tokens=10, **extra):
    return {
        "input_tokens": input_tokens,
        "cached_input_tokens": cached_input_tokens,
        "cache_write_input_tokens": 0,
        "output_tokens": output_tokens,
        "reasoning_output_tokens": 0,
        "total_tokens": input_tokens + output_tokens,
        **extra,
    }


def meta(thread=ROOT, parent=None):
    payload = {"id": thread, "cwd": "/private/synthetic-project"}
    if parent is not None:
        payload["parent_thread_id"] = parent
    return {"timestamp": at(0), "type": "session_meta", "payload": payload}


def started(thread=ROOT, turn=TURN, root_turn=None, parent_turn=None, seconds=1):
    payload = {"type": "task_started", "thread_id": thread, "turn_id": turn, "root_turn_id": root_turn or turn}
    if parent_turn is not None:
        payload["parent_turn_id"] = parent_turn
    return {"timestamp": at(seconds), "type": "event_msg", "payload": payload}


def user(text=None, seconds=2):
    return {
        "timestamp": at(seconds),
        "type": "response_item",
        "payload": {"type": "message", "role": "user", "content": [{"type": "input_text", "text": text or f"{TASK} build-all"}]},
    }


def context(turn=TURN, seconds=3):
    return {"timestamp": at(seconds), "type": "turn_context", "payload": {"turn_id": turn, "model": "codex-fixture"}}


def native(response="response-1", values=None, thread=ROOT, turn=TURN, root_turn=None, seconds=4, cumulative=None):
    values = values or usage()
    return {
        "timestamp": at(seconds),
        "type": "token_usage_record",
        "payload": {
            "thread_id": thread,
            "session_id": ROOT if thread == CHILD else thread,
            "turn_id": turn,
            "root_turn_id": root_turn or turn,
            "response_id": response,
            "usage": values,
            "turn_token_usage": cumulative or values,
            "thread_token_usage": cumulative or values,
        },
    }


def token_count(total, last=None, window=None, seconds=4):
    info = {"total_token_usage": total}
    if last is not None:
        info["last_token_usage"] = last
    if window is not None:
        info["model_context_window"] = window
    return {"timestamp": at(seconds), "type": "event_msg", "payload": {"type": "token_count", "info": info}}


class CollectLocalUsageTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        spec = importlib.util.spec_from_file_location("collect_local_usage", SCRIPT)
        cls.collector = importlib.util.module_from_spec(spec)
        sys.modules[spec.name] = cls.collector
        spec.loader.exec_module(cls.collector)

    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.directory = Path(temporary.name)
        self.codex = self.directory / "codex"
        self.claude = self.directory / "claude"
        self.runtime = self.directory / "runtime-evidence"
        self.codex.mkdir()
        self.claude.mkdir()
        self.runtime.mkdir()

    def export(self, records, name="root.jsonl", host="codex"):
        destination = (self.codex if host == "codex" else self.claude) / name
        destination.write_text("".join(json.dumps(record) + "\n" for record in records), encoding="utf-8")
        return destination

    def manifest(self, proof_record=None, source_line=3, host="codex", thread=ROOT, turn=TURN):
        proof_record = proof_record or user()
        return {
            "schema": "agent-task-local-usage-bindings/v1",
            "task_artifact": TASK,
            "window": {"from": at(0), "to": at(100)},
            "bindings": [{"host": host, "thread_id": thread, "turn_id": turn,
                          "proof": {"kind": "task_command", "source_line": source_line, "sha256": digest(proof_record)}}],
            "snapshots": [],
        }

    def collect(self, manifest=None):
        return self.collector.collect(manifest or self.manifest(), codex_roots=(self.codex,),
                                      claude_roots=(self.claude,),
                                      claude_runtime_roots=(self.runtime,))

    def root_records(self, values=None):
        return [meta(), started(), user(), context(), native(values=values)]

    def test_parent_and_positive_child_usage_are_additive_and_separate(self):
        self.export(self.root_records())
        self.export([
            meta(CHILD, ROOT),
            started(CHILD, CHILD_TURN, TURN, TURN),
            context(CHILD_TURN),
            native("child-response", usage(20, 10, 5), CHILD, CHILD_TURN, TURN),
        ], "child.jsonl")

        result = self.collect()

        self.assertEqual(result["schema"], "agent-task-local-usage/v1")
        self.assertEqual(result["task_usage"]["root_totals"]["total_tokens"], 110)
        self.assertEqual(result["task_usage"]["child_totals"]["total_tokens"], 25)
        self.assertEqual(result["task_usage"]["totals"], usage(120, 90, 15))
        self.assertEqual(len(result["task_usage"]["responses"]), 2)

    def test_concurrent_cwd_and_later_unbound_root_turn_do_not_change_totals(self):
        records = self.root_records()
        records.extend([
            started(ROOT, OTHER_TURN, seconds=10), user("Change the terminal prompt", seconds=11),
            context(OTHER_TURN, seconds=12), native("later", usage(900_000, 800_000, 10_000), ROOT, OTHER_TURN, seconds=13),
        ])
        records[-1]["payload"]["thread_token_usage"] = usage(900_100, 800_080, 10_010)
        self.export(records)
        self.export([meta(OTHER), started(OTHER, OTHER_TURN), user("Unrelated shell work"),
                     context(OTHER_TURN), native("unrelated", usage(900_000, 800_000, 10_000), OTHER, OTHER_TURN)], "unrelated.jsonl")

        result = self.collect()

        self.assertEqual(result["task_usage"]["totals"]["total_tokens"], 110)
        self.assertEqual(len(result["task_usage"]["responses"]), 1)
        self.assertTrue(result["exclusions"])

    def test_child_inherited_records_and_later_reused_child_turn_are_excluded(self):
        self.export(self.root_records())
        inherited = native("inherited-parent", usage(900_000, 800_000, 10_000), ROOT, TURN)
        child_records = [
            meta(CHILD, ROOT), inherited,
            started(CHILD, CHILD_TURN, TURN, TURN), context(CHILD_TURN),
            native("child-response", usage(20, 10, 5), CHILD, CHILD_TURN, TURN),
            started(CHILD, OTHER_TURN, OTHER_TURN, OTHER_TURN, seconds=10), context(OTHER_TURN, seconds=11),
            native("reused-child", usage(900_000, 800_000, 10_000), CHILD, OTHER_TURN, OTHER_TURN, seconds=12),
        ]
        child_records[-1]["payload"]["thread_token_usage"] = usage(900_020, 800_010, 10_005)
        self.export(child_records, "child.jsonl")

        result = self.collect()

        self.assertEqual(result["task_usage"]["totals"]["total_tokens"], 135)
        self.assertEqual(result["task_usage"]["child_totals"]["total_tokens"], 25)

    def test_identical_resumed_metadata_and_response_exports_are_deduplicated(self):
        records = self.root_records()
        self.export(records + [meta()], "root.jsonl")
        self.export(records, "resumed-export.jsonl")

        result = self.collect()

        self.assertEqual(result["task_usage"]["totals"]["total_tokens"], 110)
        self.assertEqual(len(result["task_usage"]["responses"]), 1)

    def test_forked_child_parent_metadata_is_inherited_not_an_identity_conflict(self):
        self.export(self.root_records())
        child_meta = meta(CHILD, ROOT)
        child_meta["payload"].update(forked_from_id=ROOT, subagent_history_start_ordinal=5)
        self.export([child_meta, meta(), started(CHILD, CHILD_TURN, TURN, TURN), context(CHILD_TURN),
                     native("child", usage(20, 10, 5), CHILD, CHILD_TURN, TURN)], "child.jsonl")

        result = self.collect()

        self.assertEqual(result["task_usage"]["totals"]["total_tokens"], 135)

    def test_conflicting_response_ids_fail_instead_of_silently_picking_one(self):
        self.export(self.root_records())
        self.export(self.root_records(usage(101, 80, 10)), "conflicting-export.jsonl")

        with self.assertRaises(ValueError):
            self.collect()

    def test_injected_agents_document_is_not_a_task_command(self):
        policy = user(f"# AGENTS.md instructions\nAlways preserve {TASK}. build-all requires checks.\n<INSTRUCTIONS>Injected policy</INSTRUCTIONS>")
        self.export([meta(), started(), policy, context(), native()])

        with self.assertRaises(ValueError):
            self.collect(self.manifest(policy))

    def task_command_records(self, text, host):
        if host == "codex":
            records = self.root_records()
            records[2] = user(text)
            return records, records[2], 3
        records = self.claude_records()
        records[0]["message"]["content"] = text
        return records, records[0], 1

    def test_task_command_requires_a_whole_affirmative_instruction_for_both_hosts(self):
        mentions = (
            f"Do not run {TASK} build-all",
            f"Never execute {TASK} build-all",
            f"Explain what {TASK} build-all would do",
            f"Should I run {TASK} build-all?",
            f"{TASK} build-all?",
            f"Example: {TASK} build-all",
            f"The old command was {TASK} build-all",
            f'"{TASK} build-all"',
            f"'{TASK} build-all'",
            f"`{TASK} build-all`",
            f"> {TASK} build-all",
            f"- {TASK} build-all",
            f"```text\n{TASK} build-all\n```",
            f"```\n{TASK} build-all\n```",
            f"{TASK} build-all\nDo not execute it",
            f"Some unrelated work first\n{TASK} build-all",
            f"{TASK} build-all; do not push and merge",
            f"{TASK} build-all; push and merge unrelated work",
            f"{TASK} build-all; push and merge; delete everything",
            f"{TASK} build-all; run release it skill; push and merge",
            f"{TASK} build-all; push and merge; push and merge",
            f"{TASK} build-all PRIVATE_PROMPT_FIXTURE",
            f"@Other-Plugin {TASK} build-all",
            f"@Agent-Tasks {TASK} build-all or plan",
            f"@Agent-Tasks {TASK} build-all; push and merge?",
        )
        for host in ("codex", "claude-code"):
            for text in mentions:
                records, proof, line = self.task_command_records(text, host)
                self.export(records, "command.jsonl", host)
                with self.subTest(host=host, mention=mentions.index(text)), self.assertRaises(ValueError):
                    self.collect(self.manifest(proof, source_line=line, host=host))

    def test_direct_task_commands_and_known_delivery_suffixes_keep_exact_attribution(self):
        for host in ("codex", "claude-code"):
            for prefix in ("", "@Agent-Tasks ", "$agent-tasks:agent-task ", "$agent-task "):
                for mode in ("init", "spec", "plan", "ship", "build-all", "timing-analysis"):
                    for suffix in ("", "; push and merge", "; run release it skill",
                                   "; push and merge; run release it skill"):
                        text = f"{prefix}{TASK} {mode}{suffix}"
                        records, proof, line = self.task_command_records(text, host)
                        self.export(records, "command.jsonl", host)
                        with self.subTest(host=host, prefix=prefix, mode=mode, suffix=suffix):
                            result = self.collect(self.manifest(proof, source_line=line, host=host))
                            self.assertEqual(result["task_usage"]["totals"]["total_tokens"], 110)
                            response = result["task_usage"]["responses"][0]
                            self.assertEqual(response["attribution"], {
                                "kind": "task_command", "source_line": line,
                                "record_sha256": digest(proof),
                            })
                            self.assertEqual(response["turn_id"], TURN)
                            self.assertEqual(response["thread_id"], ROOT)

    def test_separate_human_text_blocks_do_not_hide_additional_instructions(self):
        for host in ("codex", "claude-code"):
            records, proof, line = self.task_command_records(f"{TASK} build-all", host)
            payload = proof["payload"] if host == "codex" else proof["message"]
            block_type = "input_text" if host == "codex" else "text"
            payload["content"] = [{"type": block_type, "text": f"{TASK} build-all"},
                                  {"type": block_type, "text": "This is only an example; do not execute"}]
            self.export(records, "command.jsonl", host)
            with self.subTest(host=host), self.assertRaises(ValueError):
                self.collect(self.manifest(proof, source_line=line, host=host))

    def test_task_proof_requires_exact_line_hash_and_artifact_identity(self):
        self.export(self.root_records())
        for change in ("source_line", "sha256", "task_artifact"):
            manifest = self.manifest()
            if change == "source_line":
                manifest["bindings"][0]["proof"][change] = 4
            elif change == "sha256":
                manifest["bindings"][0]["proof"][change] = "0" * 64
            else:
                manifest[change] = "docs/tasks/TASK-other.md"
            with self.subTest(change=change), self.assertRaises(ValueError):
                self.collect(manifest)

    def test_configured_task_identity_allows_only_the_exact_resolved_artifact(self):
        repository = self.directory / "repository"
        repository.mkdir()
        artifact = "workflow/tasks/TASK-example.md"
        (repository / "workflow-artifact-naming.json").write_text(json.dumps({
            "schema": "workflow-artifact-naming/v1", "locations": {"TASK": "workflow/tasks"}}))
        proof = user(f"@Agent-Tasks {artifact} build-all; push and merge")
        self.export([meta(), started(), proof, context(), native()])
        manifest = self.manifest(proof)
        manifest["task_artifact"] = artifact
        identity = {"repository_root": str(repository), "slug": "example", "artifact": artifact}
        result = self.collector.collect(manifest, (self.codex,), task_identity=identity)
        self.assertEqual(result["task_usage"]["totals"]["total_tokens"], 110)
        for candidate in ({**identity, "artifact": "../../TASK-example.md"},
                          {**identity, "slug": "other"}):
            with self.subTest(candidate=candidate["slug"]), self.assertRaises(ValueError):
                self.collector.collect(manifest, (self.codex,), task_identity=candidate)
        with self.assertRaises(ValueError):
            self.collector.collect(manifest, (self.codex,))

    def test_sibling_task_location_is_not_arbitrary_path_admission(self):
        repository = self.directory / "repository"
        repository.mkdir()
        (repository / "workflow-artifact-naming.json").write_text(json.dumps({
            "schema": "workflow-artifact-naming/v1", "locations": {"TASK": "../tasks"}}))
        artifact = "../tasks/TASK-example.md"
        proof = user(f"{artifact} build-all")
        self.export([meta(), started(), proof, context(), native()])
        manifest = self.manifest(proof)
        manifest["task_artifact"] = artifact
        identity = {"repository_root": str(repository), "slug": "example", "artifact": artifact}
        result = self.collector.collect(manifest, (self.codex,), task_identity=identity)
        self.assertEqual(result["task_usage"]["totals"]["total_tokens"], 110)
        manifest["task_artifact"] = "../unapproved/TASK-example.md"
        with self.assertRaises(ValueError):
            self.collector.collect(manifest, (self.codex,), task_identity=identity)

    def phase_fixture(self, separator=":", mode_field="Mode", extra=""):
        content = f"""## Turn: {TURN}
### Mode started{separator} {at(3)}
Task slug: example
Turn ID: {TURN}
Invocation ID: ship-1
{mode_field}: ship
{extra}### Mode ended{separator} {at(10)}
Task slug: example
Turn ID: {TURN}
Invocation ID: ship-1
{mode_field}: ship
"""
        path = self.directory / "phase-log.md"
        path.write_text(content)
        start = next(number for number, line in enumerate(content.splitlines(), 1)
                     if line.startswith("### Mode started"))
        end = next(number for number, line in enumerate(content.splitlines(), 1)
                   if line.startswith("### Mode ended"))
        window = {"id": "ship", "turn_id": TURN, "from": at(3), "to": at(10),
                  "proof": {"start_line": start, "end_line": end}}
        return path, window

    def test_phase_heading_and_mode_aliases_keep_observed_start_requirement(self):
        records = self.root_records()
        records[-1]["payload"]["started_at"] = at(3)
        self.export(records)
        for separator in (":", " —"):
            for mode_field in ("Mode", "Lifecycle mode"):
                path, window = self.phase_fixture(separator, mode_field)
                manifest = self.manifest()
                manifest["phase_windows"] = [window]
                result = self.collector.collect(manifest, (self.codex,), task_evidence=path)
                self.assertEqual(result["task_usage"]["responses"][0]["phase_id"], "ship")
                self.assertIsNone(result["task_usage"]["responses"][0]["step_id"])
        records[-1]["payload"].pop("started_at")
        self.export(records)
        result = self.collector.collect(manifest, (self.codex,), task_evidence=path)
        self.assertIsNone(result["task_usage"]["responses"][0]["phase_id"])
        self.assertIsNone(result["task_usage"]["by_phase"]["ship"]["total_tokens"])

    def test_duplicate_and_conflicting_phase_identity_fields_fail_closed(self):
        self.export(self.root_records())
        for extra in ("Mode: ship\n", "Lifecycle mode: ship\n", "Lifecycle mode: plan\n",
                      f"Turn ID: {TURN}\n", "Invocation ID: other\n", "Task slug: other\n"):
            path, window = self.phase_fixture(extra=extra)
            manifest = self.manifest()
            manifest["phase_windows"] = [window]
            with self.subTest(extra=extra), self.assertRaises(ValueError):
                self.collector.collect(manifest, (self.codex,), task_evidence=path)

    def test_hidden_phase_proof_cannot_establish_observed_boundaries(self):
        self.export(self.root_records())
        path, window = self.phase_fixture()
        content = path.read_text()
        path.write_text("<!--\n" + content + "-->\n")
        manifest = self.manifest()
        window["proof"] = {key: value + 1 for key, value in window["proof"].items()}
        manifest["phase_windows"] = [window]
        with self.assertRaises(ValueError):
            self.collector.collect(manifest, (self.codex,), task_evidence=path)

    def test_raw_snapshot_is_separate_from_task_attribution_and_same_record_context(self):
        self.export(self.root_records())
        self.export([
            meta(OTHER), started(OTHER, OTHER_TURN), context(OTHER_TURN),
            token_count(usage(1_000, 800, 50), usage(500, 300, 50), 1_000, seconds=20),
            token_count(usage(9_000, 8_000, 500), usage(900, 800, 50), 2_000, seconds=30),
        ], "unrelated-snapshot.jsonl")
        manifest = self.manifest()
        manifest["snapshots"] = [{"host": "codex", "thread_id": OTHER, "at": at(25)}]

        result = self.collect(manifest)

        self.assertEqual(result["task_usage"]["totals"]["total_tokens"], 110)
        self.assertEqual(len(result["raw_snapshots"]), 1)
        snapshot = result["raw_snapshots"][0]
        self.assertEqual(snapshot["conversation_id"], OTHER)
        self.assertEqual(snapshot["usage_timestamp"], at(20))
        self.assertEqual(snapshot["input_tokens"], 1_000)
        self.assertEqual(snapshot["output_tokens"], 50)
        self.assertEqual(snapshot["cached_input_tokens"], 800)
        self.assertEqual(snapshot["total_tokens"], 1_050)
        self.assertEqual(snapshot["model_context_window"], 1_000)
        self.assertEqual(snapshot["last_input_tokens"], 500)
        self.assertEqual(snapshot["last_total_tokens"], 550)
        self.assertEqual(snapshot["input_capacity_percent"], 50)
        self.assertEqual(snapshot["total_capacity_percent"], 55)

    def test_canonical_compaction_usage_is_retained_without_legacy_double_counting(self):
        records = self.root_records()
        compacted = native("compaction-response", usage(20, 5, 0), seconds=5, cumulative=usage(120, 85, 10))
        marker = {"timestamp": at(6), "type": "compacted",
                  "payload": {"compaction_response_id": "compaction-response", "latest_token_usage_record": compacted["payload"]}}
        records.extend([compacted, marker, token_count(usage(120, 85, 10), usage(20, 5, 0), 1_000, seconds=7)])
        self.export(records)

        result = self.collect()

        self.assertEqual(result["task_usage"]["totals"]["total_tokens"], 130)
        self.assertEqual(len(result["task_usage"]["responses"]), 2)
        compacted_row = next(row for row in result["task_usage"]["responses"] if row["response_id"] == "compaction-response")
        self.assertTrue(compacted_row["is_compaction"])

    def test_legacy_usage_uses_consecutive_monotonic_complete_counter_deltas(self):
        proof = user(seconds=3)
        self.export([
            meta(), token_count(usage(200, 150, 20), seconds=2), started(seconds=2), proof, context(seconds=4),
            token_count(usage(300, 230, 30), usage(1, 0, 1), 1_000, seconds=5),
            token_count(usage(320, 240, 35), usage(1, 0, 1), 1_000, seconds=6),
        ])

        result = self.collect(self.manifest(proof, source_line=4))

        self.assertEqual(result["task_usage"]["totals"]["input_tokens"], 120)
        self.assertEqual(result["task_usage"]["totals"]["cached_input_tokens"], 90)
        self.assertEqual(result["task_usage"]["totals"]["output_tokens"], 15)
        self.assertEqual(result["task_usage"]["totals"]["total_tokens"], 135)

    def test_legacy_reset_and_missing_predecessor_are_unavailable_not_absolute_totals(self):
        for previous in (None, usage(200, 150, 20)):
            records = [meta()]
            if previous is not None:
                records.append(token_count(previous, seconds=1))
            records.extend([started(seconds=2), user(seconds=3), context(seconds=4),
                            token_count(usage(20, 10, 5), usage(20, 10, 5), 1_000, seconds=5)])
            self.export(records)
            with self.subTest(previous=previous):
                result = self.collect(self.manifest(user(seconds=3), source_line=4 if previous is not None else 3))
                self.assertIsNone(result["task_usage"]["totals"]["total_tokens"])
                self.assertTrue(result["exclusions"])

    def test_missing_usage_fields_remain_null_and_not_observed_zero(self):
        self.export(self.root_records({"input_tokens": 100, "output_tokens": 10, "total_tokens": 110}))

        result = self.collect()

        totals = result["task_usage"]["totals"]
        self.assertEqual(totals["input_tokens"], 100)
        self.assertEqual(totals["total_tokens"], 110)
        self.assertIsNone(totals["cached_input_tokens"])
        self.assertIsNone(totals["cache_write_input_tokens"])
        self.assertIsNone(totals["reasoning_output_tokens"])

    def test_compaction_context_counter_is_not_treated_as_request_usage(self):
        records = self.root_records()
        invalid_last = usage(0, 0, 0, total_tokens=34183)
        records.append(token_count(usage(), invalid_last, 475000, seconds=5))
        self.export(records)
        manifest = self.manifest()
        manifest["snapshots"] = [{"host": "codex", "thread_id": ROOT, "at": at(5)}]

        result = self.collect(manifest)

        self.assertEqual(result["task_usage"]["totals"]["total_tokens"], 110)
        snapshot = result["raw_snapshots"][0]
        self.assertEqual(snapshot["model_context_window"], 475000)
        self.assertEqual(snapshot["last_input_tokens"], 0)
        self.assertEqual(snapshot["last_total_tokens"], 34183)
        self.assertAlmostEqual(snapshot["total_capacity_percent"], 34183 / 475000 * 100)
        self.assertEqual(snapshot["context_semantics"], "context-only-counter")
        self.assertFalse(snapshot["request_usage_valid"])

    def test_oversized_content_record_does_not_discard_following_native_usage(self):
        records = self.root_records()[:4]
        records.append({"timestamp": at(4), "type": "response_item", "payload": {
            "type": "message", "role": "tool", "content": [{"type": "text", "text": "x" * (2 * 1024 * 1024)}]}})
        records.append(native(seconds=5))
        self.export(records)

        result = self.collect()

        self.assertEqual(result["task_usage"]["totals"]["total_tokens"], 110)
        self.assertEqual(len(result["task_usage"]["responses"]), 1)

    def test_nested_type_string_cannot_disguise_oversized_usage_record(self):
        records = self.root_records()[:4]
        forged = native(seconds=5)
        forged["payload"]["private_content"] = '"type":"response_item"' + "x" * (2 * 1024 * 1024)
        self.export(records + [forged])

        with self.assertRaises(ValueError):
            self.collect()

    def test_post_cutoff_context_notification_cannot_enrich_an_earlier_response(self):
        self.export(self.root_records() + [token_count(usage(), usage(), 1000, seconds=101)])

        result = self.collect()

        response = result["task_usage"]["responses"][0]
        self.assertEqual(response["usage"]["total_tokens"], 110)
        self.assertIsNone(response["model_context_window"])
        self.assertIsNone(response["last_input_tokens"])

    def test_native_cumulative_counters_cannot_be_smaller_than_the_response(self):
        records = self.root_records()
        records[-1]["payload"]["thread_token_usage"] = usage(50, 40, 5)
        self.export(records)

        with self.assertRaises(ValueError):
            self.collect()

    def test_native_counter_reset_retains_exact_per_response_counts(self):
        self.export(self.root_records() + [native("after-reset", usage(20, 10, 5), seconds=5)])

        result = self.collect()

        self.assertEqual(result["task_usage"]["totals"]["total_tokens"], 135)
        self.assertTrue(result["coverage"]["counter_issues"])

    def claude_records(self):
        return [
            {"timestamp": at(1), "type": "user", "sessionId": ROOT, "uuid": TURN, "parentUuid": None,
             "message": {"role": "user", "content": f"{TASK} build-all"}},
            {"timestamp": at(2), "type": "assistant", "sessionId": ROOT, "uuid": "assistant-1", "parentUuid": TURN,
             "requestId": "request-1", "message": {"id": "msg_1", "role": "assistant", "content": [{"type": "text", "text": "PRIVATE_PROMPT_FIXTURE"}],
             "usage": {"input_tokens": 50, "cache_creation_input_tokens": 20, "cache_read_input_tokens": 30, "output_tokens": 10}}},
        ]

    def test_claude_input_partitions_are_normalized_and_duplicate_message_ids_count_once(self):
        records = self.claude_records()
        duplicate = copy.deepcopy(records[1])
        duplicate["uuid"] = "assistant-streaming-2"
        duplicate["parentUuid"] = "assistant-1"
        self.export(records + [duplicate], "session.jsonl", "claude-code")
        manifest = self.manifest(records[0], source_line=1, host="claude-code")

        result = self.collect(manifest)

        totals = result["task_usage"]["totals"]
        self.assertEqual(totals["input_tokens"], 100)
        self.assertEqual(totals["cached_input_tokens"], 30)
        self.assertEqual(totals["cache_write_input_tokens"], 20)
        self.assertEqual(totals["output_tokens"], 10)
        self.assertEqual(totals["total_tokens"], 110)
        self.assertIsNone(totals["reasoning_output_tokens"])
        self.assertEqual(len(result["task_usage"]["responses"]), 1)

    def test_claude_parent_chain_cannot_cross_an_unbound_user_turn(self):
        records = self.claude_records()
        records.extend([
            {"timestamp": at(3), "type": "user", "sessionId": ROOT, "uuid": OTHER_TURN, "parentUuid": "assistant-1",
             "message": {"role": "user", "content": "Unrelated private shell request"}},
            {"timestamp": at(4), "type": "assistant", "sessionId": ROOT, "uuid": "assistant-other", "parentUuid": OTHER_TURN,
             "message": {"id": "msg_other", "role": "assistant", "usage": {"input_tokens": 900_000, "cache_creation_input_tokens": 0,
                        "cache_read_input_tokens": 800_000, "output_tokens": 10_000}}},
        ])
        self.export(records, "session.jsonl", "claude-code")

        result = self.collect(self.manifest(records[0], source_line=1, host="claude-code"))

        self.assertEqual(result["task_usage"]["totals"]["total_tokens"], 110)
        self.assertEqual(len(result["task_usage"]["responses"]), 1)

    def attachment(self, uuid, parent, seconds=2):
        """A host context envelope: it carries no message, but it links the lineage chain."""
        return {"timestamp": at(seconds), "type": "attachment", "sessionId": ROOT, "uuid": uuid,
                "parentUuid": parent, "attachment": {"type": "fixture"}}

    def test_claude_attachment_envelopes_do_not_sever_turn_lineage(self):
        # Claude Code interposes attachment records between a human turn and the responses it
        # produced, so a chain that only admits user and assistant records never reaches the turn.
        records = self.claude_records()
        records[1]["parentUuid"] = "attachment-2"
        records.insert(1, self.attachment("attachment-2", "attachment-1"))
        records.insert(1, self.attachment("attachment-1", TURN))
        self.export(records, "session.jsonl", "claude-code")

        result = self.collect(self.manifest(records[0], source_line=1, host="claude-code"))

        self.assertEqual(result["task_usage"]["totals"]["total_tokens"], 110)
        self.assertEqual(result["coverage"]["response_count"], 1)
        self.assertEqual(result["exclusions"], [])
        self.assertEqual(result["task_usage"]["responses"][0]["turn_id"], TURN)

    def test_claude_attachment_envelope_cannot_mask_an_unbound_human_turn(self):
        records = self.claude_records()
        records.extend([
            {"timestamp": at(3), "type": "user", "sessionId": ROOT, "uuid": OTHER_TURN,
             "parentUuid": "assistant-1", "message": {"role": "user", "content": "Unrelated private request"}},
            self.attachment("attachment-after", OTHER_TURN, seconds=4),
            {"timestamp": at(5), "type": "assistant", "sessionId": ROOT, "uuid": "assistant-other",
             "parentUuid": "attachment-after", "message": {"id": "msg_other", "role": "assistant",
             "usage": {"input_tokens": 900_000, "cache_creation_input_tokens": 0,
                       "cache_read_input_tokens": 800_000, "output_tokens": 10_000}}},
        ])
        self.export(records, "session.jsonl", "claude-code")

        result = self.collect(self.manifest(records[0], source_line=1, host="claude-code"))

        self.assertEqual(result["task_usage"]["totals"]["total_tokens"], 110)
        self.assertEqual(len(result["task_usage"]["responses"]), 1)

    def test_claude_dangling_envelope_parent_leaves_usage_unattributed(self):
        records = self.claude_records()
        records[1]["parentUuid"] = "attachment-absent"
        self.export(records, "session.jsonl", "claude-code")

        result = self.collect(self.manifest(records[0], source_line=1, host="claude-code"))

        self.assertIsNone(result["task_usage"]["totals"]["total_tokens"])
        self.assertEqual([exclusion["reason"] for exclusion in result["exclusions"]], ["task_turn_not_bound"])

    def test_claude_conflicting_envelope_lineage_fails_closed(self):
        records = self.claude_records()
        records[1]["parentUuid"] = "attachment-1"
        records.insert(1, self.attachment("attachment-1", TURN))
        records.append(self.attachment("attachment-1", "assistant-1", seconds=5))
        self.export(records, "session.jsonl", "claude-code")

        with self.assertRaises(ValueError) as error:
            self.collect(self.manifest(records[0], source_line=1, host="claude-code"))

        self.assertEqual(str(error.exception), "conflicting_message_identity")

    def test_claude_pure_tool_result_preserves_turn_and_human_requests_remain_barriers(self):
        for human_content in ("Unrelated human request", [
                {"type": "tool_result", "tool_use_id": "tool-use-2", "content": "result"},
                {"type": "text", "text": "Unrelated human request"}]):
            records = self.claude_records()
            records[1]["message"]["content"] = [{"type": "tool_use", "id": "tool-use-1", "name": "fixture-tool", "input": {}}]
            records.extend([
                {"timestamp": at(3), "type": "user", "sessionId": ROOT, "uuid": "tool-result-1", "parentUuid": "assistant-1",
                 "message": {"role": "user", "content": [{"type": "tool_result", "tool_use_id": "tool-use-1",
                              "content": [{"type": "text", "text": "Unrelated-looking text is tool output"}]}]}},
                {"timestamp": at(4), "type": "assistant", "sessionId": ROOT, "uuid": "assistant-2", "parentUuid": "tool-result-1",
                 "message": {"id": "msg_2", "role": "assistant", "usage": {"input_tokens": 2,
                              "cache_creation_input_tokens": 3, "cache_read_input_tokens": 5, "output_tokens": 4}}},
                {"timestamp": at(5), "type": "user", "sessionId": ROOT, "uuid": OTHER_TURN, "parentUuid": "assistant-2",
                 "message": {"role": "user", "content": human_content}},
                {"timestamp": at(6), "type": "assistant", "sessionId": ROOT, "uuid": "assistant-unrelated", "parentUuid": OTHER_TURN,
                 "message": {"id": "msg_unrelated", "role": "assistant", "usage": {"input_tokens": 1000,
                              "cache_creation_input_tokens": 0, "cache_read_input_tokens": 800, "output_tokens": 50}}},
            ])
            self.export(records, "session.jsonl", "claude-code")

            with self.subTest(human_content_type=type(human_content).__name__):
                result = self.collect(self.manifest(records[0], source_line=1, host="claude-code"))
                self.assertEqual(result["task_usage"]["totals"]["total_tokens"], 124)
                self.assertEqual(len(result["task_usage"]["responses"]), 2)
                self.assertEqual({row["turn_id"] for row in result["task_usage"]["responses"]}, {TURN})

    def test_claude_tool_result_data_cannot_prove_a_task_binding(self):
        for content in ([{"type": "tool_result", "tool_use_id": "tool-use-1",
                          "text": f"{TASK} build-all", "content": f"{TASK} build-all"}],
                        [{"type": "tool_result", "tool_use_id": "tool-use-1", "text": f"{TASK} build-all"},
                         {"type": "text", "text": "Unrelated human request"}]):
            records = self.claude_records()
            records[0]["message"]["content"] = content
            self.export(records, "session.jsonl", "claude-code")

            with self.subTest(content_blocks=len(content)), self.assertRaises(ValueError):
                self.collect(self.manifest(records[0], source_line=1, host="claude-code"))

    def test_claude_human_text_block_command_still_proves_task_binding(self):
        records = self.claude_records()
        records[0]["message"]["content"] = [{"type": "text", "text": f"{TASK} build-all"}]
        self.export(records, "session.jsonl", "claude-code")

        result = self.collect(self.manifest(records[0], source_line=1, host="claude-code"))

        self.assertEqual(result["task_usage"]["totals"]["total_tokens"], 110)

    def test_claude_context_without_attributable_snapshot_remains_unavailable(self):
        records = self.claude_records()
        self.export(records, "session.jsonl", "claude-code")
        manifest = self.manifest(records[0], source_line=1, host="claude-code")
        manifest["snapshots"] = [{"host": "claude-code", "thread_id": ROOT, "at": at(10)}]

        result = self.collect(manifest)

        snapshot = result["raw_snapshots"][0]
        for field in ("model_context_window", "last_input_tokens", "last_total_tokens", "input_capacity_percent", "total_capacity_percent"):
            with self.subTest(field=field):
                self.assertIsNone(snapshot[field])

    # -- Claude Code context capacity, from the operator's opted-in statusline evidence ----

    def statusline(self, prompt=PROMPT, seconds=5, size=1_000, read=30, write=20,
                   direct=50, out=10, session=ROOT, **overrides):
        """One captured statusline payload, shaped as the evidence writer stores it."""
        value = {
            "session_id": session, "prompt_id": prompt,
            "model": {"id": "claude-opus-5", "display_name": "Opus 5"},
            "effort": {"level": "high"},
            "transcript_path": "/private/claude/projects/repo/session.jsonl",
            "context_window": {
                "context_window_size": size,
                "current_usage": {"input_tokens": direct, "cache_creation_input_tokens": write,
                                  "cache_read_input_tokens": read, "output_tokens": out},
                "total_input_tokens": direct + write + read, "total_output_tokens": out,
                "used_percentage": 11, "remaining_percentage": 89},
            "agent_task_observed_at": at(seconds),
        }
        value.update(overrides)
        return value

    def write_statusline(self, payload, session=None):
        """Store it where the writer would, under the session the operator ran."""
        directory = self.runtime / (session or payload["session_id"])
        directory.mkdir(parents=True, exist_ok=True)
        destination = directory / f"{payload.get('prompt_id', 'absent')}.json"
        destination.write_text(json.dumps(payload), encoding="utf-8")
        return destination

    def bound_claude_session(self):
        """A bound Claude turn whose prompt identity the evidence can be joined to."""
        records = self.claude_records()
        records[0]["promptId"] = PROMPT
        self.export(records, "session.jsonl", "claude-code")
        return self.manifest(records[0], source_line=1, host="claude-code")

    def test_claude_statusline_evidence_supplies_context_capacity_for_a_bound_turn(self):
        manifest = self.bound_claude_session()
        self.write_statusline(self.statusline())

        result = self.collect(manifest)

        observations = result["task_usage"]["context_snapshots"]
        self.assertEqual(len(observations), 1)
        observed = observations[0]
        self.assertEqual(observed["host"], "claude-code")
        self.assertEqual(observed["turn_id"], TURN)
        self.assertEqual(observed["population"], "task-context-observation")
        self.assertEqual(observed["usage_timestamp"], at(5))
        self.assertEqual(observed["source_line"], 1)
        self.assertEqual(observed["model_context_window"], 1_000)
        self.assertEqual(observed["last_input_tokens"], 100)
        self.assertEqual(observed["last_total_tokens"], 110)
        self.assertEqual(observed["input_capacity_percent"], 10)
        self.assertEqual(observed["total_capacity_percent"], 11)
        self.assertEqual(observed["context_semantics"], "latest-request-usage")
        self.assertEqual(observed["context_unavailable"], {})
        self.assertEqual(result["coverage"]["source_gaps"], [])

    def test_claude_statusline_evidence_never_changes_the_attributed_response_usage(self):
        manifest = self.bound_claude_session()
        self.write_statusline(self.statusline())

        result = self.collect(manifest)

        self.assertEqual(result["task_usage"]["totals"]["total_tokens"], 110)
        self.assertEqual(result["coverage"]["response_count"], 1)
        response = result["task_usage"]["responses"][0]
        self.assertIsNone(response["model_context_window"])
        self.assertEqual(response["context_semantics"], "unavailable")

    def test_claude_statusline_evidence_reports_a_missing_capacity_without_dropping_the_observation(self):
        manifest = self.bound_claude_session()
        payload = self.statusline()
        del payload["context_window"]["context_window_size"]
        self.write_statusline(payload)

        result = self.collect(manifest)

        observed = result["task_usage"]["context_snapshots"][0]
        self.assertIsNone(observed["model_context_window"])
        self.assertEqual(observed["last_total_tokens"], 110)
        self.assertEqual(observed["context_unavailable"]["model_context_window"],
                         "missing_or_nonpositive_context_window")
        self.assertIsNone(observed["total_capacity_percent"])

    def test_claude_statusline_evidence_without_an_observation_instant_is_a_reported_gap(self):
        manifest = self.bound_claude_session()
        payload = self.statusline()
        del payload["agent_task_observed_at"]
        self.write_statusline(payload)

        result = self.collect(manifest)

        self.assertEqual(result["task_usage"]["context_snapshots"], [])
        self.assertEqual([(gap["host"], gap["thread_id"], gap["reason"], gap["observed_at"])
                          for gap in result["coverage"]["source_gaps"]],
                         [("claude-code", ROOT, "statusline_observation_time_unavailable", None)])

    def test_claude_statusline_evidence_from_another_session_is_never_attributed(self):
        manifest = self.bound_claude_session()
        self.write_statusline(self.statusline(session=OTHER), session=ROOT)

        result = self.collect(manifest)

        self.assertEqual(result["task_usage"]["context_snapshots"], [])
        self.assertEqual([gap["reason"] for gap in result["coverage"]["source_gaps"]],
                         ["statusline_evidence_identity_mismatch"])

    def test_claude_statusline_evidence_for_an_unknown_prompt_is_a_reported_gap(self):
        manifest = self.bound_claude_session()
        self.write_statusline(self.statusline(prompt=OTHER_TURN))

        result = self.collect(manifest)

        self.assertEqual(result["task_usage"]["context_snapshots"], [])
        self.assertEqual([gap["reason"] for gap in result["coverage"]["source_gaps"]],
                         ["statusline_turn_unresolved"])

    def test_claude_statusline_evidence_for_a_reused_prompt_identity_is_a_reported_gap(self):
        records = self.claude_records()
        records[0]["promptId"] = PROMPT
        records.append({"timestamp": at(6), "type": "user", "sessionId": ROOT, "uuid": OTHER_TURN,
                        "parentUuid": "assistant-1", "promptId": PROMPT,
                        "message": {"role": "user", "content": "and again"}})
        self.export(records, "session.jsonl", "claude-code")
        self.write_statusline(self.statusline())

        result = self.collect(self.manifest(records[0], source_line=1, host="claude-code"))

        self.assertEqual(result["task_usage"]["context_snapshots"], [])
        self.assertEqual([gap["reason"] for gap in result["coverage"]["source_gaps"]],
                         ["statusline_turn_ambiguous"])

    def test_claude_statusline_evidence_cannot_admit_an_unbound_turn(self):
        records = self.claude_records()
        records[0]["promptId"] = PROMPT
        records[0]["message"]["content"] = "please keep going"
        self.export(records, "session.jsonl", "claude-code")
        self.write_statusline(self.statusline())
        manifest = self.manifest(records[0], source_line=1, host="claude-code")

        with self.assertRaises(ValueError):
            self.collect(manifest)

    def test_claude_statusline_evidence_observed_outside_the_window_is_not_attributed(self):
        manifest = self.bound_claude_session()
        self.write_statusline(self.statusline(seconds=500))

        result = self.collect(manifest)

        self.assertEqual(result["task_usage"]["context_snapshots"], [])
        self.assertEqual(result["coverage"]["source_gaps"], [])

    def test_claude_statusline_evidence_with_disagreeing_request_usage_fails_closed(self):
        manifest = self.bound_claude_session()
        cases = {
            "input_total": {"total_input_tokens": 101},
            "output_total": {"total_output_tokens": 11},
            "unusable_component": {"current_usage": {"input_tokens": -1}},
            "absent_request_usage": {"current_usage": None},
            "unusable_window": {"context_window": None},
        }
        for name, change in cases.items():
            payload = self.statusline()
            if "context_window" in change:
                payload["context_window"] = change["context_window"]
            else:
                payload["context_window"].update(change)
            self.write_statusline(payload)
            with self.subTest(case=name), self.assertRaises(ValueError):
                self.collect(manifest)

    def test_claude_statusline_evidence_that_does_not_parse_is_a_reported_gap(self):
        manifest = self.bound_claude_session()
        directory = self.runtime / ROOT
        directory.mkdir(parents=True)
        (directory / f"{PROMPT}.json").write_text("{not json", encoding="utf-8")

        result = self.collect(manifest)

        self.assertEqual(result["task_usage"]["context_snapshots"], [])
        self.assertEqual([gap["reason"] for gap in result["coverage"]["source_gaps"]],
                         ["statusline_evidence_unreadable"])

    def test_claude_statusline_evidence_is_only_read_when_the_operator_supplies_the_root(self):
        manifest = self.bound_claude_session()
        self.write_statusline(self.statusline())

        result = self.collector.collect(manifest, codex_roots=(self.codex,), claude_roots=(self.claude,))

        self.assertEqual(result["task_usage"]["context_snapshots"], [])
        self.assertEqual(result["task_usage"]["totals"]["total_tokens"], 110)

    def test_cli_emits_metadata_without_private_source_paths_or_prompt_text(self):
        records = self.root_records()
        records.insert(4, {
            "timestamp": at(3), "type": "response_item",
            "payload": {"type": "message", "role": "assistant", "content": [
                {"type": "output_text", "text": "PRIVATE_PROMPT_FIXTURE"}]},
        })
        source = self.export(records, "PRIVATE_SOURCE_FILENAME.jsonl")
        manifest_path = self.directory / "bindings.json"
        manifest_path.write_text(json.dumps(self.manifest(records[2])), encoding="utf-8")

        result = subprocess.run([sys.executable, str(SCRIPT), "--manifest", str(manifest_path),
                                 "--codex-root", str(self.codex), "--claude-root", str(self.claude)],
                                text=True, capture_output=True, check=False)

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout)["task_usage"]["totals"]["total_tokens"], 110)
        for forbidden in (str(source), str(self.directory), "PRIVATE_SOURCE_FILENAME", "PRIVATE_PROMPT_FIXTURE", "/private/synthetic-project"):
            with self.subTest(forbidden=forbidden):
                self.assertNotIn(forbidden, result.stdout + result.stderr)

    def comparison_row(self, conversation=ROOT, input_tokens=1_000, output_tokens=100, cached_input_tokens=800):
        return {"host": "codex", "conversation_id": conversation, "at": at(25), "usage_timestamp": at(20),
                "input_tokens": input_tokens, "cached_input_tokens": cached_input_tokens, "output_tokens": output_tokens,
                "total_tokens": input_tokens + output_tokens, "model_context_window": 1_000,
                "last_input_tokens": 50, "last_total_tokens": 55,
                "input_capacity_percent": 5.0, "total_capacity_percent": 5.5}

    def test_snapshot_comparison_adds_same_cutoff_conversations_before_measuring_deviation(self):
        reference = [self.comparison_row(), self.comparison_row(OTHER, 500, 50, 400)]
        actual = [self.comparison_row(OTHER, 540, 54, 432), self.comparison_row(ROOT, 1_080, 108, 864)]

        result = self.collector.compare_snapshots(actual, reference)

        self.assertTrue(result["passed"])
        self.assertEqual(result["metrics"]["total_tokens"]["actual"], 1_782)
        self.assertEqual(result["metrics"]["total_tokens"]["reference"], 1_650)
        for metric in ("input_tokens", "output_tokens", "cached_input_tokens", "total_tokens"):
            with self.subTest(metric=metric):
                self.assertAlmostEqual(result["metrics"][metric]["deviation_percent"], 8.0)
                self.assertTrue(result["metrics"][metric]["passed"])

    def test_snapshot_comparison_rejects_exactly_ten_percent_deviation(self):
        for input_tokens, output_tokens, cached in ((1_100, 110, 880), (900, 90, 720)):
            actual = [self.comparison_row(input_tokens=input_tokens, output_tokens=output_tokens, cached_input_tokens=cached)]
            result = self.collector.compare_snapshots(actual, [self.comparison_row()])
            with self.subTest(input_tokens=input_tokens):
                self.assertFalse(result["passed"])
                for metric in ("input_tokens", "output_tokens", "cached_input_tokens", "total_tokens"):
                    self.assertAlmostEqual(result["metrics"][metric]["deviation_percent"], 10.0)
                    self.assertFalse(result["metrics"][metric]["passed"])

    def test_snapshot_comparison_refuses_missing_values_duplicates_cutoff_drift_and_context_mismatch(self):
        reference = [self.comparison_row()]
        cases = {
            "missing_metric": [dict(self.comparison_row(), cached_input_tokens=None)],
            "duplicate_conversation": [self.comparison_row(), self.comparison_row()],
            "different_conversation": [self.comparison_row(OTHER)],
            "different_usage_timestamp": [dict(self.comparison_row(), usage_timestamp=at(21))],
            "different_cutoff": [dict(self.comparison_row(), at=at(26))],
            "different_context_percentage": [dict(self.comparison_row(), input_capacity_percent=6.0)],
        }

        for name, actual in cases.items():
            with self.subTest(case=name), self.assertRaises(ValueError):
                self.collector.compare_snapshots(actual, reference)

    def test_snapshot_comparison_validates_percentage_arithmetic_independently_of_reference(self):
        inconsistent = dict(self.comparison_row(), input_capacity_percent=6.0)

        with self.assertRaises(ValueError):
            self.collector.compare_snapshots([inconsistent], [inconsistent])


if __name__ == "__main__":
    unittest.main()
