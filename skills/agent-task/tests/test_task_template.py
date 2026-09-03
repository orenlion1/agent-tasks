#!/usr/bin/env python3
"""Behavioral contract for the user-facing agent-task template."""

from pathlib import Path
import unittest


TEMPLATE = Path(__file__).resolve().parents[1] / "assets" / "TASK.md"


class TaskTemplateTest(unittest.TestCase):
    def test_embeds_ordered_skill_mode_guidance_without_legacy_step_names(self) -> None:
        text = TEMPLATE.read_text(encoding="utf-8")

        self.assertIn("## Task Flow", text)
        self.assertNotIn("Former task step", text)

        modes = ("init", "spec", "plan", "implement", "verify", "build-all", "status")
        positions = [text.index(f"| `{mode}` |") for mode in modes]
        self.assertEqual(sorted(positions), positions)
        self.assertIn("run `spec` through `verify`", text)
        self.assertIn("Use `$agent-task` in `spec` mode for this task file.", text)

    def test_carries_an_initialization_record_that_init_fills(self) -> None:
        text = TEMPLATE.read_text(encoding="utf-8")
        self.assertLess(text.index("### Release (Optional)"), text.index("## Task Flow"))
        self.assertLess(text.index("## Task Flow"), text.index("## Initialization Record"))
        record = text.split("## Initialization Record", 1)[1]
        for field in ("Branch", "Worktree", "Platform", "Jira surface", "Verification"):
            with self.subTest(field=field):
                self.assertIn(f"- {field}: `Pending init`", record)


if __name__ == "__main__":
    unittest.main()
