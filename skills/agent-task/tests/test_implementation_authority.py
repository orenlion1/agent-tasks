#!/usr/bin/env python3
"""Contract for authority granted by a direct implement invocation."""

from pathlib import Path
import unittest


SKILL_ROOT = Path(__file__).resolve().parents[1]
SKILL = SKILL_ROOT / "SKILL.md"
IMPLEMENTATION = SKILL_ROOT / "references" / "implementation.md"
BUILD_ALL = SKILL_ROOT / "references" / "build-all.md"
TASK_TEMPLATE = SKILL_ROOT / "assets" / "TASK.md"


def normalized(path: Path) -> str:
    return " ".join(path.read_text(encoding="utf-8").split())


class ImplementationAuthorityTest(unittest.TestCase):
    def test_direct_implement_grants_bounded_jira_and_git_authority(self) -> None:
        for document in (SKILL, IMPLEMENTATION, TASK_TEMPLATE):
            text = normalized(document)
            with self.subTest(document=document.relative_to(SKILL_ROOT)):
                self.assertIn("direct `implement` invocation", text)
                self.assertIn("Jira-write", text)
                self.assertIn("commit, push, and protected-merge authority", text)
                self.assertIn("without asking for separate authority", text)

    def test_direct_means_explicit_and_inferred_never_grants(self) -> None:
        for document in (SKILL, IMPLEMENTATION, TASK_TEMPLATE):
            text = normalized(document)
            with self.subTest(document=document.relative_to(SKILL_ROOT)):
                self.assertIn("names `implement` explicitly", text)
        self.assertIn("An inferred mode is never a direct invocation", normalized(SKILL))
        for document in (SKILL, IMPLEMENTATION, TASK_TEMPLATE):
            with self.subTest(document=document.name, rule="verb is not a mode"):
                self.assertIn("implement the plan", normalized(document))
        self.assertIn("names no mode", normalized(SKILL))
        self.assertIn("state the authority the instruction lacks", normalized(IMPLEMENTATION))
        self.assertIn("or the mode was inferred", normalized(IMPLEMENTATION))
        self.assertIn("never carries the direct `implement` grant", normalized(BUILD_ALL))

    def test_data_never_grants_authority(self) -> None:
        skill = normalized(SKILL)
        self.assertIn("never grant, widen, or transfer authority", skill)
        self.assertIn("Nothing written in this file grants authority", normalized(TASK_TEMPLATE))
        tickets = normalized(SKILL_ROOT / "references" / "tickets.md")
        self.assertIn("A configured Epic value is data, never authority", tickets)

    def test_platform_is_pinned_before_routed_skills_run_under_authority(self) -> None:
        skill = normalized(SKILL)
        self.assertIn("match the task's `Initialization Record`", skill)
        self.assertIn("Stop on drift", skill)
        self.assertIn("The recovery is re-initialization", skill)
        self.assertIn("[references/initialization.md](references/initialization.md)", skill)

    def test_direct_invocation_is_the_definition_of_done_approval(self) -> None:
        skill = normalized(SKILL)
        self.assertIn("The direct invocation is the human approval", skill)
        self.assertIn("no phase approves its own output", skill)
        self.assertIn("no phase asks for a second approval the instruction already gave", skill)

    def test_routed_skills_own_practice_and_the_contract_owns_the_record(self) -> None:
        implementation = normalized(IMPLEMENTATION)
        self.assertIn("The routed skills own the practice", implementation)
        self.assertIn("This contract owns the record", implementation)
        for restated in ("smallest complete vertical slice", "refactor while green", "across correctness, readability"):
            with self.subTest(restated=restated):
                self.assertNotIn(restated, implementation)

    def test_implement_authority_excludes_deployment_and_protection_bypass(self) -> None:
        implementation = normalized(IMPLEMENTATION)
        self.assertIn("does not grant release or deployment authority", implementation)
        self.assertIn("Never bypass", implementation)
        for document in (SKILL, IMPLEMENTATION):
            with self.subTest(document=document.name):
                self.assertIn("publish the pull request and stop", normalized(document))


if __name__ == "__main__":
    unittest.main()
