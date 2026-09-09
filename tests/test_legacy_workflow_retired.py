#!/usr/bin/env python3
"""The root prompt-driven workflow is retired; the skill is the only lifecycle definition."""

from pathlib import Path
import subprocess
import unittest


ROOT = Path(__file__).resolve().parents[1]
RETIRED = (
    "TASK.md",
    "INIT-WORKFLOW.md",
    "SPEC-WORKFLOW.md",
    "PLAN-WORKFLOW.md",
    "TICKET-WORKFLOW.md",
    "BUILD-ALL-WORKFLOW.md",
    "example.md",
    "outline.txt",
    "PLAN.md",
    "examples/example-1.md",
    "examples/example-2.md",
    "examples/template.txt",
)


class LegacyWorkflowRetiredTest(unittest.TestCase):
    def test_retired_files_are_absent(self) -> None:
        for name in RETIRED:
            with self.subTest(name=name):
                self.assertFalse((ROOT / name).exists())
        self.assertTrue((ROOT / "docs" / "archive" / "EXPLORATION-PLAN.md").is_file())

    def test_no_product_text_points_at_a_home_directory_checkout(self) -> None:
        # Task initialization and audit records deliberately preserve the exact
        # task-owned worktree. The legacy guard applies to executable and
        # reader-facing repository content, not lifecycle evidence.
        result = subprocess.run(
            [
                "git", "grep", "-n", "-I", "-e", "~/dev/agent-tasks", "-e", "/Users/example-user",
                "--", ".", ":!docs/archive", ":!docs/reviews", ":!docs/tasks", ":!logs",
                ":!comparison", ":!*.png",
                ":!tests/test_legacy_workflow_retired.py",
            ],
            cwd=ROOT,
            check=False,
            capture_output=True,
            text=True,
        )
        self.assertEqual(1, result.returncode, result.stdout or result.stderr)

    def test_archived_turn_tools_open_with_archived_banners(self) -> None:
        for name in ("TURN-AUDITING.md", "TURN-WATCHER.md"):
            with self.subTest(name=name):
                opening = "\n".join(
                    (ROOT / "docs" / "archive" / name)
                    .read_text(encoding="utf-8")
                    .splitlines()[:5]
                ).lower()
                self.assertIn("archived", opening)

    def test_readme_hands_users_the_skill_template(self) -> None:
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        self.assertIn("skills/agent-task/assets/TASK.md", readme)
        self.assertNotIn("](TASK.md)", readme)

    def test_tracked_text_uses_plural_task_directory(self) -> None:
        result = subprocess.run(
            [
                "git", "grep", "-n", "-I", "-E", r"docs/task([^s]|$)", "--", ".",
                ":!docs/reviews", ":!tests/test_legacy_workflow_retired.py",
            ],
            cwd=ROOT,
            check=False,
            capture_output=True,
            text=True,
        )
        self.assertEqual(1, result.returncode, result.stdout or result.stderr)


if __name__ == "__main__":
    unittest.main()
