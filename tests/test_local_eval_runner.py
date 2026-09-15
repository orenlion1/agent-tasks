#!/usr/bin/env python3
"""Behavioral contract for the local AI-4 eval runner."""

from pathlib import Path
import os
import subprocess
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "skills" / "agent-task" / "evals" / "run-local.sh"
class LocalEvalRunnerTest(unittest.TestCase):
    def setUp(self) -> None:
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.base = Path(self.temporary.name)
        self.harness = self.base / "harness-source"
        self.output = self.base / "evidence"
        self.fake_bin = self.base / "bin"
        (self.harness / "scripts").mkdir(parents=True)
        self.output.mkdir()
        self.fake_bin.mkdir()
        (self.harness / "scripts" / "run-evals.js").write_text("// fixture\n")
        (self.harness / "scripts" / "validate-skills.js").write_text("// fixture\n")

        subprocess.run(["git", "init", "-q", str(self.harness)], check=True)
        subprocess.run(
            ["git", "-C", str(self.harness), "config", "user.email", "fixture@example.invalid"],
            check=True,
        )
        subprocess.run(
            ["git", "-C", str(self.harness), "config", "user.name", "Fixture"], check=True
        )
        subprocess.run(["git", "-C", str(self.harness), "add", "."], check=True)
        subprocess.run(
            ["git", "-C", str(self.harness), "commit", "-qm", "fixture"], check=True
        )

        self.make_executable(
            self.fake_bin / "claude",
            """#!/bin/sh
if [ "$1" = "--version" ]; then
  echo "2.1.test (Claude Code)"
  exit 0
fi
if [ "$1" = "auth" ] && [ "$2" = "status" ] && [ "$3" = "--json" ]; then
  echo '{"loggedIn":true,"email":"must-not-be-logged@example.invalid"}'
  exit 0
fi
exit 2
""",
        )
        self.make_executable(
            self.fake_bin / "node",
            """#!/bin/sh
if [ "$1" = "--version" ]; then
  echo "v-test"
  exit 0
fi
case " $* " in
  *" --behavioral agent-task "*)
    case " $* " in
      *" --dry-run "*) exit 0 ;;
    esac
    mkdir -p evals/results
    for id in 1 2 3 4 5 6; do
      if [ "${FAKE_SKIP_RESULT:-0}" = "1" ] && [ "$id" = "6" ]; then
        continue
      fi
      printf '{"expectations":[],"summary":{"passed":1,"failed":0,"total":1,"pass_rate":100}}\n' \
        > "evals/results/agent-task.eval-$id.grading.json"
    done
    if [ "${FAKE_EVAL_FAIL:-0}" = "1" ]; then
      exit 1
    fi
    ;;
esac
exit 0
""",
        )

    def make_executable(self, path: Path, content: str) -> None:
        path.write_text(content, encoding="utf-8")
        path.chmod(0o755)

    def run_script(self, *arguments: str, extra_env: dict[str, str] | None = None):
        environment = os.environ.copy()
        environment["PATH"] = f"{self.fake_bin}:{environment['PATH']}"
        if extra_env:
            environment.update(extra_env)
        return subprocess.run(
            ["sh", str(SCRIPT), *arguments],
            cwd=ROOT,
            env=environment,
            check=False,
            capture_output=True,
            text=True,
        )

    def common_arguments(self) -> tuple[str, ...]:
        return ("--harness", str(self.harness), "--output-root", str(self.output))

    def test_check_validates_without_writing_or_exposing_authentication_json(self) -> None:
        result = self.run_script("--check", *self.common_arguments())

        self.assertEqual(0, result.returncode, result.stderr)
        self.assertIn("Claude authentication: ready", result.stdout)
        self.assertNotIn("must-not-be-logged", result.stdout + result.stderr)
        self.assertEqual([], list(self.output.iterdir()))

    def test_successful_run_archives_all_current_results_and_provenance(self) -> None:
        result = self.run_script(*self.common_arguments())

        self.assertEqual(0, result.returncode, result.stderr)
        runs = list(self.output.glob("????-??-??-run-1"))
        self.assertEqual(1, len(runs))
        self.assertEqual(6, len(list(runs[0].glob("agent-task.eval-*.grading.json"))))
        log = (runs[0] / "run.log").read_text(encoding="utf-8")
        self.assertIn("status: passed", log)
        self.assertIn("repository_revision:", log)
        self.assertIn("harness_revision:", log)
        self.assertIn("executor: 2.1.test (Claude Code)", log)

    def test_failed_run_is_archived_and_returns_nonzero(self) -> None:
        result = self.run_script(*self.common_arguments(), extra_env={"FAKE_EVAL_FAIL": "1"})

        self.assertNotEqual(0, result.returncode)
        runs = list(self.output.glob("????-??-??-run-1"))
        self.assertEqual(1, len(runs))
        self.assertIn("status: failed", (runs[0] / "run.log").read_text(encoding="utf-8"))
        self.assertIn("degraded", result.stderr.lower())

    def test_missing_result_cannot_be_archived_as_success(self) -> None:
        result = self.run_script(
            *self.common_arguments(), extra_env={"FAKE_SKIP_RESULT": "1"}
        )

        self.assertNotEqual(0, result.returncode)
        run = next(self.output.glob("????-??-??-run-1"))
        log = (run / "run.log").read_text(encoding="utf-8")
        self.assertIn("status: failed", log)
        self.assertIn("agent-task.eval-6.grading.json", log)

    def test_unknown_argument_fails_before_writing(self) -> None:
        result = self.run_script("--surprise", *self.common_arguments())

        self.assertNotEqual(0, result.returncode)
        self.assertIn("unknown argument", result.stderr.lower())
        self.assertEqual([], list(self.output.iterdir()))

    def test_missing_output_root_fails_without_recreating_internal_history(self) -> None:
        result = self.run_script("--check", "--harness", str(self.harness))

        self.assertNotEqual(0, result.returncode)
        self.assertIn("--output-root is required", result.stderr)
        self.assertFalse((ROOT / "docs" / "reviews").exists())

    def test_skill_readme_documents_the_safe_local_workflow(self) -> None:
        readme = (ROOT / "skills" / "README.md").read_text(encoding="utf-8")

        self.assertIn("run-local.sh --check --output-root", readme)
        self.assertIn("run-local.sh --output-root", readme)
        self.assertIn("spend model tokens", readme)
        self.assertIn("does not establish release readiness", readme)


if __name__ == "__main__":
    unittest.main()
