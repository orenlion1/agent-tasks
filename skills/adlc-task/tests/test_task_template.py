#!/usr/bin/env python3
"""Behavioral contract for the user-facing ADLC task template."""

from pathlib import Path
import unittest


TEMPLATE = Path(__file__).resolve().parents[1] / "assets" / "TASK.md"


class TaskTemplateTest(unittest.TestCase):
    def test_embeds_ordered_skill_mode_guidance_without_legacy_step_names(self) -> None:
        text = TEMPLATE.read_text(encoding="utf-8")

        self.assertIn("## Task Flow", text)
        self.assertNotIn("Former task step", text)

        modes = ("init", "spec", "plan", "implement", "verify", "build-all")
        positions = [text.index(f"| `{mode}` |") for mode in modes]
        self.assertEqual(sorted(positions), positions)
        self.assertIn("run `spec` through `verify`", text)
        self.assertIn("Use `$adlc-task` in `spec` mode for this task file.", text)


if __name__ == "__main__":
    unittest.main()
