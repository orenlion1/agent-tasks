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
# Measured total after the complete worktree-state audit, no-start placeholder additions, and
# post-checkout IDE launch contract, executable terminal/redaction boundary, canonical path handling,
# documented read-back capability gate, persisted verification guard, optional degraded launch
# outcome, providerless launch acceptance, and wide angled Gantt layout guardrails. The protected
# pull-request merge ref also includes
# the current main-branch turn-logging reference, so this records the merge-ref measurement.
BUDGET_BYTES = 194_478


class ContextBudgetTest(unittest.TestCase):
    def test_loaded_skill_files_stay_within_the_recorded_byte_budget(self) -> None:
        sizes = {path.relative_to(ROOT).as_posix(): path.stat().st_size for path in LOADED}
        total = sum(sizes.values())
        self.assertLessEqual(
            total, BUDGET_BYTES, f"loaded skill files total {total} bytes: {sizes}"
        )


if __name__ == "__main__":
    unittest.main()
