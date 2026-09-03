#!/usr/bin/env python3
"""Contract for task-flow identity and link targets."""

from pathlib import Path
import re
import unittest


ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "docs" / "diagrams" / "TASK-FLOW-DIAGRAM.md"


class TaskFlowDiagramTest(unittest.TestCase):
    def test_identity_label_and_click_targets(self) -> None:
        text = SOURCE.read_text(encoding="utf-8")
        self.assertIn("docs/tasks/TASK-{slug}.md", text)
        for target in re.findall(r'^\s*click\s+\w+\s+"([^"]+)"', text, re.MULTILINE):
            with self.subTest(target=target):
                self.assertTrue((SOURCE.parent / target).resolve().exists(), target)


if __name__ == "__main__":
    unittest.main()
