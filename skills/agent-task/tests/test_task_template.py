#!/usr/bin/env python3
"""Behavioral contract for the user-facing agent-task template."""

from pathlib import Path
import unittest


TEMPLATE = Path(__file__).resolve().parents[1] / "assets" / "TASK.md"


class TaskTemplateTest(unittest.TestCase):
    def test_offers_the_optional_interview_immediately_after_acceptance_tests(self) -> None:
        text = TEMPLATE.read_text(encoding="utf-8")

        acceptance_tests = text.index("## Acceptance Tests")
        interview = text.index("## Interview Me")
        root_cause = text.index("## Root Cause")

        self.assertLess(acceptance_tests, interview)
        self.assertLess(interview, root_cause)
        self.assertIn(
            "Extracts what the user actually wants instead of what they think they should want.",
            text,
        )
        self.assertIn("To proceed to interview, enter yes:", text)

    def test_embeds_ordered_skill_mode_guidance_without_legacy_step_names(self) -> None:
        text = TEMPLATE.read_text(encoding="utf-8")

        self.assertIn("## Task Flow", text)
        self.assertNotIn("Former task step", text)

        modes = ("init", "spec", "plan", "ship", "build-all")
        positions = [text.index(f"| `{mode}` |") for mode in modes]
        self.assertEqual(sorted(positions), positions)
        self.assertIn("run `spec`, `plan`, and `ship`", text)
        self.assertIn("Use `$agent-task` in `spec` mode for this task file.", text)
        for removed in ("implement", "verify", "status"):
            self.assertNotIn(f"| `{removed}` |", text)

    def test_carries_an_initialization_record_that_init_fills(self) -> None:
        text = TEMPLATE.read_text(encoding="utf-8")
        self.assertLess(text.index("### Release (Optional)"), text.index("## Task Flow"))
        self.assertLess(text.index("## Task Flow"), text.index("## Initialization Record"))
        record = text.split("## Initialization Record", 1)[1]
        for field in ("Branch", "Worktree", "Platform", "Ticket surface", "Verification", "IDE launch"):
            with self.subTest(field=field):
                self.assertIn(f"- {field}: `Pending init`", record)
        self.assertNotIn("- Jira surface:", record)

    def test_explains_that_direct_build_all_needs_no_second_authority_prompt(self) -> None:
        flat = " ".join(TEMPLATE.read_text(encoding="utf-8").split())
        self.assertIn("direct `build-all` invocation", flat)
        self.assertIn("release and deployment authority", flat)
        self.assertIn("without asking for separate authority", flat)
        self.assertNotIn("Add explicit commit, push, merge, Jira-write", flat)


if __name__ == "__main__":
    unittest.main()
