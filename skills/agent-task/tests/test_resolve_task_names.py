#!/usr/bin/env python3
"""Black-box tests for deterministic agent-task name resolution."""

import json
from pathlib import Path
import subprocess
import tempfile
import shutil
import unittest


SKILL_ROOT = Path(__file__).resolve().parents[1]
SCRIPT = SKILL_ROOT / "scripts" / "resolve_task_names.sh"


class ResolveTaskNamesTest(unittest.TestCase):
    def run_resolver(
        self,
        *,
        title: str = "Scheduled Maintenance",
        epic: str = "Maintenance Window",
        repository: str = "example-service",
        extra: tuple[str, ...] = (),
    ) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [
                str(SCRIPT),
                "--title",
                title,
                "--epic",
                epic,
                "--repository",
                repository,
                *extra,
            ],
            cwd=SKILL_ROOT,
            check=False,
            capture_output=True,
            text=True,
        )

    def test_configured_task_location_and_independent_copy_preserve_identity(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory).resolve(); repo=root/'service';repo.mkdir()
            config=repo/'workflow-artifact-naming.json'
            config.write_text('{"schema":"workflow-artifact-naming/v1","locations":{"TASK":"../tasks","SPEC":"../specs","LOG":"../logs"}}')
            before=config.read_bytes()
            copied=root/'independent-agent-task';shutil.copytree(SKILL_ROOT,copied)
            args=[str(copied/'scripts/resolve_task_names.sh'),'--title','İFoo','--epic','FİLE','--repository','service','--repository-root',str(repo)]
            first=subprocess.run(args,text=True,capture_output=True,cwd=root)
            self.assertEqual(first.returncode,0,first.stderr)
            expected={'branch':'feature/file','epic_or_ticket_id':'file','slug':'ifoo','task':'../tasks/TASK-ifoo.md','worktree':'../service-file'}
            self.assertEqual(json.loads(first.stdout),expected)
            self.assertEqual(subprocess.run(args,text=True,capture_output=True,cwd=repo).stdout,first.stdout)
            self.assertEqual(config.read_bytes(),before);self.assertFalse((root/'tasks').exists())

    def test_malformed_location_config_is_preserved_and_refused(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory); config=root/'workflow-artifact-naming.json';config.write_text('{invalid')
            result=self.run_resolver(extra=('--repository-root',str(root)))
            self.assertEqual(result.returncode,2);self.assertEqual(result.stdout,'');self.assertEqual(config.read_text(),'{invalid')

    def test_resolves_title_and_epic_independently(self) -> None:
        result = self.run_resolver()
        self.assertEqual(0, result.returncode, result.stderr)
        resolved = json.loads(result.stdout)

        self.assertEqual("scheduled-maintenance", resolved["slug"])
        self.assertEqual("maintenance-window", resolved["epic_or_ticket_id"])
        self.assertEqual("feature/maintenance-window", resolved["branch"])
        self.assertEqual(
            "../example-service-maintenance-window", resolved["worktree"]
        )
        self.assertEqual(
            "docs/tasks/TASK-scheduled-maintenance.md", resolved["task"]
        )

    def test_accepts_identical_normalized_title_and_epic(self) -> None:
        result = self.run_resolver(
            title="Load Search Recommendations",
            epic="Load--Search / Recommendations",
        )
        self.assertEqual(0, result.returncode, result.stderr)
        resolved = json.loads(result.stdout)

        self.assertEqual("load-search-recommendations", resolved["slug"])
        self.assertEqual(
            "load-search-recommendations", resolved["epic_or_ticket_id"]
        )

    def test_accepts_safe_repository_basename_characters(self) -> None:
        result = self.run_resolver(repository="example_service.v2")
        self.assertEqual(0, result.returncode, result.stderr)
        resolved = json.loads(result.stdout)

        self.assertEqual(
            "../example_service.v2-maintenance-window", resolved["worktree"]
        )

    def test_rejects_values_that_normalize_to_empty(self) -> None:
        for title in ("!!!", ""):
            with self.subTest(title=title):
                result = self.run_resolver(title=title)
                self.assertNotEqual(0, result.returncode)
                self.assertIn("title normalizes to an empty value", result.stderr)
                self.assertEqual("", result.stdout)

    def test_rejects_an_empty_repository_as_an_invalid_basename(self) -> None:
        result = self.run_resolver(repository="")
        self.assertNotEqual(0, result.returncode)
        self.assertIn("repository must be a non-empty basename", result.stderr)
        self.assertEqual("", result.stdout)

    def test_rejects_an_option_used_as_another_options_value(self) -> None:
        result = subprocess.run(
            [str(SCRIPT), "--title", "--epic", "Maintenance Window", "--repository", "repo"],
            cwd=SKILL_ROOT,
            check=False,
            capture_output=True,
            text=True,
        )

        self.assertNotEqual(0, result.returncode)
        self.assertIn("argument --title requires a value", result.stderr)
        self.assertEqual("", result.stdout)

    def test_cli_emits_resolved_json_and_has_no_write_mode(self) -> None:
        result = self.run_resolver()

        self.assertEqual(0, result.returncode, result.stderr)
        self.assertEqual(
            "docs/tasks/TASK-scheduled-maintenance.md",
            json.loads(result.stdout)["task"],
        )
        self.assertEqual("", result.stderr)

        rejected = self.run_resolver(title="T", epic="E", repository="r", extra=("--check",))
        self.assertNotEqual(0, rejected.returncode)
        self.assertIn("unrecognized argument: --check", rejected.stderr)


if __name__ == "__main__":
    unittest.main()
