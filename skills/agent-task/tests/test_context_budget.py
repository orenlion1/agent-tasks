#!/usr/bin/env python3
"""Keeps the context-window load of the loaded skill files below a recorded budget."""

from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[1]
LOADED = [
    ROOT / "SKILL.md",
    *sorted((ROOT / "assets").glob("*.md")),
    *sorted((ROOT / "references").glob("*.md")),
]
# Measured total after the complete worktree-state audit and no-start placeholder additions.
BUDGET_BYTES = 186_049


class ContextBudgetTest(unittest.TestCase):
    def test_loaded_skill_files_stay_within_the_recorded_byte_budget(self) -> None:
        sizes = {path.relative_to(ROOT).as_posix(): path.stat().st_size for path in LOADED}
        total = sum(sizes.values())
        self.assertLessEqual(
            total, BUDGET_BYTES, f"loaded skill files total {total} bytes: {sizes}"
        )


if __name__ == "__main__":
    unittest.main()
