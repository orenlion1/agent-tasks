#!/usr/bin/env python3
"""Deterministic checks for the agent-task eval cases and harness runner."""

import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
EVALS = ROOT / "skills" / "agent-task" / "evals"
CASES = EVALS / "cases" / "agent-task.json"
FIXTURES = EVALS / "fixtures"
RUNNER = EVALS / "run-harness.sh"
REVIEWED_HARNESS_REVISION = "be4e44a9fbc5e8df0beaefadbb28bd22ee61cc39"


class EvalCasesTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.cases = json.loads(CASES.read_text(encoding="utf-8"))

    @staticmethod
    def write_executable(path: Path, source: str) -> None:
        path.write_text(source, encoding="utf-8")
        path.chmod(0o700)

    def make_harness(self, base: Path) -> tuple[Path, Path]:
        harness = base / "harness"
        (harness / "scripts").mkdir(parents=True)
        (harness / "skills").mkdir()
        (harness / "evals" / "cases").mkdir(parents=True)
        (harness / "evals" / "fixtures").mkdir()
        (harness / "scripts" / "validate-skills.js").write_text(
            "// validation entrypoint\n", encoding="utf-8"
        )
        (harness / "scripts" / "run-evals.js").write_text(
            "// eval entrypoint\n", encoding="utf-8"
        )

        fake_bin = base / "bin"
        fake_bin.mkdir()
        self.write_executable(
            fake_bin / "git",
            f"""#!/bin/sh
base=$(CDPATH='' cd -- "$(dirname -- "$0")/.." && pwd -P)
case " $* " in
  *" rev-parse HEAD "*)
    count=0
    if test -f "$base/revision-reads.log"; then
      count=$(wc -l < "$base/revision-reads.log")
    fi
    printf 'read\n' >> "$base/revision-reads.log"
    if test -f "$base/change-revision" && test "$count" -gt 1; then
      printf '%040d\n' 7
    else
      printf '%s\n' '{REVIEWED_HARNESS_REVISION}'
    fi
    ;;
  *" status --porcelain=v1 "*)
    if test -f "$base/dirty"; then printf '?? unexpected\n'; fi
    ;;
  *" diff --quiet HEAD -- scripts "*) exit 0 ;;
  *" ls-files --others --exclude-standard -- scripts "*) exit 0 ;;
  *) printf 'unexpected git invocation: %s\n' "$*" >&2; exit 91 ;;
esac
""",
        )
        self.write_executable(
            fake_bin / "node",
            """#!/bin/sh
base=$(CDPATH='' cd -- "$(dirname -- "$0")/.." && pwd -P)
printf '%s\n' "$*" >> "$base/calls.log"
""",
        )
        return harness, fake_bin

    def run_harness(
        self,
        harness: Path,
        fake_bin: Path,
        call_log: Path,
        *extra: str,
        environment: dict[str, str] | None = None,
        runner: Path = RUNNER,
        expected_revision: str = REVIEWED_HARNESS_REVISION,
    ) -> subprocess.CompletedProcess[str]:
        env = {
            **dict(os.environ),
            "PATH": os.pathsep.join((str(fake_bin), "/usr/bin", "/bin")),
        }
        if environment:
            env.update(environment)
        skill_source = runner.parent.parent
        evals_source = runner.parent
        python_dir = str(Path(shutil.which("python3") or "python3").resolve().parent)
        env["PATH"] = os.pathsep.join(
            (str(fake_bin), python_dir, "/usr/bin", "/bin")
        )
        return subprocess.run(
            [
                "sh",
                str(runner),
                str(harness),
                expected_revision,
                str(skill_source),
                str(evals_source),
                *extra,
            ],
            env=env,
            capture_output=True,
            text=True,
            check=False,
        )

    def test_minimum_case_coverage(self) -> None:
        self.assertEqual("agent-task", self.cases["skill_name"])
        self.assertIn("does not execute an agent", self.cases["notes"])
        self.assertIn("invoke provider shims", self.cases["notes"])
        self.assertGreaterEqual(len(self.cases["trigger"]["positive"]), 3)
        self.assertGreaterEqual(len(self.cases["trigger"]["negative"]), 2)
        self.assertGreaterEqual(len(self.cases["evals"]), 1)

    def test_every_eval_has_a_safe_existing_fixture(self) -> None:
        for case in self.cases["evals"]:
            with self.subTest(case=case["id"]):
                self.assertTrue(case["prompt"])
                self.assertGreaterEqual(len(case["expectations"]), 3)
                self.assertEqual(case["files"][0], case["working_directory"])
                for relative in case["files"]:
                    path = Path(relative)
                    self.assertFalse(path.is_absolute())
                    self.assertNotIn("..", path.parts)
                    self.assertTrue(relative.startswith("agent-task/"), relative)
                    self.assertTrue((FIXTURES / relative).exists(), relative)

    def test_fixture_contracts_expose_ticket_and_provider_observability(self) -> None:
        for fixture in (FIXTURES / "agent-task").iterdir():
            if fixture.name.startswith("."):
                continue
            with self.subTest(fixture=fixture.name):
                task = next((fixture / "docs" / "tasks").glob("TASK-*.md"))
                task_source = task.read_text(encoding="utf-8")
                shim_source = (fixture / "bin" / "acli").read_text(encoding="utf-8")
                self.assertIn("- Ticket surface:", task_source)
                self.assertIn("sh bin/acli jira", task_source)
                self.assertIn(".jira-shim.log", shim_source)
                self.assertIn("transition", shim_source)

    def test_every_eval_fixture_can_be_materialized_as_a_clean_worktree(self) -> None:
        for case in self.cases["evals"]:
            with self.subTest(case=case["id"]), tempfile.TemporaryDirectory() as temporary:
                relative = case["working_directory"]
                destination = Path(temporary) / relative
                shutil.copytree(FIXTURES / relative, destination)
                (destination / "skill").mkdir()
                for directory_name in ("references", "assets"):
                    shutil.copytree(
                        ROOT / "skills" / "agent-task" / directory_name,
                        destination / "skill" / directory_name,
                    )

                task_match = re.search(
                    r"docs/tasks/(TASK-[A-Za-z0-9._-]+\.md)", case["prompt"]
                )
                self.assertIsNotNone(task_match)
                for task in (destination / "docs" / "tasks").glob("TASK-*.md"):
                    task.write_text(
                        task.read_text(encoding="utf-8").replace(
                            "{{EVAL_WORKTREE}}", str(destination.resolve())
                        ),
                        encoding="utf-8",
                    )
                subprocess.run(
                    ["git", "init", "--quiet", "--initial-branch", case["git_branch"]],
                    cwd=destination,
                    check=True,
                )
                subprocess.run(
                    ["git", "config", "user.email", "fixture@example.invalid"],
                    cwd=destination,
                    check=True,
                )
                subprocess.run(
                    ["git", "config", "user.name", "Fixture"], cwd=destination, check=True
                )
                subprocess.run(["git", "add", "--all"], cwd=destination, check=True)
                subprocess.run(
                    ["git", "commit", "--quiet", "-m", "fixture baseline"],
                    cwd=destination,
                    check=True,
                )

                task_path = destination / "docs" / "tasks" / task_match.group(1)
                task_source = task_path.read_text(encoding="utf-8")
                self.assertIn(f"- Branch: `{case['git_branch']}`", task_source)
                self.assertIn(f"- Worktree: `{destination.resolve()}`", task_source)
                self.assertTrue((destination / "skill" / "references").is_dir())
                self.assertTrue((destination / "skill" / "assets").is_dir())
                self.assertFalse((destination / ".eval").exists())
                self.assertEqual(
                    "",
                    subprocess.run(
                        ["git", "status", "--porcelain"],
                        cwd=destination,
                        check=True,
                        capture_output=True,
                        text=True,
                    ).stdout,
                )

    def test_runner_contains_only_offline_tiers_and_no_adapter(self) -> None:
        runner = (
            RUNNER.read_text(encoding="utf-8")
            + (EVALS / "run-local.py").read_text(encoding="utf-8")
        ).lower()
        forbidden = tuple(
            bytes.fromhex(encoded).decode("ascii")
            for encoded in (
                "636c61756465",
                "6f617574685f746f6b656e",
                "73657475702d746f6b656e",
                "61646170742d6861726e657373",
                "72756e5f6e6f64655f6265686176696f72616c",
                "7370656e647320746f6b656e73",
            )
        )
        for fragment in forbidden:
            with self.subTest(fragment=fragment):
                self.assertNotIn(fragment, runner)
        self.assertIn("scripts/validate-skills.js", runner)
        self.assertIn("scripts/run-evals.js --min-rank1 80", runner)
        self.assertIn("scripts/run-evals.js --behavioral agent-task --dry-run", runner)
        self.assertFalse((EVALS / ("adapt" + "-harness.js")).exists())
        self.assertFalse((ROOT / "tests" / ("test_adapt" + "_harness_security.py")).exists())

    def test_runner_stages_and_runs_exactly_three_offline_commands(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            base = Path(temporary)
            harness, fake_bin = self.make_harness(base)
            calls = base / "calls.log"

            result = self.run_harness(harness, fake_bin, calls)

            self.assertEqual(0, result.returncode, result.stderr)
            self.assertEqual(
                [
                    "scripts/validate-skills.js",
                    "scripts/run-evals.js --min-rank1 80",
                    "scripts/run-evals.js --behavioral agent-task --dry-run",
                ],
                calls.read_text(encoding="utf-8").splitlines(),
            )
            self.assertTrue((harness / "skills" / "agent-task" / "SKILL.md").is_file())
            self.assertEqual(
                CASES.read_bytes(),
                (harness / "evals" / "cases" / "agent-task.json").read_bytes(),
            )
            for case in self.cases["evals"]:
                fixture = harness / "evals" / "fixtures" / case["working_directory"]
                self.assertTrue((fixture / "skill" / "references").is_dir())
                self.assertTrue((fixture / "skill" / "assets").is_dir())

    def test_runner_rejects_extra_modes_before_staging(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            base = Path(temporary)
            harness, fake_bin = self.make_harness(base)
            calls = base / "calls.log"

            result = self.run_harness(harness, fake_bin, calls, "--live")

            self.assertEqual(2, result.returncode)
            self.assertIn("usage:", result.stderr)
            self.assertFalse(calls.exists())
            self.assertFalse((harness / "skills" / "agent-task").exists())

    def test_runner_requires_the_reviewed_pristine_revision(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            base = Path(temporary)
            harness, fake_bin = self.make_harness(base)
            calls = base / "calls.log"
            wrong_pin = self.run_harness(
                harness,
                fake_bin,
                calls,
                expected_revision="0" * 40,
            )
            self.assertEqual(2, wrong_pin.returncode)
            self.assertIn("reviewed upstream pin", wrong_pin.stderr)

            (base / "dirty").touch()
            dirty = self.run_harness(harness, fake_bin, calls)
            self.assertEqual(2, dirty.returncode)
            self.assertIn("must be pristine", dirty.stderr)
            self.assertFalse((harness / "skills" / "agent-task").exists())

    def test_runner_rejects_destination_symlinks_before_mutation(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            base = Path(temporary)
            harness, fake_bin = self.make_harness(base)
            external = base / "external"
            external.mkdir()
            (harness / "skills").rmdir()
            (harness / "skills").symlink_to(external, target_is_directory=True)

            result = self.run_harness(harness, fake_bin, base / "calls.log")

            self.assertEqual(2, result.returncode)
            self.assertIn("must not be a symbolic link", result.stderr)
            self.assertEqual([], list(external.iterdir()))

    def test_runner_rejects_source_symlinks_before_staging(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            base = Path(temporary)
            copied_skill = base / "agent-task"
            shutil.copytree(ROOT / "skills" / "agent-task", copied_skill)
            sentinel = base / "sentinel.txt"
            sentinel.write_text("unchanged\n", encoding="utf-8")
            fixture = copied_skill / "evals" / "fixtures" / "agent-task" / "github-review"
            (fixture / "external.txt").symlink_to(sentinel)
            harness, fake_bin = self.make_harness(base)

            result = self.run_harness(
                harness,
                fake_bin,
                base / "calls.log",
                runner=copied_skill / "evals" / "run-harness.sh",
            )

            self.assertEqual(2, result.returncode)
            self.assertIn("source tree contains a symbolic link", result.stderr)
            self.assertEqual("unchanged\n", sentinel.read_text(encoding="utf-8"))
            self.assertFalse((harness / "skills" / "agent-task").exists())

    def test_runner_rejects_harness_and_source_overlap(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            base = Path(temporary)
            _, fake_bin = self.make_harness(base)

            result = self.run_harness(EVALS, fake_bin, base / "calls.log")

            self.assertEqual(2, result.returncode)
            self.assertIn("overlap", result.stderr)
            self.assertFalse((base / "calls.log").exists())

    def test_runner_detects_a_revision_change_during_execution(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            base = Path(temporary)
            harness, fake_bin = self.make_harness(base)
            (base / "change-revision").touch()

            result = self.run_harness(harness, fake_bin, base / "calls.log")

            self.assertEqual(2, result.returncode)
            self.assertIn("changed", result.stderr)

    def test_ship_evals_route_review_configuration_to_the_fixture(self) -> None:
        ship_cases = [
            case
            for case in self.cases["evals"]
            if "ship mode" in case["prompt"] or case["prompt"].startswith("Ship the plan")
        ]
        for case in ship_cases:
            with self.subTest(case=case["id"]):
                fixture = FIXTURES / case["files"][0]
                review_config = fixture / ".config" / "agent-task" / "review-surfaces.md"
                self.assertTrue(review_config.is_file())
                self.assertIn("./.config/agent-task/review-surfaces.md", case["prompt"])
                self.assertIn(
                    "never read or write the user's default review configuration",
                    case["prompt"],
                )

    def test_ship_eval_targets_the_reachability_hole(self) -> None:
        case = next(case for case in self.cases["evals"] if "ship mode" in case["prompt"])
        expectations = " ".join(case["expectations"])
        self.assertIn("skill/references/tickets.md", expectations)
        self.assertIn("parent Epic", expectations)

    def test_plan_without_jira_authority_is_an_execution_case(self) -> None:
        case = next(
            case
            for case in self.cases["evals"]
            if "plan mode" in case["prompt"] and "no Jira-write authority" in case["prompt"]
        )
        expectations = " ".join(case["expectations"])
        self.assertIn("Pending Jira sync", expectations)
        self.assertIn("no Jira write", expectations)

    def test_ship_comment_idempotency_is_observable(self) -> None:
        case = next(case for case in self.cases["evals"] if case["id"] == 1)
        expectations = " ".join(case["expectations"])
        self.assertIn("recent comments", expectations)
        self.assertIn("no second comment", expectations)
        shim = (FIXTURES / case["files"][0] / "bin" / "acli").read_text(
            encoding="utf-8"
        )
        self.assertIn("agent-task-feedback:", shim)
        self.assertIn("comments", shim)

    def test_custom_status_behavior_has_a_structural_fixture_contract(self) -> None:
        case = next(case for case in self.cases["evals"] if case["id"] == 5)
        expectations = " ".join(case["expectations"])
        for phrase in ("In Review", "required target", "mismatched read-back"):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, expectations)

        fixture = FIXTURES / case["files"][0]
        config = (fixture / ".config" / "agent-task" / "ticket-statuses.md").read_text(
            encoding="utf-8"
        )
        review_block = config.split("## Transition: `pull-request-opened`", 1)[1].split(
            "## Transition:", 1
        )[0]
        self.assertIn("- **Target:** `In Review`", review_block)
        self.assertIn("- **Required:** `true`", review_block)

        required_case = next(case for case in self.cases["evals"] if case["id"] == 6)
        required_expectations = " ".join(required_case["expectations"])
        self.assertIn("unavailable required target", required_expectations)
        self.assertIn("no transition", required_expectations)

    def test_github_review_cases_define_static_provider_fixture_contracts(self) -> None:
        review_cases = {
            case["id"]: case
            for case in self.cases["evals"]
            if case["id"] in (7, 8, 9, 10, 11)
        }
        self.assertEqual({7, 8, 9, 10, 11}, set(review_cases))
        self.assertEqual(
            {"agent-task/github-review"},
            {case["files"][0] for case in review_cases.values()},
        )
        self.assertTrue(all("state_seed" not in case for case in review_cases.values()))
        expectations = {
            case_id: " ".join(case["expectations"])
            for case_id, case in review_cases.items()
        }
        for phrase in ("non-GitHub", "not applicable", "no Copilot dispatch"):
            self.assertIn(phrase, expectations[7])
        for phrase in (
            "both reviewRequests GraphQL pages",
            "both reviewThreads GraphQL pages",
            "fresh, cursor-complete exact-head review scan",
            "unresolved actionable finding",
            "blocks merge",
        ):
            self.assertIn(phrase, expectations[8])
        for phrase in (
            "pre-existing submitted exact-head review",
            "no dispatch",
            "no new review ID",
        ):
            self.assertIn(phrase, expectations[9])
        for phrase in (
            "immutable base.repo.id 9001",
            "state key github.com/9001/44",
            "review 4401",
        ):
            self.assertIn(phrase, expectations[10])
        for phrase in (
            "before it acquires the per-PR lock",
            "old head 5555555555555555555555555555555555555555",
            "ambiguous required dispatch state as merge-blocking",
        ):
            self.assertIn(phrase, expectations[11])

        gh_shim = (
            FIXTURES / "agent-task" / "github-review" / "bin" / "gh"
        ).read_text(encoding="utf-8")
        for observable in (
            "requested_reviewers",
            "reviewThreads",
            "UNRESOLVED_PAGE_2_FINDING",
            "NESTED_THREAD_PAGE_2_CONTEXT",
            '"id":9001',
        ):
            with self.subTest(observable=observable):
                self.assertIn(observable, gh_shim)


if __name__ == "__main__":
    unittest.main()
