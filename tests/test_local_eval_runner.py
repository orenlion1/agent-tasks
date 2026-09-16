"""Runtime contracts for the local deterministic evaluation runner."""

from __future__ import annotations

import importlib.util
import os
from pathlib import Path
import re
import signal
import shutil
import stat
import subprocess
import tempfile
import time
import unittest
from unittest import mock


ROOT = Path(__file__).resolve().parents[1]
RUNNER = ROOT / "skills" / "agent-task" / "evals" / "run-local.sh"
HARNESS_RUNNER = ROOT / "skills" / "agent-task" / "evals" / "run-harness.sh"
PIN = "be4e44a9fbc5e8df0beaefadbb28bd22ee61cc39"


class LocalEvalRunnerTest(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name)
        self.harness = self.base / "harness"
        for directory in ("scripts", "skills", "evals/cases", "evals/fixtures"):
            (self.harness / directory).mkdir(parents=True, exist_ok=True)
        for directory in ("skills", "evals/cases", "evals/fixtures"):
            (self.harness / directory / ".gitkeep").write_text("", encoding="utf-8")
        (self.harness / "scripts" / "validate-skills.js").write_text(
            "process.exit(0);\n", encoding="utf-8"
        )
        (self.harness / "scripts" / "run-evals.js").write_text(
            "process.exit(0);\n", encoding="utf-8"
        )
        (self.harness / ".gitignore").write_text(
            "scripts/generated.js\n", encoding="utf-8"
        )
        subprocess.run(["git", "init", "-q", str(self.harness)], check=True)
        subprocess.run(
            ["git", "-C", str(self.harness), "config", "user.email", "test@example.invalid"],
            check=True,
        )
        subprocess.run(
            ["git", "-C", str(self.harness), "config", "user.name", "Test"],
            check=True,
        )
        subprocess.run(["git", "-C", str(self.harness), "add", "."], check=True)
        subprocess.run(
            ["git", "-C", str(self.harness), "commit", "-qm", "fixture"], check=True
        )
        self.output = self.base / "evidence"
        self.output.mkdir()
        self.fake_bin = self.base / "bin"
        self.fake_bin.mkdir()
        self.calls = self.base / "calls.log"
        self.environment = self.base / "environment.log"
        self.real_git = subprocess.run(
            "command -v git",
            shell=True,
            check=True,
            capture_output=True,
            text=True,
        ).stdout.strip()
        self._write_fake_commands()

    @staticmethod
    def write_executable(path: Path, source: str) -> None:
        path.write_text(source, encoding="utf-8")
        path.chmod(0o700)

    def _write_fake_commands(self) -> None:
        self.write_executable(
            self.fake_bin / "git",
            f"""#!/bin/sh
base=$(CDPATH='' cd -- "$(dirname -- "$0")/.." && pwd -P)
fail_stage=
test ! -f "$base/fail-stage" || fail_stage=$(cat "$base/fail-stage")
case " $* " in
  *" clone --quiet "*)
    test "$fail_stage" != clone || exit 5
    if test -f "$base/swap-output"; then
      output=$(cat "$base/swap-output")
      mv "$output" "$output-original"
      mkdir "$output"
    fi
    exec {self.real_git} "$@"
    ;;
  *" checkout --quiet --detach "*)
    test "$fail_stage" != checkout || exit 6
    exit 0
    ;;
  *" rev-parse HEAD "*)
    case " $* " in
      *"/agent-task-eval."*) test "$fail_stage" != revision || exit 7 ;;
    esac
    if test -f "$base/revision"; then cat "$base/revision"; else printf '%s\n' "{PIN}"; fi
    ;;
  *" rev-parse {PIN}:scripts/validate-skills.js "*)
    exec {self.real_git} hash-object -- scripts/validate-skills.js
    ;;
  *" rev-parse {PIN}:scripts/run-evals.js "*)
    exec {self.real_git} hash-object -- scripts/run-evals.js
    ;;
  *" status --porcelain=v1 "*)
    if test -f "$base/dirty"; then printf '?? dirty\n'; else exec {self.real_git} "$@"; fi
    ;;
  *) exec {self.real_git} "$@" ;;
esac
""",
        )
        self.write_executable(
            self.fake_bin / "node",
            """#!/bin/sh
base=$(CDPATH='' cd -- "$(dirname -- "$0")/.." && pwd -P)
if test "${1:-}" = --version; then
  if test -f "$base/fail-node-version"; then
    dirname -- "$HOME" > "$base/failed-workspace"
    exit 8
  fi
  printf 'v-test\n'
  exit 0
fi
printf '%s\n' "$*" >> "$base/calls.log"
env | LC_ALL=C sort > "$base/environment.log"
if test -f "$base/mutate-script" && test "$1" = scripts/validate-skills.js; then
  printf '// changed after validation\n' > scripts/run-evals.js
fi
if test -f "$base/create-ignored-script" && test "$1" = scripts/validate-skills.js; then
  printf '// ignored generated script\n' > scripts/generated.js
fi
if test -f "$base/mutate-source"; then
  source_input=$(cat "$base/mutate-source")
  printf 'changed during evaluation\n' > "$source_input"
fi
if test -f "$base/fail-eval" && test "$1" = scripts/run-evals.js; then
  exit 9
fi
if test -f "$base/signal-eval" && test "$1" = scripts/run-evals.js; then
  kill -TERM $$
fi
exit 0
""",
        )

    def run_runner(
        self,
        *args: object,
        extra_env: dict[str, str] | None = None,
        runner: Path = RUNNER,
        cwd: Path = ROOT,
    ):
        environment = {
            **os.environ,
            "PATH": os.pathsep.join((str(self.fake_bin), "/usr/bin", "/bin")),
        }
        if extra_env:
            environment.update(extra_env)
        return subprocess.run(
            ["sh", str(runner), *map(str, args)],
            cwd=cwd,
            env=environment,
            text=True,
            capture_output=True,
            check=False,
        )

    def isolated_source_repository(self) -> tuple[Path, Path]:
        repository = self.base / "source-repository"
        shutil.copytree(ROOT / "skills" / "agent-task", repository / "skills" / "agent-task")
        subprocess.run(["git", "init", "-q", str(repository)], check=True)
        runner = repository / "skills" / "agent-task" / "evals" / "run-local.sh"
        return repository, runner

    def common_arguments(self) -> tuple[object, ...]:
        return ("--harness", self.harness, "--output-root", self.output)

    def evidence_directories(self) -> list[Path]:
        return sorted(self.output.glob("????-??-??-run-*"))

    def test_check_validates_pin_and_pristine_state_without_archiving(self) -> None:
        passed = self.run_runner("--check", *self.common_arguments())
        self.assertEqual(0, passed.returncode, passed.stderr)
        self.assertIn("deterministic", passed.stdout.lower())
        self.assertEqual([], list(self.output.iterdir()))

        (self.base / "revision").write_text("0" * 40 + "\n", encoding="utf-8")
        wrong_pin = self.run_runner("--check", *self.common_arguments())
        self.assertNotEqual(0, wrong_pin.returncode)
        self.assertIn("reviewed upstream pin", wrong_pin.stderr)
        (self.base / "revision").unlink()

        (self.base / "dirty").touch()
        dirty = self.run_runner("--check", *self.common_arguments())
        self.assertNotEqual(0, dirty.returncode)
        self.assertIn("pristine", dirty.stderr)

    def test_successful_run_archives_provenance_with_private_permissions(self) -> None:
        result = self.run_runner(*self.common_arguments())
        self.assertEqual(0, result.returncode, result.stderr)
        runs = self.evidence_directories()
        self.assertEqual(1, len(runs))
        run = runs[0]
        self.assertEqual(stat.S_IMODE(run.stat().st_mode), 0o700)
        for name in ("run.log", "provenance.log"):
            self.assertTrue((run / name).is_file())
            self.assertEqual(stat.S_IMODE((run / name).stat().st_mode), 0o600)
        provenance = (run / "provenance.log").read_text(encoding="utf-8")
        self.assertIn("status: passed", provenance)
        self.assertIn(f"harness_revision: {PIN}", provenance)
        self.assertEqual(
            [
                "scripts/validate-skills.js",
                "scripts/run-evals.js --min-rank1 80",
                "scripts/run-evals.js --behavioral agent-task --dry-run",
            ],
            self.calls.read_text(encoding="utf-8").splitlines(),
        )

    def test_provenance_records_matching_sha256_source_manifests(self) -> None:
        result = self.run_runner(*self.common_arguments())
        self.assertEqual(0, result.returncode, result.stderr)

        provenance = (
            self.evidence_directories()[0] / "provenance.log"
        ).read_text(encoding="utf-8")
        manifests = dict(
            re.findall(
                r"^(source_manifest_(?:initial|final)): ([0-9a-f]{64})$",
                provenance,
                flags=re.MULTILINE,
            )
        )
        self.assertEqual(
            {"source_manifest_initial", "source_manifest_final"}, manifests.keys()
        )
        self.assertEqual(
            manifests["source_manifest_initial"], manifests["source_manifest_final"]
        )

    def test_repository_source_mutation_fails_with_distinct_manifests(self) -> None:
        repository, runner = self.isolated_source_repository()
        source_input = repository / "skills" / "agent-task" / "SKILL.md"
        (self.base / "mutate-source").write_text(
            str(source_input) + "\n", encoding="utf-8"
        )

        result = self.run_runner(
            *self.common_arguments(), runner=runner, cwd=repository
        )

        self.assertNotEqual(0, result.returncode)
        provenance = (
            self.evidence_directories()[0] / "provenance.log"
        ).read_text(encoding="utf-8")
        self.assertIn("status: failed", provenance)
        self.assertIn("stage: source", provenance)
        manifests = dict(
            re.findall(
                r"^(source_manifest_(?:initial|final)): ([0-9a-f]{64})$",
                provenance,
                flags=re.MULTILINE,
            )
        )
        self.assertEqual(
            {"source_manifest_initial", "source_manifest_final"}, manifests.keys()
        )
        self.assertNotEqual(
            manifests["source_manifest_initial"], manifests["source_manifest_final"]
        )

    def test_generated_fixture_shim_logs_are_rejected_before_execution(self) -> None:
        repository, runner = self.isolated_source_repository()
        fixture_source = (
            repository
            / "skills"
            / "agent-task"
            / "evals"
            / "fixtures"
            / "agent-task"
            / ".generated-state"
        )
        fixture_source.mkdir()

        for log_name in (".gh-shim.log", ".jira-shim.log", ".scm-shim.log"):
            with self.subTest(log_name=log_name):
                generated_log = fixture_source / log_name
                generated_log.write_text("generated\n", encoding="utf-8")
                try:
                    result = self.run_runner(
                        *self.common_arguments(), runner=runner, cwd=repository
                    )
                finally:
                    generated_log.unlink(missing_ok=True)

                self.assertNotEqual(0, result.returncode)
                self.assertIn("generated fixture state must be removed", result.stderr)
                provenance = (
                    self.evidence_directories()[-1] / "provenance.log"
                ).read_text(encoding="utf-8")
                self.assertIn("status: failed", provenance)
                self.assertIn("stage: staging", provenance)
                self.assertFalse(self.calls.exists())

    def test_failed_run_is_archived_and_status_is_propagated(self) -> None:
        (self.base / "fail-eval").touch()
        result = self.run_runner(*self.common_arguments())
        self.assertEqual(9, result.returncode)
        run = self.evidence_directories()[0]
        self.assertIn(
            "status: failed", (run / "provenance.log").read_text(encoding="utf-8")
        )
        self.assertIn("evidence was preserved", result.stderr.lower())
        self.assertEqual(
            [
                "scripts/validate-skills.js",
                "scripts/run-evals.js --min-rank1 80",
            ],
            self.calls.read_text(encoding="utf-8").splitlines(),
        )

    def test_signaled_child_uses_conventional_exit_status_in_process_and_evidence(
        self,
    ) -> None:
        (self.base / "signal-eval").touch()

        result = self.run_runner(*self.common_arguments())

        expected_status = 128 + signal.SIGTERM
        self.assertEqual(expected_status, result.returncode, result.stderr)
        provenance = (
            self.evidence_directories()[0] / "provenance.log"
        ).read_text(encoding="utf-8")
        self.assertIn(f"exit_code: {expected_status}", provenance)

    def test_darwin_zombie_only_group_signal_still_raises_conventional_exit(
        self,
    ) -> None:
        module_path = ROOT / "skills" / "agent-task" / "evals" / "run-local.py"
        spec = importlib.util.spec_from_file_location("agent_task_run_local", module_path)
        self.assertIsNotNone(spec)
        self.assertIsNotNone(spec.loader)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        child = mock.Mock(pid=12345, returncode=None)
        module._active_child = child

        with (
            mock.patch.object(module.sys, "platform", "darwin"),
            mock.patch.object(
                module.os, "killpg", side_effect=PermissionError
            ) as killpg,
            mock.patch.object(module.time, "sleep"),
            self.assertRaises(module.SignalExit) as caught,
        ):
            module._handle_signal(signal.SIGTERM, None)

        self.assertEqual(128 + signal.SIGTERM, caught.exception.status)
        self.assertEqual(2, killpg.call_count)
        child.wait.assert_called_once_with()

    def test_bootstrap_failures_are_archived(self) -> None:
        for stage in ("clone", "checkout", "revision"):
            with self.subTest(stage=stage):
                (self.base / "fail-stage").write_text(stage + "\n", encoding="utf-8")
                result = self.run_runner(*self.common_arguments())
                self.assertNotEqual(0, result.returncode)
                run = self.evidence_directories()[-1]
                provenance = (run / "provenance.log").read_text(encoding="utf-8")
                self.assertIn("status: failed", provenance)
                self.assertIn(f"stage: {stage}", provenance)
                (self.base / "fail-stage").unlink()

    def test_two_runs_allocate_distinct_evidence_directories(self) -> None:
        first = self.run_runner(*self.common_arguments())
        second = self.run_runner(*self.common_arguments())
        self.assertEqual(0, first.returncode, first.stderr)
        self.assertEqual(0, second.returncode, second.stderr)
        self.assertEqual(2, len(self.evidence_directories()))

    def test_harness_children_receive_no_caller_credentials(self) -> None:
        result = self.run_runner(
            *self.common_arguments(),
            extra_env={
                "ANTHROPIC_API_KEY": "must-not-cross-boundary",
                "CLAUDE_CODE_OAUTH_TOKEN": "must-not-cross-boundary",
                "UNRELATED_CALLER_SECRET": "must-not-cross-boundary",
            },
        )
        self.assertEqual(0, result.returncode, result.stderr)
        child_environment = self.environment.read_text(encoding="utf-8")
        for forbidden in (
            "ANTHROPIC_API_KEY",
            "CLAUDE_CODE_OAUTH_TOKEN",
            "UNRELATED_CALLER_SECRET",
            "must-not-cross-boundary",
        ):
            self.assertNotIn(forbidden, child_environment)
        self.assertIn("HOME=", child_environment)
        self.assertNotIn(f"HOME={Path.home()}", child_environment)
        self.assertIn("XDG_STATE_HOME=", child_environment)

    def test_output_root_rejects_root_repository_descendants_and_ancestors(self) -> None:
        for unsafe in (Path("/"), ROOT, ROOT / "skills", ROOT.parent):
            with self.subTest(unsafe=unsafe):
                result = self.run_runner(
                    "--check", "--harness", self.harness, "--output-root", unsafe
                )
                self.assertNotEqual(0, result.returncode)
                self.assertIn("root", result.stderr)

    def test_output_root_overlapping_local_harness_is_rejected_without_mutation(
        self,
    ) -> None:
        def snapshot() -> list[tuple[str, str, int, bytes]]:
            entries = []
            for path in sorted(self.harness.rglob("*")):
                kind = "directory" if path.is_dir() else "file"
                contents = b"" if path.is_dir() else path.read_bytes()
                entries.append(
                    (
                        path.relative_to(self.harness).as_posix(),
                        kind,
                        stat.S_IMODE(path.stat().st_mode),
                        contents,
                    )
                )
            return entries

        before = snapshot()
        result = self.run_runner(
            "--harness", self.harness, "--output-root", self.harness
        )

        self.assertNotEqual(0, result.returncode)
        self.assertIn("must not overlap the local harness source", result.stderr)
        self.assertEqual(before, snapshot())

    def test_harness_script_mutation_is_detected_before_the_next_launch(self) -> None:
        (self.base / "mutate-script").touch()
        result = self.run_runner(*self.common_arguments())
        self.assertNotEqual(0, result.returncode)
        self.assertIn("changed before execution", result.stderr)
        self.assertEqual(
            ["scripts/validate-skills.js"],
            self.calls.read_text(encoding="utf-8").splitlines(),
        )

    def test_ignored_harness_script_is_detected_before_the_next_launch(self) -> None:
        (self.base / "create-ignored-script").touch()
        result = self.run_runner(*self.common_arguments())
        self.assertNotEqual(0, result.returncode)
        self.assertIn("changed before execution", result.stderr)
        self.assertEqual(
            ["scripts/validate-skills.js"],
            self.calls.read_text(encoding="utf-8").splitlines(),
        )

    def test_output_root_replacement_cannot_redirect_evidence(self) -> None:
        (self.base / "swap-output").write_text(str(self.output), encoding="utf-8")
        result = self.run_runner(*self.common_arguments())
        self.assertEqual(0, result.returncode, result.stderr)
        self.assertEqual([], list(self.output.iterdir()))
        original = Path(f"{self.output}-original")
        archived = list(original.glob("????-??-??-run-*"))
        self.assertEqual(1, len(archived))
        reported = re.search(r"^Evidence: (.+)$", result.stdout, re.MULTILINE)
        self.assertIsNotNone(reported, result.stdout)
        reported_path = Path(reported.group(1))
        self.assertTrue(reported_path.is_dir())
        self.assertEqual(archived[0].resolve(), reported_path.resolve())

    def test_early_node_failure_is_archived_without_leaking_a_workspace(self) -> None:
        (self.base / "fail-node-version").touch()
        result = self.run_runner(*self.common_arguments())
        workspace = Path(
            (self.base / "failed-workspace").read_text(encoding="utf-8").strip()
        )

        self.assertEqual(8, result.returncode)
        self.assertNotIn("Traceback", result.stderr)
        self.assertFalse(workspace.exists())
        provenance = (
            self.evidence_directories()[0] / "provenance.log"
        ).read_text(encoding="utf-8")
        self.assertIn("status: failed", provenance)
        self.assertIn("stage: preflight", provenance)

    def test_sigterm_kills_signal_resistant_process_group_and_cleans_workspace(
        self,
    ) -> None:
        self.write_executable(
            self.fake_bin / "node",
            """#!/usr/bin/env python3
import os
from pathlib import Path
import signal
import subprocess
import sys
import time

base = Path(__file__).resolve().parent.parent
if sys.argv[1:] == ["--version"]:
    print("v-test")
    raise SystemExit(0)

grandchild_source = r'''\
import os
from pathlib import Path
import signal
import sys
import time

base = Path(sys.argv[1])
signal.signal(signal.SIGTERM, signal.SIG_IGN)
(base / "grandchild.pid").write_text(str(os.getpid()), encoding="utf-8")
(base / "grandchild-ready").touch()
while True:
    time.sleep(60)
'''
subprocess.Popen([sys.executable, "-c", grandchild_source, str(base)])

def exit_on_term(_signum, _frame):
    (base / "direct-term").touch()
    raise SystemExit(0)

signal.signal(signal.SIGTERM, exit_on_term)
(base / "direct.pid").write_text(str(os.getpid()), encoding="utf-8")
(base / "workspace").write_text(str(Path(os.environ["HOME"]).parent), encoding="utf-8")
while not (base / "grandchild-ready").exists():
    time.sleep(0.01)
(base / "child-ready").touch()
while True:
    time.sleep(60)
""",
        )
        environment = {
            **os.environ,
            "PATH": os.pathsep.join((str(self.fake_bin), "/usr/bin", "/bin")),
        }
        runner = subprocess.Popen(
            ["sh", str(RUNNER), *map(str, self.common_arguments())],
            cwd=ROOT,
            env=environment,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )
        process_ids: list[int] = []
        try:
            deadline = time.monotonic() + 10
            while not (self.base / "child-ready").exists():
                if runner.poll() is not None:
                    stdout, stderr = runner.communicate()
                    self.fail(
                        "runner exited before starting the signal-resistant child: "
                        f"stdout={stdout!r} stderr={stderr!r}"
                    )
                if time.monotonic() >= deadline:
                    self.fail("runner did not start the signal-resistant child")
                time.sleep(0.01)

            process_ids = [
                int((self.base / "direct.pid").read_text(encoding="utf-8")),
                int((self.base / "grandchild.pid").read_text(encoding="utf-8")),
            ]
            workspace = Path((self.base / "workspace").read_text(encoding="utf-8"))
            runner.send_signal(signal.SIGTERM)
            _stdout, stderr = runner.communicate(timeout=10)

            self.assertEqual(128 + signal.SIGTERM, runner.returncode, stderr)
            self.assertTrue((self.base / "direct-term").exists())
            for process_id in process_ids:
                deadline = time.monotonic() + 5
                while True:
                    try:
                        os.kill(process_id, 0)
                    except ProcessLookupError:
                        break
                    if time.monotonic() >= deadline:
                        self.fail(f"process {process_id} outlived the runner")
                    time.sleep(0.01)

            provenance = (
                self.evidence_directories()[0] / "provenance.log"
            ).read_text(encoding="utf-8")
            self.assertIn("status: failed", provenance)
            self.assertIn("stage: signal", provenance)
            self.assertIn("error: interrupted by signal", provenance)
            self.assertFalse(workspace.exists())
        finally:
            if runner.poll() is None:
                runner.kill()
                runner.communicate()
            for process_id in process_ids:
                try:
                    os.kill(process_id, signal.SIGKILL)
                except ProcessLookupError:
                    pass

    def test_completed_command_kills_descendant_after_process_group_leader_exits(
        self,
    ) -> None:
        self.write_executable(
            self.fake_bin / "node",
            """#!/usr/bin/env python3
import os
from pathlib import Path
import signal
import subprocess
import sys
import time

base = Path(__file__).resolve().parent.parent
if sys.argv[1:] == ["--version"]:
    print("v-test")
    raise SystemExit(0)

grandchild_source = r'''\
import os
from pathlib import Path
import signal
import sys
import time

base = Path(sys.argv[1])
signal.signal(signal.SIGTERM, signal.SIG_IGN)
(base / "orphan.pid").write_text(str(os.getpid()), encoding="utf-8")
(base / "orphan-ready").touch()
while True:
    time.sleep(60)
'''
subprocess.Popen([sys.executable, "-c", grandchild_source, str(base)])
(base / "leader.pid").write_text(str(os.getpid()), encoding="utf-8")
while not (base / "orphan-ready").exists():
    time.sleep(0.01)
(base / "leader-exited").touch()
raise SystemExit(0)
""",
        )
        environment = {
            **os.environ,
            "PATH": os.pathsep.join((str(self.fake_bin), "/usr/bin", "/bin")),
        }
        runner = subprocess.Popen(
            ["sh", str(RUNNER), *map(str, self.common_arguments())],
            cwd=ROOT,
            env=environment,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )
        orphan_pid: int | None = None
        try:
            deadline = time.monotonic() + 10
            while not (self.base / "leader-exited").exists():
                if runner.poll() is not None:
                    stdout, stderr = runner.communicate()
                    self.fail(
                        "runner exited before the group leader: "
                        f"stdout={stdout!r} stderr={stderr!r}"
                    )
                if time.monotonic() >= deadline:
                    self.fail("process-group leader did not exit")
                time.sleep(0.01)

            orphan_pid = int((self.base / "orphan.pid").read_text(encoding="utf-8"))
            _stdout, stderr = runner.communicate(timeout=10)

            self.assertEqual(0, runner.returncode, stderr)
            deadline = time.monotonic() + 5
            while True:
                try:
                    os.kill(orphan_pid, 0)
                except ProcessLookupError:
                    break
                if time.monotonic() >= deadline:
                    self.fail(f"process {orphan_pid} outlived the runner")
                time.sleep(0.01)
        finally:
            if runner.poll() is None:
                runner.kill()
                runner.communicate()
            if orphan_pid is not None:
                try:
                    os.kill(orphan_pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass

    def test_completed_command_kills_descendant_that_closed_standard_streams(
        self,
    ) -> None:
        self.write_executable(
            self.fake_bin / "node",
            """#!/usr/bin/env python3
import os
from pathlib import Path
import signal
import subprocess
import sys
import time

base = Path(__file__).resolve().parent.parent
if sys.argv[1:] == ["--version"]:
    print("v-test")
    raise SystemExit(0)
if (base / "detached-spawned").exists():
    raise SystemExit(0)
(base / "detached-spawned").touch()

grandchild_source = r'''\
import os
from pathlib import Path
import signal
import sys
import time

base = Path(sys.argv[1])
signal.signal(signal.SIGTERM, signal.SIG_IGN)
(base / "detached.pid").write_text(str(os.getpid()), encoding="utf-8")
(base / "detached-ready").touch()
while True:
    time.sleep(60)
'''
with open(os.devnull, "w", encoding="utf-8") as sink:
    subprocess.Popen(
        [sys.executable, "-c", grandchild_source, str(base)],
        stdin=subprocess.DEVNULL,
        stdout=sink,
        stderr=sink,
    )
while not (base / "detached-ready").exists():
    time.sleep(0.01)
raise SystemExit(0)
""",
        )
        orphan_pid: int | None = None
        try:
            result = self.run_runner(*self.common_arguments())
            orphan_pid = int(
                (self.base / "detached.pid").read_text(encoding="utf-8")
            )

            self.assertEqual(0, result.returncode, result.stderr)
            deadline = time.monotonic() + 5
            while True:
                try:
                    os.kill(orphan_pid, 0)
                except ProcessLookupError:
                    break
                if time.monotonic() >= deadline:
                    self.fail(f"process {orphan_pid} outlived the completed command")
                time.sleep(0.01)
        finally:
            if orphan_pid is not None:
                try:
                    os.kill(orphan_pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass

    def test_local_harness_source_is_not_modified(self) -> None:
        before = subprocess.run(
            ["git", "-C", str(self.harness), "status", "--porcelain=v1"],
            check=True,
            capture_output=True,
            text=True,
        ).stdout
        result = self.run_runner(*self.common_arguments())
        after = subprocess.run(
            ["git", "-C", str(self.harness), "status", "--porcelain=v1"],
            check=True,
            capture_output=True,
            text=True,
        ).stdout
        self.assertEqual(0, result.returncode, result.stderr)
        self.assertEqual(before, after)

    def test_staging_preserves_top_level_dot_state_fixture_without_skill_injection(
        self,
    ) -> None:
        skill_source = self.base / "source" / "skill"
        for directory in ("references", "assets", "scripts", "agents"):
            (skill_source / directory).mkdir(parents=True, exist_ok=True)
            (skill_source / directory / "source.txt").write_text(
                directory, encoding="utf-8"
            )
        (skill_source / "SKILL.md").write_text("# Fixture skill\n", encoding="utf-8")

        evals_source = self.base / "source" / "evals"
        (evals_source / "cases").mkdir(parents=True)
        (evals_source / "cases" / "agent-task.json").write_text(
            "{}\n", encoding="utf-8"
        )
        fixtures = evals_source / "fixtures" / "agent-task"
        (fixtures / "ordinary").mkdir(parents=True)
        dot_state = fixtures / ".fixture-state"
        dot_state.mkdir()
        specimen = b"\x00opaque fixture state\xff\n"
        (dot_state / "specimen.bin").write_bytes(specimen)

        python_path = subprocess.check_output(
            ["sh", "-c", "command -v python3"], text=True
        ).strip()
        environment = {
            **os.environ,
            "PATH": os.pathsep.join(
                (
                    str(self.fake_bin),
                    str(Path(python_path).resolve().parent),
                    "/usr/bin",
                    "/bin",
                )
            ),
        }
        result = subprocess.run(
            [
                "sh",
                str(HARNESS_RUNNER),
                str(self.harness),
                PIN,
                str(skill_source),
                str(evals_source),
            ],
            env=environment,
            text=True,
            capture_output=True,
            check=False,
        )

        self.assertEqual(0, result.returncode, result.stderr)
        staged_dot_state = (
            self.harness / "evals" / "fixtures" / "agent-task" / ".fixture-state"
        )
        self.assertEqual(specimen, (staged_dot_state / "specimen.bin").read_bytes())
        self.assertFalse((staged_dot_state / "skill").exists())

    def test_runner_discovers_python_instead_of_hard_coding_usr_bin(self) -> None:
        harness_source = HARNESS_RUNNER.read_text(encoding="utf-8")
        self.assertNotIn("trusted_python=/usr/bin/python3", harness_source)
        implementation = (
            ROOT / "skills" / "agent-task" / "evals" / "run-local.py"
        ).read_text(encoding="utf-8")
        self.assertIn("trusts the local Python, Git, and Node", implementation)

    def test_removed_behavioral_option_is_rejected(self) -> None:
        python_path = subprocess.check_output(
            ["sh", "-c", "command -v python3"], text=True
        ).strip()
        python_dir = str(Path(python_path).resolve().parent)
        environment = {
            **os.environ,
            "PATH": os.pathsep.join((str(self.fake_bin), python_dir, "/usr/bin", "/bin")),
        }
        rejected = subprocess.run(
            [
                "sh",
                str(HARNESS_RUNNER),
                str(self.harness),
                PIN,
                str(ROOT / "skills" / "agent-task"),
                str(ROOT / "skills" / "agent-task" / "evals"),
                "--behavioral",
            ],
            env=environment,
            text=True,
            capture_output=True,
            check=False,
        )
        self.assertNotEqual(0, rejected.returncode)
        self.assertIn("usage", rejected.stderr)


if __name__ == "__main__":
    unittest.main()
