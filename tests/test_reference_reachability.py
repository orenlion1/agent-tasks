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
BUILD_ALL = REFERENCES / "build-all.md"
ORCHESTRATION = REFERENCES / "parallel-ticket-orchestration.md"
SHIPPING = REFERENCES / "shipping.md"
TICKETS = REFERENCES / "tickets.md"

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
        self.assertIn("ship", mode_lines)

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
        for name in ("specification", "planning", "shipping", "build-all"):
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
        shipping = normalized(REFERENCES / "shipping.md")
        self.assertIn("The routed skills own the practice", shipping)
        self.assertIn("This contract does not restate them", shipping)
        self.assertIn("`### Ticket Evidence` section", shipping)
        self.assertIn("Critical and Required", shipping)
        self.assertFalse((REFERENCES / "review.md").exists())
        self.assertFalse((ROOT / "docs" / "five-axis-review.md").exists())
        self.assertNotIn("review.md", normalized(SKILL))

    def test_parallel_orchestration_contract_is_reachable_before_batching(self) -> None:
        skill = normalized(SKILL)
        build_all = normalized(BUILD_ALL)
        tickets = normalized(TICKETS)

        self.assertIn("references/parallel-ticket-orchestration.md", skill)
        self.assertLess(
            skill.index("references/parallel-ticket-orchestration.md"),
            skill.index("before batching"),
        )
        self.assertIn("parallel-ticket-orchestration.md", build_all)
        self.assertLess(
            build_all.index("parallel-ticket-orchestration.md"),
            build_all.index("before shipping"),
        )
        self.assertIn(
            "[parallel ticket orchestration contract](parallel-ticket-orchestration.md)",
            tickets,
        )

    def test_parallel_orchestration_contract_covers_frontier_and_failure_rules(self) -> None:
        contract = normalized(ORCHESTRATION)
        for phrase in (
            "Every completion dependency has verified `ticket-completed` evidence",
            "ready frontier intersected with rows whose `Independently mergeable` value is exactly",
            "selects one next ready row and runs it sequentially",
            "recomputes the dependency-aware frontier",
            "A failed or blocked child blocks only its dependents",
            "Independent siblings remain eligible",
        ):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, contract)

    def test_parallel_orchestration_contract_covers_isolated_current_main_children(self) -> None:
        contract = normalized(ORCHESTRATION)
        for phrase in (
            "captures one current `origin/main` revision",
            "one dedicated worktree and branch",
            "atomic no-follow handoff",
            "prevents rename, replacement, and symlink substitution",
            "captured base revision",
            "declared `Mutable paths`",
            "must not hand off, cherry-pick, push, or open a protected PR",
        ):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, contract)

    def test_parallel_orchestration_contract_covers_child_scope_and_result_fields(self) -> None:
        contract = normalized(ORCHESTRATION)
        for phrase in (
            "direct `ship` invocation scoped to exactly one local Ticket ID",
            "logs/LOG-{slug}-{ticket}.md",
            '"ticket_id"',
            '"jira_key"',
            '"jira_status"',
            '"branch_revision"',
            '"status": "ready-for-reconciliation"',
            '"blocker"',
            "The parent is the only writer of shared inventory and shared log state",
            "The child process exits at that barrier",
        ):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, contract)

    def test_parallel_orchestration_contract_preserves_protected_delivery(self) -> None:
        contract = normalized(ORCHESTRATION)
        shipping = normalized(SHIPPING)
        for phrase in (
            "protected pull request",
            "required checks",
            "reads the pull request and remote merge revision",
            "reads Jira and per-ticket log state back",
            "verifies the exact live revision",
        ):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, contract)
        self.assertIn("A blanket bypass flag", contract)
        self.assertIn(
            "Never bypass credentials, independent approval, branch protection, required checks",
            shipping,
        )


if __name__ == "__main__":
    unittest.main()
