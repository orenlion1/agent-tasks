#!/usr/bin/env python3
"""Contract for task-flow diagram references and link targets."""

from pathlib import Path
import re
import unittest


ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "docs" / "diagrams" / "DIAGRAM-delivery-routing.md"


class TaskFlowDiagramTest(unittest.TestCase):
    def test_image_and_click_targets(self) -> None:
        text = SOURCE.read_text(encoding="utf-8")
        images = re.findall(r'(?:srcset|src)="([^"]+)"', text)
        self.assertTrue(images, "page embeds no rendered diagram images")
        for image in images:
            with self.subTest(image=image):
                self.assertTrue((SOURCE.parent / image).resolve().exists(), image)
        for target in re.findall(r'^\s*click\s+\w+\s+"([^"]+)"', text, re.MULTILINE):
            with self.subTest(target=target):
                self.assertTrue((SOURCE.parent / target).resolve().exists(), target)


if __name__ == "__main__":
    unittest.main()
