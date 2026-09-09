#!/usr/bin/env python3
"""Contract for unambiguous Codex plugin catalog skill paths."""

import json
from pathlib import Path
import re
import unittest


ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "skills" / "agent-task" / "SKILL.md"


class PluginCatalogSkillPathTest(unittest.TestCase):
    def test_catalog_visible_description_preserves_repeated_cache_segments(self) -> None:
        marketplace = json.loads(
            (ROOT / ".agents" / "plugins" / "marketplace.json").read_text()
        )
        manifest = json.loads((ROOT / ".codex-plugin" / "plugin.json").read_text())
        self.assertEqual(marketplace["name"], manifest["name"])

        frontmatter = SKILL.read_text(encoding="utf-8").split("---", 2)[1]
        match = re.search(r"^description:\s*(.+)$", frontmatter, re.MULTILINE)
        self.assertIsNotNone(match)
        description = match.group(1)

        self.assertLessEqual(len(description), 180)
        self.assertIn("concatenating", description)
        self.assertIn("entire listed suffix verbatim", description)
        self.assertIn("never deduplicate", description)
        self.assertIn("`agent-tasks/agent-tasks`", description)


if __name__ == "__main__":
    unittest.main()
