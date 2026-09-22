#!/usr/bin/env python3
"""Focused coverage for lifecycle routing into the parent-owned orchestration contract."""

from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[1]


def normalized(path: Path) -> str:
    return " ".join(path.read_text(encoding="utf-8").split())


class OrchestrationRoutingTest(unittest.TestCase):
    def test_public_skill_routes_admission_and_authority_to_canonical_references(self) -> None:
        skill = normalized(ROOT / "skills" / "agent-task" / "SKILL.md")

        self.assertIn(
            "[parallel ticket orchestration reference](references/parallel-ticket-orchestration.md)",
            skill,
        )
        self.assertIn("admission, isolation, child results, and reconciliation", skill)
        self.assertIn("[tickets.md](references/tickets.md) and [shipping.md](references/shipping.md)", skill)
        self.assertIn("status, evidence, protected delivery, release, deployment, and closure", skill)

    def test_build_all_routes_parent_reconciliation_before_shipping(self) -> None:
        build_all = normalized(ROOT / "skills" / "agent-task" / "references" / "build-all.md")

        self.assertIn(
            "[parallel ticket orchestration reference](parallel-ticket-orchestration.md)",
            build_all,
        )
        self.assertIn(
            "apply the [parallel ticket orchestration reference](parallel-ticket-orchestration.md) before shipping",
            build_all,
        )
        self.assertIn("parent waits for every child", build_all)
        self.assertIn("reconciles in inventory order from Jira and remote read-backs", build_all)
        self.assertIn("children never write shared plan, inventory, task, or log state", build_all)


if __name__ == "__main__":
    unittest.main()
