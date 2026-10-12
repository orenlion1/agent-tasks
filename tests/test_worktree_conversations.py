from datetime import datetime
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


SCRIPT = Path(__file__).resolve().parents[1] / "docs" / "research" / "worktree-conversations.sh"
SESSION_DATE = "2026/10/12"
ROOT_ID = "11111111-1111-4111-8111-a11111111111"
SECOND_ID = "22222222-2222-4222-8222-a22222222222"
CHILD_ID = "33333333-3333-4333-8333-a33333333333"
OTHER_ID = "44444444-4444-4444-8444-a44444444444"
BRANCH = "feature/test-scope"
ORIGIN = "git@github.com:example/test-repo.git"
METRICS = ("input_tokens", "output_tokens", "cached_input_tokens", "total_tokens",
           "model_context_window", "last_input_tokens", "last_total_tokens",
           "input_capacity_percent", "total_capacity_percent")


class WorktreeConversationsTest(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.directory = Path(temporary.name)
        self.worktree = self.directory / "worktree"
        self.worktree.mkdir()
        self.git("init", "-q", "-b", BRANCH)
        self.git("remote", "add", "origin", ORIGIN)
        self.codex_home = self.directory / "codex"
        self.sessions = self.codex_home / "sessions" / SESSION_DATE
        self.sessions.mkdir(parents=True)
        self.external_calls = self.directory / "external-calls.jsonl"
        binary_directory = self.directory / "bin"
        binary_directory.mkdir()
        for name in ("gcx", "agento11y"):
            tripwire = binary_directory / name
            tripwire.write_text(
                f"#!{sys.executable}\n"
                "import json, os, sys\n"
                "with open(os.environ['TEST_EXTERNAL_CALLS'], 'a') as stream:\n"
                "    stream.write(json.dumps(sys.argv) + '\\n')\n"
                "print('External CLI must not run', file=sys.stderr)\n"
                "sys.exit(99)\n", encoding="utf-8",
            )
            tripwire.chmod(0o755)
        self.environment = os.environ.copy()
        self.environment.update(
            CODEX_HOME=str(self.codex_home),
            PATH=str(binary_directory) + os.pathsep + self.environment["PATH"],
            TEST_EXTERNAL_CALLS=str(self.external_calls),
        )

    def git(self, *args, cwd=None):
        return subprocess.run(
            ["git", "-C", str(cwd or self.worktree), *args],
            capture_output=True, text=True, check=True, timeout=10,
        )

    def write_record(self, name, record):
        path = self.sessions / (name + ".jsonl")
        path.write_text(json.dumps(record) + "\n", encoding="utf-8")
        return path

    def write_session(self, name, conversation_id=ROOT_ID, *, session_id=None, cwd=None,
                      branch=BRANCH, repository_url=ORIGIN):
        payload = {
            "id": conversation_id,
            "cwd": str(self.worktree if cwd is None else cwd),
            "git": {"branch": branch, "repository_url": repository_url},
        }
        if session_id is not None:
            payload["session_id"] = session_id
        return self.write_record(name, {"type": "session_meta", "payload": payload})

    def append_usage(self, path, *, total=None, last=None, window=10000,
                     timestamp="2026-10-12T15:20:10Z", info=None):
        if info is None:
            info = {
                "total_token_usage": total if total is not None else {
                    "input_tokens": 10000, "cached_input_tokens": 6500,
                    "output_tokens": 2000, "total_tokens": 12000,
                },
                "last_token_usage": last if last is not None else {
                    "input_tokens": 2000, "output_tokens": 150, "total_tokens": 2150,
                },
                "model_context_window": window,
            }
        record = {"timestamp": timestamp, "type": "event_msg",
                  "payload": {"type": "token_count", "info": info}}
        with path.open("a", encoding="utf-8") as stream:
            stream.write(json.dumps(record) + "\n")

    def run_script(self, *, worktree=None, output="jsonl", default_folder=False):
        command = ["bash", str(SCRIPT)]
        if not default_folder:
            command += [str(worktree or self.worktree), SESSION_DATE]
        if output is not None:
            command += ["--output", output]
        result = subprocess.run(
            command, cwd=worktree or self.worktree, env=self.environment,
            capture_output=True, text=True, check=False, timeout=10,
        )
        self.assertFalse(self.external_calls.exists(), "External CLI was invoked")
        return result

    def rows(self, result):
        self.assertEqual(0, result.returncode, result.stderr)
        return [json.loads(line) for line in result.stdout.splitlines()]

    def test_reports_latest_cumulative_snapshot_without_summing(self):
        path = self.write_session("01-root")
        self.append_usage(path, total={"input_tokens": 1000, "cached_input_tokens": 600,
                                      "output_tokens": 200, "total_tokens": 1200},
                          timestamp="2026-10-12T15:10:10Z")
        self.append_usage(path)

        row, = self.rows(self.run_script())

        self.assertEqual(ROOT_ID, row["conversation_id"])
        self.assertEqual((10000, 2000, 6500, 12000),
                         tuple(row[key] for key in METRICS[:4]))
        self.assertEqual(10000, row["model_context_window"])
        self.assertEqual(2000, row["last_input_tokens"])
        self.assertEqual(2150, row["last_total_tokens"])
        self.assertAlmostEqual(20.0, row["input_capacity_percent"])
        self.assertAlmostEqual(21.5, row["total_capacity_percent"])
        self.assertEqual("2026-10-12T15:20:10Z", row["usage_timestamp"])
        self.assertEqual(path.resolve(), Path(row["local_path"]).resolve())

    def test_child_transcripts_are_excluded_even_when_sorted_first(self):
        child = self.write_session("01-child", CHILD_ID, session_id=ROOT_ID)
        self.append_usage(child, total={"input_tokens": 999999, "total_tokens": 999999})
        root = self.write_session("02-root", ROOT_ID, session_id=ROOT_ID)
        self.append_usage(root)
        duplicate = self.write_session("03-root-copy", ROOT_ID, session_id=ROOT_ID)
        self.append_usage(duplicate)

        row, = self.rows(self.run_script())

        self.assertEqual(ROOT_ID, row["conversation_id"])
        self.assertEqual(10000, row["input_tokens"])
        self.assertNotEqual(child.resolve(), Path(row["local_path"]).resolve())

    def test_legacy_root_without_session_id_is_included(self):
        self.write_session("01-legacy")
        row, = self.rows(self.run_script())
        self.assertEqual(ROOT_ID, row["conversation_id"])

    def test_explicit_subagent_sources_are_excluded_for_legacy_and_equal_ids(self):
        self.append_usage(self.write_session("01-root"))
        sources = (
            {"thread_source": "subagent"},
            {"source": "subagent"},
            {"source": {"subagent": {"thread_spawn": {"parent_thread_id": ROOT_ID}}}},
        )
        for index, source in enumerate(sources):
            for has_session_id in (False, True):
                identifier = f"55555555-5555-4555-8555-{2 * index + int(has_session_id):012d}"
                payload = {
                    "id": identifier,
                    "cwd": str(self.worktree),
                    "git": {"branch": BRANCH, "repository_url": ORIGIN},
                    **source,
                }
                if has_session_id:
                    payload["session_id"] = identifier
                path = self.write_record(
                    f"02-subagent-{index}-{int(has_session_id)}",
                    {"type": "session_meta", "payload": payload},
                )
                self.append_usage(path, total={"input_tokens": 999999, "total_tokens": 999999})

        row, = self.rows(self.run_script())

        self.assertEqual(ROOT_ID, row["conversation_id"])
        self.assertEqual(10000, row["input_tokens"])

    def test_subfolders_match_same_worktree_and_sibling_worktree_is_excluded(self):
        alias = self.directory / "worktree-alias"
        alias.symlink_to(self.worktree, target_is_directory=True)
        subfolder = self.worktree / "child"
        subfolder.mkdir()
        sibling = self.directory / "worktree-sibling"
        self.git("worktree", "add", "--orphan", "-b", "feature/sibling", str(sibling))
        self.write_session("01-root", cwd=alias)
        self.write_session("02-subfolder", SECOND_ID, cwd=subfolder)
        self.write_session("03-sibling", CHILD_ID, cwd=sibling)
        self.write_record("04-other-record", {
            "type": "turn_context", "payload": {"id": OTHER_ID, "cwd": str(alias)},
        })

        rows = self.rows(self.run_script(worktree=subfolder))

        self.assertEqual([ROOT_ID, SECOND_ID], [row["conversation_id"] for row in rows])

    def test_nested_git_repository_is_excluded(self):
        nested = self.worktree / "nested-repo"
        nested.mkdir()
        self.git("init", "-q", "-b", BRANCH, cwd=nested)
        self.git("remote", "add", "origin", ORIGIN, cwd=nested)
        self.write_session("01-root")
        self.write_session("02-nested", SECOND_ID, cwd=nested)

        row, = self.rows(self.run_script())

        self.assertEqual(ROOT_ID, row["conversation_id"])

    def test_other_local_branch_and_repository_are_excluded(self):
        self.write_session("01-root")
        self.write_session("02-other-branch", SECOND_ID, branch="feature/other")
        self.write_session("03-other-repo", CHILD_ID,
                           repository_url="git@github.com:example/other-repo.git")

        row, = self.rows(self.run_script())

        self.assertEqual(ROOT_ID, row["conversation_id"])

    def test_https_session_repository_matches_ssh_origin(self):
        self.write_session("01-https", repository_url="https://github.com/example/test-repo.git")
        row, = self.rows(self.run_script())
        self.assertEqual(ROOT_ID, row["conversation_id"])

    def test_non_object_metadata_is_skipped_with_diagnostic(self):
        self.write_record("01-array-record", [])
        self.write_record("02-array-payload", {"type": "session_meta", "payload": []})
        self.write_record("03-null-payload", {"type": "session_meta", "payload": None})
        self.write_session("04-valid")

        result = self.run_script()
        row, = self.rows(result)

        self.assertEqual(ROOT_ID, row["conversation_id"])
        self.assertIn("Skipping invalid metadata", result.stderr)
        self.assertNotIn("Traceback", result.stderr)

    def test_no_token_records_keeps_row_with_unavailable_metrics(self):
        self.write_session("01-root")
        row, = self.rows(self.run_script())
        for metric in METRICS:
            with self.subTest(metric=metric):
                self.assertIsNone(row[metric])
        self.assertIsNone(row["usage_timestamp"])

    def test_invalid_utf8_metadata_preserves_valid_row_and_returns_failure(self):
        (self.sessions / "01-invalid-utf8.jsonl").write_bytes(b"\xff\n")
        self.append_usage(self.write_session("02-valid"))

        result = self.run_script()
        row, = [json.loads(line) for line in result.stdout.splitlines()]

        self.assertEqual(ROOT_ID, row["conversation_id"])
        self.assertEqual(10000, row["input_tokens"])
        self.assertNotEqual(0, result.returncode)
        self.assertIn("Cannot read local transcript", result.stderr)

    def test_null_missing_or_invalid_metrics_remain_unavailable(self):
        path = self.write_session("01-root")
        self.append_usage(path, total={"input_tokens": None, "cached_input_tokens": -1,
                                      "output_tokens": True},
                          last={"input_tokens": None, "total_tokens": -1}, window=None)
        row, = self.rows(self.run_script())
        for metric in METRICS:
            with self.subTest(metric=metric):
                self.assertIsNone(row[metric])

    def test_digit_string_metrics_are_supported(self):
        path = self.write_session("01-root")
        self.append_usage(path, total={"input_tokens": "100", "cached_input_tokens": "20",
                                      "output_tokens": "50", "total_tokens": "150"},
                          last={"input_tokens": "40", "output_tokens": "10",
                                "total_tokens": "50"}, window="200")
        row, = self.rows(self.run_script())
        self.assertEqual((100, 50, 20, 150), tuple(row[key] for key in METRICS[:4]))
        self.assertEqual(200, row["model_context_window"])
        self.assertAlmostEqual(20.0, row["input_capacity_percent"])
        self.assertAlmostEqual(25.0, row["total_capacity_percent"])

    def test_boolean_float_nonfinite_and_non_ascii_metrics_are_unavailable(self):
        path = self.write_session("01-root")
        for value in (True, 1.0, float("nan"), float("inf"), "١", "-1"):
            with self.subTest(value=value):
                self.append_usage(
                    path, total={key: value for key in METRICS[:4]},
                    last={"input_tokens": value, "total_tokens": value}, window=value,
                )

                row, = self.rows(self.run_script())

                for metric in METRICS:
                    self.assertIsNone(row[metric], metric)

    def test_missing_latest_snapshot_fields_are_not_borrowed(self):
        path = self.write_session("01-root")
        self.append_usage(path)
        self.append_usage(path, info={"total_token_usage": {"input_tokens": 20000}},
                          timestamp="2026-10-12T15:30:10Z")
        row, = self.rows(self.run_script())
        self.assertEqual(20000, row["input_tokens"])
        for metric in METRICS[1:]:
            with self.subTest(metric=metric):
                self.assertIsNone(row[metric])
        self.assertEqual("2026-10-12T15:30:10Z", row["usage_timestamp"])

    def test_null_info_event_does_not_replace_latest_valid_snapshot(self):
        path = self.write_session("01-root")
        self.append_usage(path)
        with path.open("a", encoding="utf-8") as stream:
            stream.write(json.dumps({"timestamp": "2026-10-12T15:30:10Z", "type": "event_msg",
                                     "payload": {"type": "token_count", "info": None}}) + "\n")
        row, = self.rows(self.run_script())
        self.assertEqual(10000, row["input_tokens"])
        self.assertEqual("2026-10-12T15:20:10Z", row["usage_timestamp"])

    def test_zero_context_window_makes_percentages_unavailable(self):
        path = self.write_session("01-root")
        self.append_usage(path, window=0)
        row, = self.rows(self.run_script())
        self.assertEqual(0, row["model_context_window"])
        self.assertIsNone(row["input_capacity_percent"])
        self.assertIsNone(row["total_capacity_percent"])

    def test_default_table_formats_usage_columns_and_unavailable_values(self):
        self.append_usage(self.write_session("01-root"))
        self.write_session("02-no-usage", SECOND_ID)

        result = self.run_script(output=None)

        self.assertEqual(0, result.returncode, result.stderr)
        for header in ("Conversation", "Input", "Output", "Cached", "Total", "Context window",
                       "Last input", "Last total", "Input %", "Capacity used %"):
            self.assertIn(header, result.stdout)
        self.assertIn(ROOT_ID, result.stdout)
        self.assertIn(SECOND_ID, result.stdout)
        self.assertRegex(result.stdout, r"20(?:\.0+)?%")
        self.assertRegex(result.stdout, r"21\.5(?:0+)?%")
        self.assertIn("unavailable", result.stdout.lower())

    def test_default_folder_uses_current_worktree_from_subfolder(self):
        subfolder = self.worktree / "nested"
        subfolder.mkdir()
        self.sessions = self.codex_home / "sessions" / datetime.now().strftime("%Y/%m/%d")
        self.sessions.mkdir(parents=True, exist_ok=True)
        self.write_session("01-root")

        row, = self.rows(self.run_script(worktree=subfolder, default_folder=True))

        self.assertEqual(ROOT_ID, row["conversation_id"])


if __name__ == "__main__":
    unittest.main()
