#!/usr/bin/env python3
"""Every rule must be loaded on the path that reaches the decision it governs.

A reference that names a Jira transition must be reachable only through tickets.md, and the
SKILL.md line that loads that mode must load tickets.md too. Every relative link inside the skill
must resolve. Every routed phase must invoke the router.
"""

from pathlib import Path
import re
import unittest


ROOT = Path(__file__).resolve().parents[1]
SKILL_ROOT = ROOT / "skills" / "agent-task"
SKILL = SKILL_ROOT / "SKILL.md"
REFERENCES = SKILL_ROOT / "references"

LINK = re.compile(r"\[[^\]]+\]\(([^)#]+)\)")
MODE_LINE = re.compile(r"- For `([a-z-]+)`, (.*?)(?=\n- For `|\n\n## )", re.S)


def normalized(path: Path) -> str:
    return " ".join(path.read_text(encoding="utf-8").split())


class ReferenceReachabilityTest(unittest.TestCase):
    def test_every_relative_link_in_the_skill_resolves(self) -> None:
        for document in [SKILL, *REFERENCES.glob("*.md")]:
            for target in LINK.findall(document.read_text(encoding="utf-8")):
                if "://" in target:
                    continue
                with self.subTest(document=document.name, target=target):
                    self.assertTrue((document.parent / target).is_file())

    def test_modes_that_transition_jira_load_the_status_lifecycle(self) -> None:
        skill = SKILL.read_text(encoding="utf-8")
        mode_lines = {mode: " ".join(body.split()) for mode, body in MODE_LINE.findall(skill)}
        self.assertIn("verify", mode_lines)
        self.assertIn("implement", mode_lines)

        for mode, body in mode_lines.items():
            references = [REFERENCES / name for name in re.findall(r"references/([a-z-]+\.md)", body)]
            self.assertTrue(references, f"{mode} loads no reference")
            for reference in references:
                text = normalized(reference)
                transitions = "`Done`" in text or "transition" in text.lower()
                if not transitions or reference.name == "tickets.md":
                    continue
                with self.subTest(mode=mode, reference=reference.name):
                    self.assertIn("[tickets.md](tickets.md)", text)
                    self.assertIn("references/tickets.md", body)

    def test_tickets_scope_names_every_mode_that_loads_it(self) -> None:
        skill = SKILL.read_text(encoding="utf-8")
        loaders = {
            mode for mode, body in MODE_LINE.findall(skill) if "references/tickets.md" in body
        }
        scope = normalized(REFERENCES / "tickets.md").split("## Preconditions", 1)[0]
        for mode in loaders:
            with self.subTest(mode=mode):
                self.assertIn(f"`{mode}`", scope)

    def test_every_routed_phase_invokes_the_router(self) -> None:
        for name in ("specification", "planning", "implementation", "verification", "build-all"):
            with self.subTest(reference=name):
                self.assertIn("using-agent-skills", normalized(REFERENCES / f"{name}.md"))
        initialization = normalized(REFERENCES / "initialization.md")
        self.assertIn("Do not invoke the router during prerequisite execution", initialization)
        self.assertIn("invoke `using-agent-skills` and route to `interview-me`", initialization)

    def test_init_loads_the_prerequisite_contract(self) -> None:
        skill = SKILL.read_text(encoding="utf-8")
        mode_lines = {mode: " ".join(body.split()) for mode, body in MODE_LINE.findall(skill)}

        self.assertIn("references/initialization.md", mode_lines["init"])
        self.assertIn("references/prerequisites.md", mode_lines["init"])
        initialization = normalized(REFERENCES / "initialization.md")
        self.assertIn("../assets/prerequisites.md", initialization)
        self.assertIn("~/.config/agent-task/prerequisites.md", initialization)

    def test_review_is_routed_and_its_findings_are_recorded_not_restated(self) -> None:
        implementation = normalized(REFERENCES / "implementation.md")
        self.assertIn("The routed skills own the practice", implementation)
        self.assertIn("This contract does not restate them", implementation)
        self.assertIn("`### Ticket Evidence` section", implementation)
        self.assertIn("Critical and Required", implementation)
        self.assertFalse((REFERENCES / "review.md").exists())
        self.assertFalse((ROOT / "docs" / "five-axis-review.md").exists())
        self.assertNotIn("review.md", normalized(SKILL))


if __name__ == "__main__":
    unittest.main()
