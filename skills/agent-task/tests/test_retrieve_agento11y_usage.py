#!/usr/bin/env python3
"""Behavioral tests for scoped, retrying AgentO11y usage retrieval."""

import importlib.util
import json
from pathlib import Path
import subprocess
import unittest
from unittest.mock import patch


SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "retrieve_agento11y_usage.py"
spec = importlib.util.spec_from_file_location("retrieve_agento11y_usage", SCRIPT)
retrieval = importlib.util.module_from_spec(spec)
spec.loader.exec_module(retrieval)
SESSION = "01a10000-0000-7000-8000-a00000000011"


def response(data=None, *, exit_code=0, error=""):
    return subprocess.CompletedProcess([], exit_code, json.dumps(data), error)


class RetrievalTest(unittest.TestCase):
    def test_doctor_retries_transient_failure_before_reading_user_tag(self):
        calls = []

        def runner(command, **kwargs):
            calls.append(command)
            if len(calls) <= 5:
                return response(exit_code=1, error="HTTP 502")
            return response({"config": {"tags": {"user": "another-valid-user"}}})

        self.assertEqual(
            "another-valid-user",
            retrieval.effective_user_tag(runner=runner, sleeper=lambda _: None),
        )
        self.assertEqual(6, len(calls))
        self.assertTrue(all(call == ["agento11y", "doctor", "--json"] for call in calls))

    def test_five_retries_after_initial_transient_failure(self):
        calls = []
        delays = []

        def runner(command, **kwargs):
            calls.append(command)
            return response(exit_code=1, error="HTTP 502") if len(calls) <= 5 else response([])

        self.assertEqual([], retrieval.run_json_with_retry(
            ["gcx", "agento11y", "conversations", "search"],
            runner=runner, sleeper=delays.append))
        self.assertEqual(6, len(calls))
        self.assertEqual([0.5, 1, 2, 4, 8], delays)

    def test_exhaustion_is_sanitized_and_bounded(self):
        calls = []

        def runner(command, **kwargs):
            calls.append(command)
            return response(exit_code=1, error="HTTP 502 secret=do-not-repeat")

        with self.assertRaisesRegex(retrieval.RetrievalError, "six attempts") as caught:
            retrieval.run_json_with_retry(["gcx"], runner=runner, sleeper=lambda _: None)
        self.assertNotIn("secret", str(caught.exception))
        self.assertEqual(6, len(calls))

    def test_other_server_errors_are_transient(self):
        calls = []

        def runner(command, **kwargs):
            calls.append(command)
            return response(exit_code=1, error="HTTP 501") if len(calls) == 1 else response([])

        self.assertEqual([], retrieval.run_json_with_retry(
            ["gcx"], runner=runner, sleeper=lambda _: None))
        self.assertEqual(2, len(calls))

    def test_auth_failure_does_not_retry(self):
        calls = []

        def runner(command, **kwargs):
            calls.append(command)
            return response(exit_code=1, error="HTTP 401 bearer secret")

        with self.assertRaises(retrieval.RetrievalError):
            retrieval.run_json_with_retry(["gcx"], runner=runner, sleeper=lambda _: None)
        self.assertEqual(1, len(calls))

    def test_known_conversation_can_appear_after_empty_scoped_search(self):
        calls = []
        tag = "another-valid-user"
        generation = {
            "generation_id": "generation-1", "started_at": "2026-09-25T12:27:30Z",
            "completed_at": "2026-09-25T12:28:00Z",
            "tags": {"user": tag, "cwd": "/private/worktree"},
            "model": {"provider": "openai", "name": "sample-model"},
            "usage": {"input_tokens": "9", "cache_read_input_tokens": "4",
                      "output_tokens": "3", "reasoning_tokens": "1", "total_tokens": "12"},
            "input": "private prompt", "output": "private completion",
        }

        def runner(command, **kwargs):
            calls.append(command)
            if command[:2] == ["agento11y", "doctor"]:
                return response({"config": {"tags": {"user": tag}}})
            if command[:3] == ["gcx", "config", "current-context"]:
                return subprocess.CompletedProcess([], 0, "sample-context\n", "")
            if "search" in command:
                search_count = sum("search" in call for call in calls)
                return response([] if search_count == 1 else [{"conversation_id": SESSION}])
            if "get" in command:
                return response({"conversation_id": SESSION, "generation_count": 1,
                                 "generations": [generation]})
            self.fail(f"unexpected command: {command}")

        result = retrieval.retrieve(
            "2026-09-25T12:20:00Z", "2026-09-25T14:00:00Z", SESSION,
            expected_cwd="/private/worktree", runner=runner, sleeper=lambda _: None,
        )
        searches = [command for command in calls if "search" in command]
        self.assertEqual(2, len(searches))
        self.assertIn('span.agento11y.tag.user = "another-valid-user"', searches[0])
        self.assertTrue(result["user_scope_verified"])
        self.assertTrue(result["cwd_scope_verified"])
        self.assertEqual("sample-context", result["context"])
        for command in (call for call in calls if "search" in call or "get" in call):
            self.assertEqual("sample-context", command[command.index("--context") + 1])
        self.assertEqual(9, result["generations"][0]["usage"]["input_tokens"])
        serialized = json.dumps(result)
        for private in (tag, "/private/worktree", "private prompt", "private completion"):
            self.assertNotIn(private, serialized)

    def test_explicit_context_routes_scoped_search_and_detail_without_global_change(self):
        calls = []

        def runner(command, **kwargs):
            calls.append(command)
            if command[:2] == ["agento11y", "doctor"]:
                return response({"config": {"tags": {"user": "verified-user"}}})
            if command[:4] == ["gcx", "agento11y", "conversations", "search"]:
                return response([{"conversation_id": SESSION}])
            if command[:4] == ["gcx", "agento11y", "conversations", "get"]:
                return response({"conversation_id": SESSION, "generation_count": 0,
                                 "generations": []})
            self.fail(f"unexpected command: {command}")

        result = retrieval.retrieve(
            "2026-09-25T12:20:00Z", "2026-09-25T14:00:00Z", SESSION,
            context="verified-export-context", runner=runner, sleeper=lambda _: None,
        )
        self.assertEqual("verified-export-context", result["context"])
        self.assertEqual(3, len(calls))
        for command in calls[1:]:
            self.assertEqual("verified-export-context", command[command.index("--context") + 1])
        self.assertIn('span.agento11y.tag.user = "verified-user"', calls[1])
        self.assertIn(SESSION, calls[2])

    def test_invalid_explicit_context_fails_before_any_request(self):
        for context in ("", "  ", "one\ntwo", "one\n", "one\rtwo", "one\u2028two", 7):
            with self.subTest(context=context), self.assertRaisesRegex(
                retrieval.RetrievalError, "context must be a nonempty single line"
            ):
                retrieval.retrieve(
                    "2026-09-25T12:20:00Z", "2026-09-25T14:00:00Z", SESSION,
                    context=context, runner=lambda *args, **kwargs: self.fail("unexpected request"),
                )

    def test_cli_passes_explicit_context_to_retrieval(self):
        argv = [str(SCRIPT), "--from", "2026-09-25T12:20:00Z",
                "--to", "2026-09-25T14:00:00Z", "--conversation-id", SESSION,
                "--context", "verified-export-context"]
        with patch.object(retrieval.sys, "argv", argv), \
             patch.object(retrieval, "retrieve", return_value={}) as retrieve, \
             patch("builtins.print"):
            self.assertEqual(0, retrieval.main())
        self.assertEqual("verified-export-context", retrieve.call_args.kwargs["context"])

    def test_wrong_user_detail_fails_closed_without_retry(self):
        calls = []

        def runner(command, **kwargs):
            calls.append(command)
            if command[:2] == ["agento11y", "doctor"]:
                return response({"config": {"tags": {"user": "expected-user"}}})
            if command[:3] == ["gcx", "config", "current-context"]:
                return subprocess.CompletedProcess([], 0, "sample-context\n", "")
            if "search" in command:
                return response([{"conversation_id": SESSION}])
            return response({"conversation_id": SESSION, "generation_count": 1,
                             "generations": [{"generation_id": "g-1", "tags": {"user": "other-user"}}]})

        with self.assertRaisesRegex(retrieval.RetrievalError, "user scope"):
            retrieval.retrieve("2026-09-25T12:20:00Z", "2026-09-25T14:00:00Z",
                               SESSION, runner=runner, sleeper=lambda _: None)
        self.assertEqual(1, sum("get" in command for command in calls))

    def test_unsafe_user_tag_never_reaches_gcx(self):
        calls = []

        def runner(command, **kwargs):
            calls.append(command)
            return response({"config": {"tags": {"user": 'user" escape'}}})

        with self.assertRaisesRegex(retrieval.RetrievalError, "unsafe"):
            retrieval.retrieve("2026-09-25T12:20:00Z", "2026-09-25T14:00:00Z",
                               SESSION, runner=runner, sleeper=lambda _: None)
        self.assertEqual(1, len(calls))

    def test_invalid_or_inconsistent_usage_is_rejected(self):
        base = {"generation_id": "g", "tags": {"user": "expected"}}
        for usage in ({"input_tokens": "9.5"},
                      {"input_tokens": "4", "cache_read_input_tokens": "5"},
                      {"output_tokens": "2", "reasoning_tokens": "3"}):
            with self.subTest(usage=usage), self.assertRaises(retrieval.RetrievalError):
                retrieval.safe_generation({**base, "usage": usage}, "expected", None)


if __name__ == "__main__":
    unittest.main()
