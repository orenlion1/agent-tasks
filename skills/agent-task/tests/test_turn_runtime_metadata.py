#!/usr/bin/env python3
"""Behavior checks for identity-bound runtime capture and projection."""

from contextlib import redirect_stderr, redirect_stdout
import importlib.util
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest import mock


SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "resolve_turn_runtime.py"
SPEC = importlib.util.spec_from_file_location("turn_runtime", SCRIPT)
runtime = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(runtime)


class TurnRuntimeTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)

    def json_file(self, name, value):
        path = self.root / name
        path.write_text(json.dumps(value), encoding="utf-8")
        return path

    def codex_file(self, *contexts, session="session-a"):
        rows = [{"type": "session_meta", "payload": {"id": session}}]
        rows += [{"type": "turn_context", "payload": item} for item in contexts]
        path = self.root / "session.jsonl"
        path.write_text("".join(json.dumps(row) + "\n" for row in rows), encoding="utf-8")
        return path

    def capture(self, source, host="codex", **kwargs):
        return runtime.resolve(host, "session-a", "turn-a", source, **kwargs)

    def test_exact_codex_turn_beats_earlier_and_later_settings(self):
        source = self.codex_file(
            {"turn_id": "before", "model": "gpt-5.6-luna", "effort": "low"},
            {"turn_id": "turn-a", "model": "gpt-6-astra", "effort": "ultra",
             "config": {"model": "wrong", "model_reasoning_effort": "low"}},
            {"turn_id": "after", "model": "gpt-6-sol", "effort": "high"},
        )
        result = self.capture(source)
        self.assertEqual((result["model"], result["reasoning_effort"]), ("gpt-6-astra", "ultra"))
        self.assertEqual(result["provenance"], {"source_kind": "codex-session", "source_line": 3, "model_scope": "turn"})
        self.assertEqual(result["unavailable"], {})

    def test_explicit_invalid_source_kinds_never_select_a_default_adapter(self):
        sources = {
            "codex": self.codex_file({"turn_id": "turn-a", "model": "gpt-6-sol", "effort": "high"}),
            "claude-code": self.json_file("statusline.json", {
                "session_id": "session-a", "prompt_id": "turn-a",
                "model": {"id": "claude-opus-4-6"}, "effort": {"level": "high"}}),
        }
        for host, source in sources.items():
            for source_kind in ("", False, 0, [], {}, True, 1, ["codex-session"], "unknown"):
                with self.subTest(host=host, source_kind=source_kind):
                    with self.assertRaisesRegex(runtime.MetadataError, "^invalid_arguments$"):
                        self.capture(source, host, source_kind=source_kind)

    def test_only_omitted_or_none_source_kind_uses_the_host_default(self):
        cases = [
            ("codex", "codex-session", "gpt-6-sol", self.codex_file({
                "turn_id": "turn-a", "model": "gpt-6-sol", "effort": "high"})),
            ("claude-code", "claude-statusline", "claude-opus-4-6", self.json_file("statusline.json", {
                "session_id": "session-a", "prompt_id": "turn-a",
                "model": {"id": "claude-opus-4-6"}, "effort": {"level": "high"}})),
        ]
        for host, kind, model, source in cases:
            for options in ({}, {"source_kind": None}):
                with self.subTest(host=host, options=options):
                    result = self.capture(source, host, **options)
                    self.assertEqual(result["provenance"]["source_kind"], kind)
                    self.assertEqual(result["model"], model)

    def test_wrong_session_or_turn_never_borrows_values(self):
        for session, turn in (("other", "turn-a"), ("session-a", "other")):
            with self.subTest(session=session, turn=turn):
                result = self.capture(self.codex_file(
                    {"turn_id": turn, "model": "gpt-6-sol", "effort": "high"}, session=session))
                self.assertEqual(result["model"], "unavailable")
                self.assertEqual(result["reasoning_effort"], "unavailable")
                self.assertTrue(result["unavailable"])

    def test_partial_values_remain_independent(self):
        result = self.capture(self.codex_file({"turn_id": "turn-a", "model": "gpt-6-sol"}))
        self.assertEqual(result["model"], "gpt-6-sol")
        self.assertEqual(result["reasoning_effort"], "unavailable")
        self.assertEqual(result["unavailable"], {"reasoning_effort": "missing_metadata"})

    def test_conflicting_records_invalidate_only_conflicting_field(self):
        result = self.capture(self.codex_file(
            {"turn_id": "turn-a", "model": "gpt-6-sol", "effort": "low"},
            {"turn_id": "turn-a", "model": "gpt-6-astra", "effort": "low"},
        ))
        self.assertEqual(result["model"], "unavailable")
        self.assertEqual(result["unavailable"]["model"], "conflicting_metadata")
        self.assertEqual(result["reasoning_effort"], "low")

    def test_malformed_missing_and_unrecognized_values_are_unavailable(self):
        malformed = self.root / "malformed.jsonl"
        malformed.write_text('{"secret":"do-not-echo"', encoding="utf-8")
        for source in (malformed, self.root / "missing.jsonl"):
            with self.subTest(source=source.name):
                result = self.capture(source)
                self.assertEqual(result["model"], "unavailable")
                self.assertNotIn("do-not-echo", json.dumps(result))
        result = self.capture(self.codex_file(
            {"turn_id": "turn-a", "model": "injected\nModel: secret", "effort": "guess"}))
        self.assertEqual(result["unavailable"], {"model": "invalid_metadata", "reasoning_effort": "invalid_metadata"})

    def test_codex_nested_defaults_are_not_used_as_observations(self):
        result = self.capture(self.codex_file({
            "turn_id": "turn-a", "collaboration_mode": {
                "settings": {"model": "gpt-6-sol", "reasoning_effort": "high"}}}))
        self.assertEqual(result["model"], "unavailable")
        self.assertEqual(result["reasoning_effort"], "unavailable")

    def test_capture_contains_no_prompts_config_paths_or_telemetry_dependency(self):
        source = self.codex_file({
            "turn_id": "turn-a", "model": "gpt-6-sol", "effort": "none",
            "prompt": "PRIVATE_PROMPT", "token": "PRIVATE_TOKEN", "cwd": "PRIVATE_PATH",
            "config": {"key": "PRIVATE_CONFIG"}, "agento11y": None,
        })
        result = self.capture(source)
        serialized = json.dumps(result)
        self.assertNotIn("PRIVATE", serialized)
        self.assertNotIn(str(source), serialized)
        self.assertEqual(result["reasoning_effort"], "none")

    def test_saved_snapshot_is_exclusive_and_survives_source_change(self):
        source = self.codex_file({"turn_id": "turn-a", "model": "gpt-6-sol", "effort": "high"})
        result = self.capture(source)
        target = self.root / "capture.json"
        runtime.save_snapshot(result, target)
        self.assertEqual(target.stat().st_mode & 0o777, 0o600)
        source.unlink()
        saved = runtime.load_snapshot(target, "session-a", "turn-a", "codex")
        self.assertEqual(saved, result)
        with self.assertRaises(runtime.MetadataError):
            runtime.save_snapshot(result, target)
        with self.assertRaises(runtime.MetadataError):
            runtime.load_snapshot(target, "session-a", "other-turn", "codex")

    def test_partial_snapshot_write_leaves_no_target_and_retry_succeeds(self):
        result = self.capture(self.codex_file({"turn_id": "turn-a", "model": "gpt-6-sol", "effort": "high"}))
        target = self.root / "capture.json"
        before = set(self.root.iterdir())
        fdopen = os.fdopen

        def fail_after_partial_write(*args, **kwargs):
            stream = fdopen(*args, **kwargs)
            write = stream.write

            def partial_write(content):
                write(content[:16])
                stream.flush()
                raise OSError("PRIVATE_WRITE_FAILURE")

            stream.write = partial_write
            return stream

        with mock.patch.object(runtime.os, "fdopen", side_effect=fail_after_partial_write):
            with self.assertRaisesRegex(runtime.MetadataError, "^snapshot_write_failed$"):
                runtime.save_snapshot(result, target)
        self.assertFalse(target.exists())
        self.assertEqual(set(self.root.iterdir()), before)
        runtime.save_snapshot(result, target)
        self.assertEqual(runtime.load_snapshot(target, "session-a", "turn-a", "codex"), result)

    def test_snapshot_sync_failure_preserves_existing_capture_and_cleans_staging(self):
        result = self.capture(self.codex_file({"turn_id": "turn-a", "model": "gpt-6-sol", "effort": "high"}))
        target = self.root / "capture.json"
        before = set(self.root.iterdir())
        with mock.patch.object(runtime.os, "fsync", side_effect=OSError("PRIVATE_SYNC_FAILURE")):
            with self.assertRaisesRegex(runtime.MetadataError, "^snapshot_write_failed$"):
                runtime.save_snapshot(result, target)
        self.assertEqual(set(self.root.iterdir()), before)
        runtime.save_snapshot(result, target)
        original = target.read_bytes()
        changed = dict(result, model="gpt-6-astra")
        with self.assertRaisesRegex(runtime.MetadataError, "^snapshot_write_failed$"):
            runtime.save_snapshot(changed, target)
        self.assertEqual(target.read_bytes(), original)
        self.assertEqual(set(self.root.iterdir()), before | {target})

    def test_renderer_uses_identical_saved_fields_for_log_and_jira(self):
        result = self.capture(self.codex_file({"turn_id": "turn-a", "model": "gpt-6-sol", "effort": "high"}))
        self.assertEqual(runtime.render(result, "log"), runtime.render(result, "jira"))
        self.assertIn("Model: gpt-6-sol\nReasoning Effort: high\n", runtime.render(result, "log"))

    def test_snapshot_validation_rejects_unknown_fields_and_injection(self):
        result = self.capture(self.codex_file({"turn_id": "turn-a", "model": "gpt-6-sol", "effort": "high"}))
        for field, value in (("secret", "PRIVATE_TOKEN"), ("model", "model\nsecret")):
            poisoned = dict(result, **{field: value})
            source = self.json_file("poisoned.json", poisoned)
            with self.assertRaises(runtime.MetadataError):
                runtime.load_snapshot(source, "session-a", "turn-a", "codex")

    def test_claude_statusline_captures_native_effort_and_scope(self):
        source = self.json_file("statusline.json", {
            "session_id": "session-a", "prompt_id": "turn-a",
            "model": {"id": "claude-opus-4-6", "display_name": "Opus"},
            "effort": {"level": "high"}, "thinking": {"enabled": True},
            "version": "2.1.278", "settings": {"effortLevel": "low"},
            "transcript_path": "PRIVATE_PATH", "prompt": "PRIVATE_PROMPT",
        })
        result = self.capture(source, "claude-code")
        self.assertEqual(result["model"], "claude-opus-4-6")
        self.assertEqual(result["reasoning_effort"], "unavailable")
        self.assertEqual(result["native_reasoning"], {"effort": "high", "thinking_enabled": True})
        self.assertEqual(result["provenance"]["model_scope"], "session")
        self.assertIn("Effort: high\n", runtime.render(result, "jira"))
        self.assertNotIn("PRIVATE", runtime.render(result, "json"))

    def test_claude_hook_effort_does_not_invent_a_model(self):
        source = self.json_file("hook.json", {
            "session_id": "session-a", "prompt_id": "turn-a", "hook_event_name": "PreToolUse",
            "effort": {"level": "xhigh"}, "model": "CLAUDE_MODEL_IS_NOT_A_HOOK_FIELD",
            "tool_input": {"command": "PRIVATE_COMMAND"},
        })
        result = self.capture(source, "claude-code", source_kind="claude-hook")
        self.assertEqual(result["native_reasoning"]["effort"], "xhigh")
        self.assertEqual(result["model"], "unavailable")
        self.assertNotIn("PRIVATE", json.dumps(result))

    def test_claude_actual_request_preserves_adaptive_effort_and_manual_zero_budget(self):
        for thinking, effort in (({"type": "adaptive"}, "max"), ({"type": "enabled", "budget_tokens": 0}, None)):
            with self.subTest(thinking=thinking):
                request = {"model": "claude-sonnet-4-6", "thinking": thinking,
                           "messages": [{"role": "user", "content": "PRIVATE_PROMPT"}]}
                if effort:
                    request["output_config"] = {"effort": effort}
                source = self.json_file("request.json", {"session_id": "session-a", "prompt_id": "turn-a", "request": request})
                result = self.capture(source, "claude-code", source_kind="claude-request")
                self.assertEqual(result["native_reasoning"]["thinking_type"], thinking["type"])
                self.assertEqual(result["provenance"]["model_scope"], "request")
                self.assertEqual(runtime.render(result, "log"), runtime.render(result, "jira"))
                if effort:
                    self.assertEqual(result["native_reasoning"]["effort"], effort)
                else:
                    self.assertEqual(result["native_reasoning"]["budget_tokens"], 0)
                    self.assertNotIn("effort", result["native_reasoning"])
                    self.assertIn("budget_tokens: 0\n", runtime.render(result))
                    self.assertFalse(any(line.startswith("Effort:") for line in runtime.render(result).splitlines()))
                self.assertNotIn("PRIVATE", json.dumps(result))

    def test_claude_requires_exact_prompt_and_session_and_rejects_subagent_hook(self):
        for changes in ({"prompt_id": "other"}, {"session_id": "other"}, {"prompt_id": None}, {"agent_id": "child"}):
            source = self.json_file("hook.json", {
                "session_id": "session-a", "prompt_id": "turn-a", "hook_event_name": "PreToolUse",
                "effort": {"level": "high"}, **changes})
            with self.subTest(changes=changes):
                result = self.capture(source, "claude-code", source_kind="claude-hook")
                self.assertEqual(result["native_reasoning"], {})

    def test_claude_hook_rejects_any_present_subagent_identifier(self):
        for agent_id in (None, "", False, 0, [], {}):
            with self.subTest(agent_id=agent_id):
                source = self.json_file("subagent-hook.json", {
                    "session_id": "session-a", "prompt_id": "turn-a",
                    "hook_event_name": "PreToolUse", "effort": {"level": "high"},
                    "agent_id": agent_id,
                })
                result = self.capture(source, "claude-code", source_kind="claude-hook")
                self.assertEqual(result["native_reasoning"], {})
                self.assertEqual(result["unavailable"]["effort"], "identity_mismatch")

    def test_claude_missing_identity_is_distinct_from_mismatch(self):
        for kind in ("claude-statusline", "claude-hook", "claude-request"):
            for field in ("session_id", "prompt_id"):
                for value in (None, "ABSENT", "other", "", False):
                    with self.subTest(kind=kind, field=field, value=value):
                        row = {"session_id": "session-a", "prompt_id": "turn-a",
                               "model": {"id": "claude-opus-4-6"}, "effort": {"level": "high"},
                               "hook_event_name": "PreToolUse", "request": {"model": "claude-opus-4-6"}}
                        if value == "ABSENT":
                            del row[field]
                        else:
                            row[field] = value
                        result = self.capture(self.json_file("identity.json", row), "claude-code", source_kind=kind)
                        expected = "missing_identity" if value in (None, "ABSENT") else "identity_mismatch"
                        self.assertEqual(result["unavailable"]["model"], expected)
                        self.assertEqual(result["unavailable"]["effort"], expected)
                        self.assertEqual(result["native_reasoning"], {})
                        runtime.render(result)

    def test_codex_absent_or_null_session_id_is_missing_identity(self):
        for payload in ({}, {"id": None}):
            with self.subTest(payload=payload):
                source = self.root / "missing-session.jsonl"
                source.write_text(json.dumps({"type": "session_meta", "payload": payload}) + "\n" +
                                  json.dumps({"type": "turn_context", "payload": {
                                      "turn_id": "turn-a", "model": "gpt-6-sol", "effort": "high"}}) + "\n")
                result = self.capture(source)
                self.assertEqual(result["unavailable"]["model"], "missing_identity")
                self.assertEqual(result["unavailable"]["reasoning_effort"], "missing_identity")

    def test_opus45_effort_and_manual_budget_survive_capture_and_replay(self):
        # https://platform.claude.com/docs/en/build-with-claude/effort#effort-with-thinking
        source = self.json_file("opus45-request.json", {
            "session_id": "session-a", "prompt_id": "turn-a", "request": {
                "model": "claude-opus-4-5", "output_config": {"effort": "medium"},
                "thinking": {"type": "enabled", "budget_tokens": 4096},
            }})
        result = self.capture(source, "claude-code", source_kind="claude-request")
        expected = {"effort": "medium", "thinking_type": "enabled", "budget_tokens": 4096}
        self.assertEqual(result["native_reasoning"], expected)
        target = self.root / "opus45-capture.json"
        runtime.save_snapshot(result, target)
        source.unlink()
        saved = runtime.load_snapshot(target, "session-a", "turn-a", "claude-code")
        self.assertEqual(saved["native_reasoning"], expected)
        log = runtime.render(saved, "log")
        self.assertEqual(log, runtime.render(saved, "jira"))
        self.assertIn("budget_tokens: 4096\n", log)
        self.assertFalse(any(line.startswith("Effort:") for line in log.splitlines()))

    def test_per_message_effort_overrides_top_level_and_persists(self):
        for top_level in ({"output_config": {"effort": "high"}}, {}):
            with self.subTest(top_level=top_level):
                source = self.json_file("message-effort.json", {
                    "session_id": "session-a", "prompt_id": "turn-a", "request": {
                        "model": "claude-opus-5-5", **top_level,
                        "messages": [
                            {"role": "system", "content": [], "output_config": {"effort": "low"}},
                            {"role": "user", "content": "PRIVATE_PROMPT"},
                            {"role": "assistant", "content": "PRIVATE_REPLY"},
                            {"role": "system", "content": "", "output_config": {"effort": "medium"}},
                            {"role": "user", "content": "PRIVATE_PROMPT"},
                            {"role": "assistant", "content": "PRIVATE_REPLY"},
                            {"role": "user", "content": "PRIVATE_PROMPT"},
                        ]}})
                result = self.capture(source, "claude-code", source_kind="claude-request")
                self.assertEqual(result["native_reasoning"]["effort"], "medium")
                self.assertNotIn("PRIVATE", runtime.render(result, "json"))
                target = self.root / ("message-capture-with-top.json" if top_level else "message-capture-no-top.json")
                runtime.save_snapshot(result, target)
                source.unlink()
                saved = runtime.load_snapshot(target, "session-a", "turn-a", "claude-code")
                self.assertEqual(runtime.render(saved, "log"), runtime.render(saved, "jira"))
                self.assertIn("Effort: medium\n", runtime.render(saved))

    def test_per_message_effort_waits_for_a_following_user_turn(self):
        for first_override in (False, True):
            messages = []
            if first_override:
                messages.append({"role": "system", "content": [], "output_config": {"effort": "low"}})
            messages += [
                {"role": "user", "content": "PRIVATE_PROMPT"},
                {"role": "assistant", "content": "PRIVATE_REPLY"},
                {"role": "system", "content": [], "output_config": {"effort": "medium"}},
            ]
            source = self.json_file("pending-effort.json", {
                "session_id": "session-a", "prompt_id": "turn-a", "request": {
                    "model": "claude-opus-5-5", "output_config": {"effort": "high"}, "messages": messages}})
            with self.subTest(first_override=first_override):
                result = self.capture(source, "claude-code", source_kind="claude-request")
                self.assertEqual(result["native_reasoning"]["effort"], "low" if first_override else "high")

    def test_malformed_message_effort_never_falls_back_to_top_level(self):
        invalid_messages = [None, {}, [None], [{"role": "unknown"}],
            [{"role": "system", "content": [], "output_config": None}],
            [{"role": "system", "content": [], "output_config": {}}],
            [{"role": "system", "content": [], "output_config": {"effort": []}}],
            [{"role": "assistant", "content": [], "output_config": {"effort": "low"}}],
            [{"role": "system", "content": "PRIVATE_TEXT", "output_config": {"effort": "low"}}],
        ]
        for messages in invalid_messages:
            with self.subTest(messages=messages):
                source = self.json_file("invalid-message-effort.json", {
                    "session_id": "session-a", "prompt_id": "turn-a", "request": {
                        "model": "claude-opus-5-5", "output_config": {"effort": "high"},
                        "thinking": {"type": "adaptive"}, "messages": messages}})
                result = self.capture(source, "claude-code", source_kind="claude-request")
                self.assertNotIn("effort", result["native_reasoning"])
                self.assertEqual(result["unavailable"]["effort"], "invalid_metadata")
                self.assertEqual(result["model"], "claude-opus-5-5")
                self.assertEqual(result["native_reasoning"]["thinking_type"], "adaptive")
                self.assertNotIn("PRIVATE", runtime.render(result, "json"))

    def test_claude_invalid_native_values_never_become_observed(self):
        source = self.json_file("request.json", {
            "session_id": "session-a", "prompt_id": "turn-a", "request": {
                "model": "claude-opus-4-6", "thinking": {"type": "enabled", "budget_tokens": True},
                "output_config": {"effort": "ultracode"}}})
        result = self.capture(source, "claude-code", source_kind="claude-request")
        self.assertNotIn("effort", result["native_reasoning"])
        self.assertNotIn("budget_tokens", result["native_reasoning"])
        self.assertEqual(result["model"], "claude-opus-4-6")
        self.assertEqual(result["unavailable"]["budget_tokens"], "invalid_metadata")

    def test_saved_claude_controls_must_match_their_source_and_mode(self):
        source = self.json_file("manual.json", {
            "session_id": "session-a", "prompt_id": "turn-a", "request": {
                "model": "claude-opus-4-6", "thinking": {"type": "enabled", "budget_tokens": 0}}})
        valid = self.capture(source, "claude-code", source_kind="claude-request")
        for change in ("adaptive", "statusline", "scope", "enabled_flag"):
            snapshot = json.loads(json.dumps(valid))
            if change == "adaptive":
                snapshot["native_reasoning"]["thinking_type"] = "adaptive"
            elif change == "statusline":
                snapshot["provenance"].update(source_kind="claude-statusline", model_scope="session")
            elif change == "scope":
                snapshot["provenance"]["model_scope"] = "session"
            else:
                snapshot["native_reasoning"]["thinking_enabled"] = True
            with self.subTest(change=change), self.assertRaises(runtime.MetadataError):
                runtime.render(snapshot)

    def test_saved_claude_effort_requires_exactly_one_value_or_reason(self):
        source = self.json_file("statusline.json", {
            "session_id": "session-a", "prompt_id": "turn-a",
            "model": {"id": "claude-opus-4-6"}, "effort": {"level": "high"}})
        result = self.capture(source, "claude-code")
        for change in ("neither", "both"):
            with self.subTest(change=change):
                snapshot = json.loads(json.dumps(result))
                if change == "neither":
                    del snapshot["native_reasoning"]["effort"]
                else:
                    snapshot["unavailable"]["effort"] = "missing_metadata"
                with self.assertRaisesRegex(runtime.MetadataError, "^invalid_snapshot$"):
                    runtime.load_snapshot(self.json_file("invalid-effort.json", snapshot), "session-a", "turn-a", "claude-code")

    def test_saved_observations_require_a_positive_source_line(self):
        sources = [
            self.capture(self.codex_file({"turn_id": "turn-a", "model": "gpt-6-sol"})),
            self.capture(self.codex_file({"turn_id": "turn-a", "effort": "high"})),
            self.capture(self.json_file("hook.json", {
                "session_id": "session-a", "prompt_id": "turn-a", "hook_event_name": "PreToolUse",
                "effort": {"level": "high"}}), "claude-code", source_kind="claude-hook"),
        ]
        for result in sources:
            with self.subTest(model=result["model"], native=result["native_reasoning"]):
                result["provenance"]["source_line"] = None
                with self.assertRaisesRegex(runtime.MetadataError, "^invalid_snapshot$"):
                    runtime.load_snapshot(self.json_file("invalid-line.json", result), "session-a", "turn-a", result["host"])

    def test_cli_capture_and_both_projections_reuse_the_same_snapshot(self):
        source = self.codex_file({"turn_id": "turn-a", "model": "gpt-6-sol", "effort": "high"})
        snapshot = self.root / "capture.json"
        common = ["--host", "codex", "--session-id", "session-a", "--turn-id", "turn-a", "--snapshot", str(snapshot)]
        capture = subprocess.run([sys.executable, str(SCRIPT), "capture", "--source", str(source), *common], text=True, capture_output=True)
        self.assertEqual(capture.returncode, 0, capture.stderr)
        source.unlink()
        projections = [subprocess.run([sys.executable, str(SCRIPT), "render", *common, "--format", mode], text=True, capture_output=True) for mode in ("log", "jira")]
        self.assertEqual([item.returncode for item in projections], [0, 0])
        self.assertEqual(projections[0].stdout, projections[1].stdout)
        wrong = subprocess.run([sys.executable, str(SCRIPT), "render", *common, "--turn-id", "wrong"], text=True, capture_output=True)
        self.assertEqual(wrong.returncode, 2)
        self.assertEqual(wrong.stdout, "")

    def test_cli_render_requires_matching_host_before_emitting_metadata(self):
        result = self.capture(self.codex_file({"turn_id": "turn-a", "model": "gpt-6-sol", "effort": "high"}))
        snapshot = self.root / "PRIVATE_SNAPSHOT.json"
        runtime.save_snapshot(result, snapshot)
        common = [sys.executable, str(SCRIPT), "render", "--session-id", "session-a",
                  "--turn-id", "turn-a", "--snapshot", str(snapshot)]
        for mode in ("log", "jira", "json"):
            for host_args in ([], ["--host", "claude-code"]):
                with self.subTest(mode=mode, host_args=host_args):
                    rejected = subprocess.run([*common, "--format", mode, *host_args], text=True, capture_output=True)
                    self.assertEqual(rejected.returncode, 2)
                    self.assertEqual(rejected.stdout, "")
                    self.assertNotIn(str(snapshot), rejected.stderr)
                    self.assertNotIn("gpt-6-sol", rejected.stderr)
                    self.assertIn("snapshot_identity_mismatch" if host_args else "--host", rejected.stderr)

    def test_snapshot_loader_requires_an_explicit_valid_matching_host(self):
        result = self.capture(self.codex_file({"turn_id": "turn-a", "model": "gpt-6-sol", "effort": "high"}))
        snapshot = self.root / "capture.json"
        runtime.save_snapshot(result, snapshot)
        with self.assertRaises(TypeError):
            runtime.load_snapshot(snapshot, "session-a", "turn-a")
        for host in (None, "", [], "unknown"):
            with self.subTest(host=host), self.assertRaisesRegex(runtime.MetadataError, "^invalid_arguments$"):
                runtime.load_snapshot(snapshot, "session-a", "turn-a", host)
        with self.assertRaisesRegex(runtime.MetadataError, "^snapshot_identity_mismatch$"):
            runtime.load_snapshot(snapshot, "session-a", "turn-a", "claude-code")
        self.assertEqual(runtime.load_snapshot(snapshot, "session-a", "turn-a", "codex"), result)

    def test_malformed_snapshot_types_fail_with_fixed_errors(self):
        valid = self.capture(self.codex_file({"turn_id": "turn-a", "model": "gpt-6-sol", "effort": "high"}))
        changes = [
            {"host": []}, {"model": {}}, {"reasoning_effort": []},
            {"captured_at": []}, {"native_reasoning": {"effort": []}},
            {"unavailable": {"model": {"PRIVATE": "TOKEN"}}},
            {"provenance": {"source_kind": {}, "source_line": 1, "model_scope": "turn"}},
            {"provenance": {"source_kind": "codex-session", "source_line": 1, "model_scope": []}},
        ]
        for change in changes:
            with self.subTest(change=change):
                source = self.json_file("invalid-snapshot.json", {**valid, **change})
                with self.assertRaisesRegex(runtime.MetadataError, "^invalid_snapshot$"):
                    runtime.load_snapshot(source, "session-a", "turn-a", "codex")

    def test_duplicate_json_keys_or_multiple_session_headers_are_not_accepted(self):
        source = self.root / "duplicate.jsonl"
        source.write_text('{"type":"session_meta","payload":{"id":"session-a","id":"other"}}\n', encoding="utf-8")
        self.assertEqual(self.capture(source)["unavailable"]["model"], "malformed_source")
        header = '{"type":"session_meta","payload":{"id":"session-a"}}\n'
        source.write_text(header + header, encoding="utf-8")
        self.assertEqual(self.capture(source)["unavailable"]["model"], "ambiguous_identity")

    def test_identical_context_duplicates_are_consistent_and_keep_first_provenance(self):
        context = {"turn_id": "turn-a", "model": "gpt-6-sol", "effort": "high"}
        result = self.capture(self.codex_file(context, context))
        self.assertEqual(result["model"], "gpt-6-sol")
        self.assertEqual(result["provenance"]["source_line"], 2)

    def test_nonregular_sources_never_block(self):
        pipe = self.root / "input-pipe"
        os.mkfifo(pipe)
        for path in (pipe, self.root):
            with self.subTest(path=path.name):
                self.assertEqual(self.capture(path)["unavailable"]["model"], "source_unavailable")
                with self.assertRaises(runtime.MetadataError):
                    runtime.load_snapshot(path, "session-a", "turn-a", "codex")

    def test_malformed_source_and_snapshot_paths_have_fixed_errors(self):
        paths = [str(self.root / "PRIVATE\0PATH"), str(self.root / "PRIVATE\ud800PATH"),
                 None, False, 0, [], {}, b"PRIVATE_PATH"]
        for path in paths:
            with self.subTest(operation="source", path=path):
                result = self.capture(path)
                self.assertEqual(result["unavailable"]["model"], "source_unavailable")
                self.assertNotIn("PRIVATE", runtime.render(result, "json"))
            with self.subTest(operation="snapshot", path=path):
                with self.assertRaisesRegex(runtime.MetadataError, "^snapshot_read_failed$"):
                    runtime.load_snapshot(path, "session-a", "turn-a", "codex")

    def test_malformed_snapshot_targets_leave_no_files_and_valid_retry_succeeds(self):
        result = self.capture(self.codex_file({"turn_id": "turn-a", "model": "gpt-6-sol", "effort": "high"}))
        before = set(self.root.iterdir())
        paths = [str(self.root / "PRIVATE\0TARGET"), str(self.root / "PRIVATE\ud800TARGET"),
                 str(self.root / "PRIVATE\0DIR" / "capture.json"),
                 str(self.root / "PRIVATE\ud800DIR" / "capture.json"), None, False, 0, [], {}, b"PRIVATE_PATH"]
        for path in paths:
            with self.subTest(path=path):
                with self.assertRaisesRegex(runtime.MetadataError, "^snapshot_write_failed$"):
                    runtime.save_snapshot(result, path)
                self.assertEqual(set(self.root.iterdir()), before)
        target = self.root / "capture.json"
        runtime.save_snapshot(result, target)
        self.assertEqual(runtime.load_snapshot(target, "session-a", "turn-a", "codex"), result)

    def test_cli_main_malformed_paths_do_not_emit_paths_models_or_tracebacks(self):
        source = self.codex_file({"turn_id": "turn-a", "model": "gpt-6-sol", "effort": "high"})
        common = ["--host", "codex", "--session-id", "session-a", "--turn-id", "turn-a"]
        before = set(self.root.iterdir())
        for malformed in (str(self.root / "PRIVATE\0PATH"), str(self.root / "PRIVATE\ud800PATH")):
            for command, reason in (("capture", "snapshot_write_failed"), ("render", "snapshot_read_failed")):
                with self.subTest(command=command, malformed=malformed):
                    argv = [command, *common, "--snapshot", malformed]
                    if command == "capture":
                        argv += ["--source", str(source)]
                    stdout, stderr = io.StringIO(), io.StringIO()
                    with redirect_stdout(stdout), redirect_stderr(stderr):
                        status = runtime.main(argv)
                    self.assertEqual(status, 2)
                    self.assertEqual(stdout.getvalue(), "")
                    self.assertEqual(stderr.getvalue(), f"runtime_metadata_error: {reason}\n")
                    self.assertEqual(set(self.root.iterdir()), before)
        target = self.root / "unavailable.json"
        stdout, stderr = io.StringIO(), io.StringIO()
        with redirect_stdout(stdout), redirect_stderr(stderr):
            status = runtime.main(["capture", *common, "--source", str(self.root / "PRIVATE\0SOURCE"),
                                   "--snapshot", str(target)])
        self.assertEqual(status, 0)
        self.assertEqual(stderr.getvalue(), "")
        self.assertNotIn("PRIVATE", stdout.getvalue())
        self.assertNotIn("gpt-6-sol", stdout.getvalue())
        self.assertEqual(json.loads(stdout.getvalue())["unavailable"]["model"], "source_unavailable")

    def test_path_error_handling_preserves_metadata_error_reasons(self):
        source = self.root / "malformed.json"
        source.write_text("{")
        self.assertEqual(self.capture(source)["unavailable"]["model"], "malformed_source")
        with self.assertRaisesRegex(runtime.MetadataError, "^malformed_source$"):
            runtime.load_snapshot(source, "session-a", "turn-a", "codex")
        source.write_text("{}")
        with self.assertRaisesRegex(runtime.MetadataError, "^invalid_snapshot$"):
            runtime.load_snapshot(source, "session-a", "turn-a", "codex")
        with self.assertRaisesRegex(runtime.MetadataError, "^invalid_snapshot$"):
            runtime.save_snapshot({}, self.root / "unused.json")

    def test_invalid_claude_container_types_are_unavailable(self):
        for fields in ({"model": []}, {"effort": []}, {"thinking": []}):
            source = self.json_file("invalid-statusline.json", {
                "session_id": "session-a", "prompt_id": "turn-a",
                "model": {"id": "claude-opus-4-6"}, "effort": {"level": "high"}, **fields})
            result = self.capture(source, "claude-code")
            self.assertIn("invalid_metadata", result["unavailable"].values())
            runtime.render(result)


if __name__ == "__main__":
    unittest.main()
