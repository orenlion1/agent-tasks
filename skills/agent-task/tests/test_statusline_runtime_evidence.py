#!/usr/bin/env python3
"""Behavior checks for the Claude Code statusline runtime-evidence writer."""

from datetime import datetime, timezone
import json
import os
from pathlib import Path
import stat
import subprocess
import sys
import tempfile
import unittest


SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "statusline_runtime_evidence.py"
CAPTURE = Path(__file__).resolve().parents[1] / "scripts" / "resolve_turn_runtime.py"
SESSION = "11111111-1111-4111-8111-a11111111111"
PROMPT = "550e8400-e29b-41d4-a716-a46655440000"


def payload(**overrides):
    """A statusline payload shaped like the documented contract."""
    value = {
        "cwd": "/private/work/repo",
        "session_id": SESSION,
        "prompt_id": PROMPT,
        "transcript_path": "/private/claude/projects/repo/session.jsonl",
        "model": {"id": "claude-opus-5-5", "display_name": "Opus"},
        "workspace": {"current_dir": "/private/work/repo", "project_dir": "/private/work/repo"},
        "context_window": {
            "context_window_size": 1_000_000,
            "current_usage": {"input_tokens": 2, "cache_creation_input_tokens": 71,
                              "cache_read_input_tokens": 158_801, "output_tokens": 2},
            "total_input_tokens": 158_874, "total_output_tokens": 2,
            "used_percentage": 42.5, "remaining_percentage": 57.5},
        "effort": {"level": "high"},
        "thinking": {"enabled": True},
    }
    value.update(overrides)
    return value


class StatuslineRuntimeEvidenceTest(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.config = self.root / "claude-config"

    # -- helpers ---------------------------------------------------------------

    def run_writer(self, text, config=None, home=None):
        environment = dict(os.environ)
        environment.pop("CLAUDE_CONFIG_DIR", None)
        if config is not None:
            environment["CLAUDE_CONFIG_DIR"] = str(config)
        if home is not None:
            environment["HOME"] = str(home)
        return subprocess.run(
            [sys.executable, str(SCRIPT)], input=text, capture_output=True, text=True,
            env=environment, cwd=str(self.root), timeout=60,
        )

    def written(self, config=None, session=SESSION, prompt=PROMPT):
        return (config or self.config) / "runtime" / session / f"{prompt}.json"

    def files_under(self, directory):
        return sorted(path.relative_to(directory).as_posix()
                      for path in directory.rglob("*") if path.is_file())

    # -- the happy path --------------------------------------------------------

    def test_stores_every_host_field_unchanged_as_one_json_object(self):
        before = datetime.now(timezone.utc)
        result = self.run_writer(json.dumps(payload()), config=self.config)
        self.assertEqual(0, result.returncode, result.stderr)
        stored = self.written()
        self.assertTrue(stored.is_file(), stored)
        saved = json.loads(stored.read_text(encoding="utf-8"))
        observed = saved.pop("agent_task_observed_at")
        self.assertEqual(payload(), saved)
        self.assertLessEqual(before, datetime.fromisoformat(observed))
        self.assertLessEqual(datetime.fromisoformat(observed), datetime.now(timezone.utc))

    def test_records_its_own_observation_instant_because_the_payload_carries_none(self):
        self.assertNotIn("agent_task_observed_at", payload())
        self.run_writer(json.dumps(payload()), config=self.config)
        saved = json.loads(self.written().read_text(encoding="utf-8"))
        self.assertIn("agent_task_observed_at", saved)
        self.assertIsNotNone(
            datetime.fromisoformat(saved["agent_task_observed_at"]).tzinfo,
            "an observation instant without an offset cannot be ordered")

    def test_an_observation_instant_supplied_on_stdin_never_displaces_the_writers_own(self):
        claimed = "2001-01-01T00:00:00+00:00"
        self.run_writer(json.dumps(payload(agent_task_observed_at=claimed)), config=self.config)
        saved = json.loads(self.written().read_text(encoding="utf-8"))
        self.assertNotEqual(claimed, saved["agent_task_observed_at"])

    def test_an_unserializable_payload_leaves_no_file_to_claim_the_turn(self):
        result = self.run_writer('{"session_id": "%s", "prompt_id": "%s", "cost": NaN}'
                                 % (SESSION, PROMPT), config=self.config)
        self.assertEqual(0, result.returncode, result.stderr)
        self.assertFalse(self.written().exists(), "a partial file would block the real evidence")

    def test_stores_the_evidence_with_private_permissions(self):
        self.run_writer(json.dumps(payload()), config=self.config)
        mode = stat.S_IMODE(self.written().stat().st_mode)
        self.assertEqual(0, mode & (stat.S_IRWXG | stat.S_IRWXO), oct(mode))

    def test_a_repeat_invocation_leaves_the_first_file_byte_identical(self):
        first = json.dumps(payload())
        self.run_writer(first, config=self.config)
        before = self.written().read_bytes()
        later = self.run_writer(json.dumps(payload(effort={"level": "low"})), config=self.config)
        self.assertEqual(0, later.returncode, later.stderr)
        self.assertEqual(before, self.written().read_bytes())

    def test_separate_prompts_in_one_session_each_get_their_own_file(self):
        other = "11111111-2222-4333-8444-a55555555555"
        self.run_writer(json.dumps(payload()), config=self.config)
        self.run_writer(json.dumps(payload(prompt_id=other)), config=self.config)
        self.assertTrue(self.written().is_file())
        self.assertTrue(self.written(prompt=other).is_file())

    def test_honours_claude_config_dir_and_otherwise_falls_back_to_home(self):
        elsewhere = self.root / "elsewhere"
        self.run_writer(json.dumps(payload()), config=elsewhere)
        self.assertTrue(self.written(config=elsewhere).is_file())
        home = self.root / "home"
        home.mkdir()
        self.run_writer(json.dumps(payload()), home=home)
        self.assertTrue(self.written(config=home / ".claude").is_file())

    # -- skip paths: a status line must never fail the session ------------------

    def test_skips_without_failing_when_prompt_id_is_absent(self):
        value = payload()
        del value["prompt_id"]
        result = self.run_writer(json.dumps(value), config=self.config)
        self.assertEqual(0, result.returncode, result.stderr)
        self.assertEqual([], self.files_under(self.config) if self.config.exists() else [])

    def test_skips_without_failing_when_session_id_is_absent(self):
        value = payload()
        del value["session_id"]
        result = self.run_writer(json.dumps(value), config=self.config)
        self.assertEqual(0, result.returncode, result.stderr)
        self.assertEqual([], self.files_under(self.config) if self.config.exists() else [])

    def test_skips_without_failing_on_a_malformed_payload(self):
        result = self.run_writer("not json at all", config=self.config)
        self.assertEqual(0, result.returncode, result.stderr)
        self.assertEqual([], self.files_under(self.config) if self.config.exists() else [])

    def test_skips_without_failing_on_a_non_object_payload(self):
        for text in ("[]", '"text"', "7", "null"):
            with self.subTest(text=text):
                result = self.run_writer(text, config=self.config)
                self.assertEqual(0, result.returncode, result.stderr)
        self.assertEqual([], self.files_under(self.config) if self.config.exists() else [])

    def test_skips_without_failing_on_empty_input(self):
        result = self.run_writer("", config=self.config)
        self.assertEqual(0, result.returncode, result.stderr)
        self.assertEqual([], self.files_under(self.config) if self.config.exists() else [])

    # -- containment -----------------------------------------------------------

    def test_rejects_identity_that_would_escape_the_configured_root(self):
        escapes = ["../../etc", "a/b", "..", ".", "", "with space", "nul\x00byte"]
        for identity in escapes:
            with self.subTest(identity=identity):
                result = self.run_writer(
                    json.dumps(payload(session_id=identity)), config=self.config)
                self.assertEqual(0, result.returncode, result.stderr)
                result = self.run_writer(
                    json.dumps(payload(prompt_id=identity)), config=self.config)
                self.assertEqual(0, result.returncode, result.stderr)
        self.assertEqual([], self.files_under(self.config) if self.config.exists() else [])

    def test_never_writes_outside_the_configured_root(self):
        self.run_writer(json.dumps(payload()), config=self.config)
        self.assertEqual([f"runtime/{SESSION}/{PROMPT}.json"], self.files_under(self.config))
        outside = [path for path in self.root.rglob("*")
                   if path.is_file() and self.config not in path.parents
                   and path.parent != self.config]
        self.assertEqual([], outside)

    # -- the status line itself -------------------------------------------------

    def test_prints_a_status_line_without_echoing_the_payload(self):
        result = self.run_writer(json.dumps(payload()), config=self.config)
        self.assertTrue(result.stdout.strip(), "a status line must print something")
        self.assertEqual(1, len(result.stdout.strip().splitlines()))
        for secret in ("/private/claude/projects", "transcript_path", "session.jsonl", SESSION):
            with self.subTest(secret=secret):
                self.assertNotIn(secret, result.stdout)

    def test_prints_a_status_line_even_when_it_stores_nothing(self):
        result = self.run_writer("not json at all", config=self.config)
        self.assertTrue(result.stdout.strip(), "a status line must print on every path")

    def test_keeps_the_runtime_tree_private_at_every_level(self):
        self.run_writer(json.dumps(payload()), config=self.config)
        for directory in (self.config / "runtime", self.config / "runtime" / SESSION):
            with self.subTest(directory=directory.name):
                mode = stat.S_IMODE(directory.stat().st_mode)
                self.assertEqual(0, mode & (stat.S_IRWXG | stat.S_IRWXO), oct(mode))

    def test_still_reports_the_model_when_storage_fails(self):
        blocked = self.config / "runtime"
        blocked.parent.mkdir(parents=True)
        blocked.write_text("not a directory", encoding="utf-8")
        result = self.run_writer(json.dumps(payload()), config=self.config)
        self.assertEqual(0, result.returncode, result.stderr)
        self.assertIn("Opus", result.stdout)
        self.assertEqual("not a directory", blocked.read_text(encoding="utf-8"))

    # -- the point of the whole exercise ---------------------------------------

    def test_the_written_evidence_is_accepted_by_the_capture_adapter(self):
        self.run_writer(json.dumps(payload()), config=self.config)
        snapshot = self.root / "RUNTIME-snapshot.json"
        capture = subprocess.run(
            [sys.executable, str(CAPTURE), "capture", "--host", "claude-code",
             "--source-kind", "claude-statusline", "--session-id", SESSION,
             "--turn-id", PROMPT, "--source", str(self.written()),
             "--snapshot", str(snapshot)],
            capture_output=True, text=True, timeout=60,
        )
        self.assertEqual(0, capture.returncode, capture.stderr)
        saved = json.loads(snapshot.read_text(encoding="utf-8"))
        self.assertEqual("claude-opus-5-5", saved["model"])
        self.assertEqual(SESSION, saved["session_id"])
        self.assertEqual(PROMPT, saved["turn_id"])
        self.assertEqual("high", saved["native_reasoning"]["effort"])

    # -- conventions ------------------------------------------------------------

    def test_follows_the_repository_script_conventions(self):
        self.assertTrue(SCRIPT.read_text(encoding="utf-8").startswith("#!/usr/bin/env python3\n"))
        self.assertTrue(SCRIPT.stat().st_mode & 0o111)
        helper = subprocess.run([str(SCRIPT), "--help"], capture_output=True, text=True,
                                timeout=60)
        self.assertEqual(0, helper.returncode, helper.stderr)
        self.assertIn("statusLine", helper.stdout)


if __name__ == "__main__":
    unittest.main()
