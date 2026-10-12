#!/usr/bin/env python3
"""The root prompt-driven workflow is retired; the skill is the only lifecycle definition."""

from pathlib import Path
import subprocess
import unittest
from unittest.mock import patch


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
    "docs/archive",
)


class LegacyWorkflowRetiredTest(unittest.TestCase):
    def test_retired_files_are_absent(self) -> None:
        for name in RETIRED:
            with self.subTest(name=name):
                self.assertFalse((ROOT / name).exists())
    def test_no_product_text_points_at_a_home_directory_checkout(self) -> None:
        # Task initialization and audit records deliberately preserve the exact
        # task-owned worktree. The legacy guard applies to executable and
        # reader-facing repository content, not lifecycle evidence.
        result = subprocess.run(
            [
                "git", "grep", "-n", "-I", "-e", "~/dev/agent-tasks", "-e", "/Users/example-user",
                "--", ".", ":!docs/reviews", ":!docs/tasks", ":!logs",
                ":!comparison", ":!*.png",
                ":!tests/test_legacy_workflow_retired.py",
            ],
            cwd=ROOT,
            check=False,
            capture_output=True,
            text=True,
        )
        self.assertIn(result.returncode, (0, 1), result.stderr)
        violations = []
        for match in result.stdout.splitlines():
            name, number, _ = match.split(":", 2)
            path = Path(name)
            # Specifications retain the task's original requirements verbatim.
            # Only that verified seed is evidence; generated guidance stays guarded.
            if path.parent == Path("docs/specs") and path.name.startswith("SPEC-"):
                task = ROOT / "docs/tasks" / path.name.replace("SPEC-", "TASK-", 1)
                source = (ROOT / path).read_text(encoding="utf-8")
                marker = "## Original Requirements\n\n"
                if task.is_file() and source.count(marker) == 1:
                    prefix, seed = source.split(marker)
                    task_text = task.read_text(encoding="utf-8")
                    if all(heading in task_text for heading in (
                        "## Problem", "## Task Flow", "## Ticketing\n", "### Jira Project"
                    )):
                        requirements = task_text.split("## Problem", 1)[1].split("## Task Flow", 1)[0]
                        before, ticketing = ("## Problem" + requirements).split("## Ticketing\n", 1)
                        fields = ticketing[ticketing.index("### Jira Project"):]
                        expected = before + "## Ticketing\n\n" + fields
                        if seed.rstrip() == expected.rstrip() and int(number) > len((prefix + marker).splitlines()):
                            continue
            violations.append(match)
        self.assertEqual([], violations, "\n".join(violations))

    def test_original_requirements_exception_rejects_generated_ticketing_guidance(self) -> None:
        task = "## Problem\nOriginal\n\n## Ticketing\n\nTemplate guidance\n\n### Jira Project\nDEMO\n\n## Task Flow\n"
        spec = "# Spec\n\n## Original Requirements\n\n## Problem\nOriginal\n\n## Ticketing\n\nGenerated guidance\n\n### Jira Project\nDEMO\n"
        result = subprocess.CompletedProcess([], 0, "docs/specs/SPEC-example.md:10:Generated guidance\n", "")
        def read_text(path, **kwargs):
            return task if path.name == "TASK-example.md" else spec
        with patch("subprocess.run", return_value=result), patch.object(Path, "is_file", return_value=True), patch.object(Path, "read_text", read_text):
            with self.assertRaises(AssertionError):
                self.test_no_product_text_points_at_a_home_directory_checkout()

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
        self.assertIn(result.returncode, (0, 1), result.stderr)
        # This exact audited external-target convention is an explicit override;
        # the canonical portable default remains plural and every other use is guarded.
        external_evidence = (
            "docs/reports/VALIDATION-workflow-artifact-naming.md",
            "also preserved the target's existing singular `docs/task` convention for TASK,",
        )
        violations = []
        for match in result.stdout.splitlines():
            name, _, text = match.split(":", 2)
            if (name, text) != external_evidence:
                violations.append(match)
        self.assertEqual([], violations, "\n".join(violations))

    def test_singular_target_evidence_does_not_allow_product_default_drift(self) -> None:
        evidence = "also preserved the target's existing singular `docs/task` convention for TASK,"
        cases = (
            f"README.md:1:{evidence}\n",
            "docs/reports/VALIDATION-workflow-artifact-naming.md:1:Default TASK directory: docs/task\n",
        )
        for output in cases:
            with self.subTest(output=output), patch("subprocess.run", return_value=
                    subprocess.CompletedProcess([], 0, output, "")):
                with self.assertRaises(AssertionError):
                    self.test_tracked_text_uses_plural_task_directory()


if __name__ == "__main__":
    unittest.main()
