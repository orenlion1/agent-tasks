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
# Measured total after the DTS-2 reduction; the loaded set was 166,055 bytes before it.
BUDGET_BYTES = 162_487


class ContextBudgetTest(unittest.TestCase):
    def test_loaded_skill_files_stay_within_the_recorded_byte_budget(self) -> None:
        sizes = {path.relative_to(ROOT).as_posix(): path.stat().st_size for path in LOADED}
        total = sum(sizes.values())
        self.assertLessEqual(
            total, BUDGET_BYTES, f"loaded skill files total {total} bytes: {sizes}"
        )


if __name__ == "__main__":
    unittest.main()
