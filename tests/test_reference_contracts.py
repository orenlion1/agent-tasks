#!/usr/bin/env python3
"""Structural tests that reject silent contract escape hatches."""

from pathlib import Path
import re
import unittest


ROOT = Path(__file__).resolve().parents[1]
REFERENCES = ROOT / "skills" / "agent-task" / "references"
KNOWN_HEADINGS = {
    "artifacts.md": {"Scope", "Destination and Naming", "Durable Index", "Retirement"},
    "build-all.md": set(),
    "implementation.md": set(),
    "initialization.md": {
        "Prerequisite Preflight", "Draft the Task",
        "Inputs", "Resolve Identity", "Establish the Checkout", "Create the Task",
        "Re-initialize on Drift", "Verify",
    },
    "prerequisites.md": {"Configuration and Composition"},
    "planning.md": set(),
    "specification.md": set(),
    "tickets.md": {
        "Preconditions", "Inventory", "Synchronization Preflight", "Synchronization",
        "Status Lifecycle", "Evidence Commits", "Batch Closure",
        "Implementation Feedback Comments", "Boundaries",
    },
    "turn-logging.md": {
        "Resolve and Initialize", "Turn Entry", "Agent Feedback", "Skill Invocations",
        "Safety and Trust", "Jira Projection", "Completion and Recovery",
    },
    "verification.md": set(),
}


class ReferenceContractsTest(unittest.TestCase):
    def test_level_two_headings_are_a_closed_set(self) -> None:
        self.assertEqual(set(KNOWN_HEADINGS), {path.name for path in REFERENCES.glob("*.md")})
        for name, expected in KNOWN_HEADINGS.items():
            actual = {
                line.removeprefix("## ")
                for line in (REFERENCES / name).read_text(encoding="utf-8").splitlines()
                if line.startswith("## ")
            }
            if name == "prerequisites.md":
                prerequisite_headings = {
                    heading for heading in actual if heading.startswith("Prerequisite:")
                }
                self.assertTrue(prerequisite_headings)
                for heading in prerequisite_headings:
                    self.assertRegex(heading, r"^Prerequisite: `[a-z0-9-]+`$")
                actual -= prerequisite_headings
            with self.subTest(reference=name):
                self.assertEqual(expected, actual)

    def test_gate_bullets_have_no_escape_hatch_language(self) -> None:
        gate = re.compile(r"\b(done|review|preflight|authority)\b", re.IGNORECASE)
        escape = re.compile(r"\b(skip|except|unless)\b", re.IGNORECASE)
        for path in REFERENCES.glob("*.md"):
            bullets: list[tuple[int, str]] = []
            start = 0
            parts: list[str] = []
            for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
                if line.startswith("- "):
                    if parts:
                        bullets.append((start, " ".join(parts)))
                    start, parts = number, [line]
                elif parts and (line.startswith("  ") or not line):
                    parts.append(line.strip())
                elif parts:
                    bullets.append((start, " ".join(parts)))
                    start, parts = 0, []
            if parts:
                bullets.append((start, " ".join(parts)))
            for number, bullet in bullets:
                if gate.search(bullet):
                    with self.subTest(reference=path.name, line=number):
                        self.assertIsNone(escape.search(bullet), bullet)

    def test_deployment_authority_is_explicit_or_inherited_from_direct_build_all(self) -> None:
        build_all = " ".join((REFERENCES / "build-all.md").read_text(encoding="utf-8").split())
        verification = " ".join((REFERENCES / "verification.md").read_text(encoding="utf-8").split())
        self.assertIn("direct `build-all` invocation", build_all)
        self.assertIn("release and deployment authority", build_all)
        self.assertIn("direct `build-all` grant", verification)
        self.assertIn("release and deployment authority", verification)

    def test_specification_excludes_ticketing_preamble(self) -> None:
        flat = " ".join((REFERENCES / "specification.md").read_text(encoding="utf-8").split())
        self.assertIn("exclude the prose immediately below `## Ticketing`", flat)
        self.assertIn("`### Jira Project` through `### Release (Optional)`", flat)


if __name__ == "__main__":
    unittest.main()
