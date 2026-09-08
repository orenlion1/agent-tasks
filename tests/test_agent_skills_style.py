#!/usr/bin/env python3
"""Contracts that keep agent-task aligned with the pinned Agent Skills anatomy."""

from pathlib import Path
import re
import unittest


ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "skills" / "agent-task" / "SKILL.md"


class AgentSkillsStyleTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.skill = SKILL.read_text(encoding="utf-8")

    def section(self, heading: str) -> str:
        return self.skill.split(f"## {heading}", 1)[1].split("\n## ", 1)[0]

    def test_skill_uses_the_standard_entry_point_shape(self) -> None:
        self.assertIn("# Agent Task\n", self.skill)
        headings = [
            "## Overview",
            "## When to Use",
            "## Common Rationalizations",
            "## Red Flags",
            "## Verification",
        ]
        positions = [self.skill.index(heading) for heading in headings]
        self.assertEqual(sorted(positions), positions)

    def test_common_rationalizations_use_the_upstream_table_pattern(self) -> None:
        rationalizations = self.section("Common Rationalizations")
        self.assertRegex(
            rationalizations,
            re.compile(
                r"\| Rationalization \| Reality \|\n"
                r"\| --- \| --- \|\n"
                r"(?:\| .+ \| .+ \|\n)+"
            ),
        )

    def test_verification_is_an_evidence_checklist(self) -> None:
        verification = self.section("Verification")
        checks = re.findall(r"^- \[ \] .+$", verification, re.MULTILINE)
        self.assertGreaterEqual(len(checks), 5)
        self.assertIn("read-back", verification.lower())


if __name__ == "__main__":
    unittest.main()
