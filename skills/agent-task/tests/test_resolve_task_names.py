#!/usr/bin/env python3
"""Behavioral tests for deterministic agent-task name resolution."""

from importlib.util import module_from_spec, spec_from_file_location
import json
from pathlib import Path
import subprocess
import sys
import unittest


SKILL_ROOT = Path(__file__).resolve().parents[1]
SCRIPT = SKILL_ROOT / "scripts" / "resolve_task_names.py"


def load_resolver():
    spec = spec_from_file_location("resolve_task_names", SCRIPT)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Unable to load {SCRIPT}")
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class ResolveTaskNamesTest(unittest.TestCase):
    def test_resolves_title_and_epic_independently(self) -> None:
        resolver = load_resolver()

        resolved = resolver.resolve_names(
            title="Scheduled Maintenance",
            epic="Maintenance Window",
            repository="example-service",
        )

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
        resolver = load_resolver()

        resolved = resolver.resolve_names(
            title="Load Search Recommendations",
            epic="Load--Search / Recommendations",
            repository="example-service",
        )

        self.assertEqual("load-search-recommendations", resolved["slug"])
        self.assertEqual(
            "load-search-recommendations", resolved["epic_or_ticket_id"]
        )

    def test_accepts_safe_repository_basename_characters(self) -> None:
        resolver = load_resolver()

        resolved = resolver.resolve_names(
            title="Scheduled Maintenance",
            epic="Maintenance Window",
            repository="example_service.v2",
        )

        self.assertEqual(
            "../example_service.v2-maintenance-window", resolved["worktree"]
        )

    def test_rejects_values_that_normalize_to_empty(self) -> None:
        resolver = load_resolver()

        with self.assertRaisesRegex(ValueError, "title normalizes to an empty value"):
            resolver.resolve_names(
                title="!!!", epic="Maintenance Window", repository="example-service"
            )

    def test_cli_emits_resolved_json_and_has_no_write_mode(self) -> None:
        result = subprocess.run(
            [
                sys.executable,
                str(SCRIPT),
                "--title",
                "Scheduled Maintenance",
                "--epic",
                "Maintenance Window",
                "--repository",
                "example-service",
            ],
            cwd=SKILL_ROOT,
            check=False,
            capture_output=True,
            text=True,
        )

        self.assertEqual(0, result.returncode, result.stderr)
        self.assertEqual(
            "docs/tasks/TASK-scheduled-maintenance.md",
            json.loads(result.stdout)["task"],
        )
        self.assertEqual("", result.stderr)

        rejected = subprocess.run(
            [sys.executable, str(SCRIPT), "--title", "T", "--epic", "E", "--repository", "r", "--check"],
            cwd=SKILL_ROOT,
            check=False,
            capture_output=True,
            text=True,
        )
        self.assertNotEqual(0, rejected.returncode)
        self.assertIn("unrecognized arguments: --check", rejected.stderr)


if __name__ == "__main__":
    unittest.main()
