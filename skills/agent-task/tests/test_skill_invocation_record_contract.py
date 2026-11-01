#!/usr/bin/env python3
"""Contract that the installed plugin alone activates the record and states its limits."""

from pathlib import Path
import re
import unittest


ROOT = Path(__file__).resolve().parents[3]
SKILL_ROOT = ROOT / "skills" / "agent-task"
SKILL = SKILL_ROOT / "SKILL.md"
REFERENCE = SKILL_ROOT / "references" / "skill-invocation-records.md"
TURN_LOGGING = SKILL_ROOT / "references" / "turn-logging.md"
README = ROOT / "README.md"
HELPER = "record_skill_invocations.py"
DISTRIBUTED = ROOT / "plugin" / "skills" / "agent-task" / "references" / "skill-invocation-records.md"
SYNC = ROOT / "scripts" / "sync-plugin-dist.js"
# A claim of complete coverage is the one thing this record must never make.
OVERCLAIMS = (
    "complete coverage",
    "every invocation, everywhere, every time is achievable",
    "captures every skill invocation in every session",
    "guarantees every invocation",
)


def flat(path):
    return " ".join(path.read_text(encoding="utf-8").split())


class SkillInvocationRecordContractTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.reference = flat(REFERENCE) if REFERENCE.exists() else ""
        cls.turn_logging = flat(TURN_LOGGING)
        cls.skill = flat(SKILL)
        cls.readme = flat(README)

    def test_the_canonical_reference_exists_and_owns_the_schema(self):
        self.assertTrue(REFERENCE.is_file(), REFERENCE)
        self.assertIn("agent-task-skill-invocations/v1", self.reference)
        self.assertIn(HELPER, self.reference)

    def test_the_reference_names_both_evidence_sources_and_their_guarantees(self):
        for token in ("turn-boundary", "lifecycle-turn", "rollout-extract", "first-file-read",
                      "append", "extract", "validate"):
            with self.subTest(token=token):
                self.assertIn(token, self.reference)

    def test_the_reference_states_the_ordering_and_identity_rules(self):
        self.assertIn("append-only", self.reference)
        self.assertIn("sequence", self.reference)
        self.assertRegex(self.reference, r"invoking parent")
        self.assertRegex(self.reference, r"(?i)identity")

    def test_the_reference_gives_the_no_lifecycle_mode_procedure(self):
        self.assertRegex(self.reference, r"(?i)no lifecycle mode|without a lifecycle mode")
        self.assertIn("--session", self.reference)

    def test_the_reference_names_every_coverage_boundary(self):
        for boundary in ("lifecycle-turn scope", "repeat application",
                         "context-inlined", "announcement", "child agent",
                         "skill event type"):
            with self.subTest(boundary=boundary):
                self.assertRegex(self.reference, re.compile(re.escape(boundary), re.I))

    def test_the_reference_does_not_claim_complete_coverage(self):
        for overclaim in OVERCLAIMS:
            with self.subTest(overclaim=overclaim):
                self.assertNotIn(overclaim, self.reference.lower())
        self.assertRegex(self.reference, r"(?i)not achievable")

    def test_the_reference_leaves_claude_code_recording_alone(self):
        self.assertRegex(self.reference, r"(?i)claude code")
        self.assertRegex(self.reference, r"(?i)unchanged|not change|never change")

    def test_turn_logging_requires_the_structured_mirror(self):
        section = flat(TURN_LOGGING).split("Skill Invocations", 1)[1].split("## Safety", 1)[0]
        self.assertIn(HELPER, section)
        self.assertIn("skill-invocation-records.md", section)
        self.assertRegex(section, r"(?i)mirror")

    def test_the_skill_reaches_the_reference(self):
        self.assertIn("references/skill-invocation-records.md", self.skill)

    def test_the_readme_states_the_boundaries_for_a_reader_who_never_opens_the_skill(self):
        for boundary in ("repeat", "inlined", "lifecycle"):
            with self.subTest(boundary=boundary):
                self.assertRegex(self.readme, re.compile(boundary, re.I))
        self.assertIn("skill-invocation-records.md", self.readme)
        for overclaim in OVERCLAIMS:
            with self.subTest(overclaim=overclaim):
                self.assertNotIn(overclaim, self.readme.lower())

    def test_installing_the_plugin_ships_the_reference_and_the_helper(self):
        sync = SYNC.read_text(encoding="utf-8")
        self.assertIn("skills/agent-task/references/skill-invocation-records.md", sync)
        self.assertIn(f"skills/agent-task/scripts/{HELPER}", sync)
        self.assertTrue(DISTRIBUTED.is_file(), DISTRIBUTED)
        self.assertEqual(REFERENCE.read_bytes(), DISTRIBUTED.read_bytes())

    def test_every_relative_link_in_the_reference_resolves(self):
        for target in re.findall(r"\[[^\]]+\]\(([^)#]+)\)",
                                 REFERENCE.read_text(encoding="utf-8")):
            if "://" in target:
                continue
            with self.subTest(target=target):
                self.assertTrue((REFERENCE.parent / target).exists(), target)


if __name__ == "__main__":
    unittest.main()
