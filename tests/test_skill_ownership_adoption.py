#!/usr/bin/env python3
"""This repository obeys the skill ownership contract it carries."""

import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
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
    **{path.stem: path.relative_to(ROOT).as_posix() for path in (ROOT / "skill_evals/cases").glob("*.json")},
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

    def test_audit_gate_passes_here_and_fails_with_corrections_on_a_finding(self) -> None:
        gate = [sys.executable, "skills/skill-ownership/scripts/ownership.py", "audit",
                "--fail-on-findings", "--repository"]
        clean = subprocess.run(gate + ["."], cwd=ROOT, capture_output=True, text=True, check=False)
        self.assertEqual(clean.returncode, 0, clean.stdout + clean.stderr)
        self.assertIn("No findings.", clean.stdout)
        # Policy coverage advice may follow a clean audit; a correction to apply may not.
        self.assertEqual(clean.stderr, "")
        self.assertNotIn("Refactor the root files into a routing table", clean.stdout)
        with tempfile.TemporaryDirectory() as directory:
            copy = Path(directory) / "repository"
            shutil.copytree(ROOT, copy, ignore=shutil.ignore_patterns(
                ".git", ".codegraph", "node_modules", "logs", "docs", "__pycache__"))
            unrouted = copy / "skills" / "unrouted-example"
            unrouted.mkdir()
            (unrouted / "SKILL.md").write_text(
                '---\nname: unrouted-example\ndescription: "Example. Use when testing."\n---\n\n'
                "# Unrouted Example\n", encoding="utf-8")
            dirty = subprocess.run(
                gate + [str(copy)], cwd=ROOT, capture_output=True, text=True, check=False)
        self.assertEqual(dirty.returncode, 1, dirty.stdout + dirty.stderr)
        self.assertIn("blocking finding(s)", dirty.stderr)
        self.assertIn("## Suggested corrections", dirty.stdout)
        self.assertIn(
            "| Example | [unrouted-example](skills/unrouted-example/SKILL.md) |", dirty.stdout)

    def test_ci_gates_on_the_audit_even_when_the_checks_fail(self) -> None:
        workflow = (ROOT / ".github" / "workflows" / "tests.yml").read_text(encoding="utf-8")
        self.assertIn(
            "        if: always()\n        run: python3 skills/skill-ownership/scripts/"
            "ownership.py audit --repository . --fail-on-findings\n", workflow)
        self.assertFalse((ROOT / "scripts" / "audit-skill-ownership.py").exists())

    def test_no_workflow_gives_an_agent_write_access(self) -> None:
        # The carried skill offers an agent fix workflow; this public repository does not adopt it.
        for workflow in (ROOT / ".github/workflows").glob("*.y*ml"):
            with self.subTest(workflow=workflow.name):
                self.assertNotIn("claude-code-action", workflow.read_text(encoding="utf-8"))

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
        for path in (ROOT / "skills").glob("*/SKILL.md"):
            self.assertIn(path.parent.name, CASE_FILES)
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
