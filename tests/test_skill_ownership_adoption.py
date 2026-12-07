#!/usr/bin/env python3
"""This repository obeys the skill ownership contract it carries."""

import json
from pathlib import Path
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
CLAUSE = (
    "This document routes requests to their owners. Each owner holds its workflow, guidance, "
    "and verification; follow the owner rather than restating or overriding it here. "
    "Everything else here is policy that no owner covers, and where such a policy limits an "
    "owner, the limit holds."
)
CASE_FILES = {
    "agent-task": "skills/agent-task/evals/cases/agent-task.json",
    "external-docs": "skills/external-docs/evals/cases/external-docs.json",
    "open-edit-close-execute": "skills/external-docs/evals/cases/open-edit-close-execute.json",
    "workflow-artifact-naming": "skills/external-docs/evals/cases/workflow-artifact-naming.json",
    "skill-ownership": "skills/external-docs/evals/cases/skill-ownership.json",
    "skill-sync": "skills/external-docs/evals/cases/skill-sync.json",
    "repository-delivery": ".agents/skills/repository-delivery/evals/cases/repository-delivery.json",
}


class SkillOwnershipAdoptionTest(unittest.TestCase):
    def test_carried_checks_pass(self) -> None:
        result = subprocess.run(
            [sys.executable, "skills/skill-ownership/scripts/ownership.py", "check",
             "--repository", "."],
            cwd=ROOT, capture_output=True, text=True, check=False,
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("lock: Skill Sync lock matches the carried copy", result.stdout)
        self.assertIn("size-ratchet: no SKILL.md grew", result.stdout)

    def test_root_files_open_with_the_clause_and_route_every_skill(self) -> None:
        agents = (ROOT / "AGENTS.md").read_text(encoding="utf-8")
        self.assertEqual(agents, (ROOT / "CLAUDE.md").read_text(encoding="utf-8"))
        preamble = agents.split("\n## ", 1)[0].splitlines()
        self.assertEqual(" ".join(" ".join(preamble[1:]).split()), CLAUSE)
        for skill in sorted(p.name for p in (ROOT / "skills").iterdir() if p.is_dir()):
            self.assertIn(f"](skills/{skill}/SKILL.md)", agents)
        for local in ("repository-delivery", "release-plugin"):
            self.assertIn(f"](.agents/skills/{local}/SKILL.md)", agents)

    def test_moved_workflow_lives_in_its_owner_and_not_in_the_root_files(self) -> None:
        agents = (ROOT / "AGENTS.md").read_text(encoding="utf-8")
        owner = (ROOT / ".agents/skills/repository-delivery/SKILL.md").read_text(encoding="utf-8")
        for rule in ("Set a documentation write cutoff", "gh pr merge --match-head-commit",
                     "Preserve existing raw events and historical evidence byte-for-byte"):
            self.assertIn(rule, owner)
            self.assertNotIn(rule, agents)

    def test_every_skill_has_an_eval_case_meeting_the_minimums(self) -> None:
        for skill, relative in CASE_FILES.items():
            with self.subTest(skill=skill):
                case = json.loads((ROOT / relative).read_text(encoding="utf-8"))
                self.assertEqual(case["skill_name"], skill)
                self.assertGreaterEqual(len(case["trigger"]["positive"]), 3)
                self.assertGreaterEqual(len(case["trigger"]["negative"]), 2)
                self.assertGreaterEqual(len(case["evals"]), 1)
                for negative in case["trigger"]["negative"]:
                    # The lifecycle case runs inside the upstream harness catalog, so an
                    # owner may be a harness skill; it must still name one.
                    self.assertTrue(negative["owner"].strip())
                for behavioral in case["evals"]:
                    self.assertTrue(behavioral["expectations"])

    def test_carried_skill_is_repository_governance_and_stays_out_of_the_plugin(self) -> None:
        distributed = [p.relative_to(ROOT).as_posix() for p in (ROOT / "plugin").rglob("*")]
        governance = ("skill-ownership", "skill-sync", "repository-delivery")
        self.assertFalse([p for p in distributed if any(name in p for name in governance)])
        package = json.loads((ROOT / "package.json").read_text(encoding="utf-8"))
        self.assertFalse([p for p in package["files"] if any(name in p for name in governance)])


if __name__ == "__main__":
    unittest.main()
