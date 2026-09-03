#!/usr/bin/env python3
"""Guard against drift between the root status contract and the skill's copy.

`PLAN-WORKFLOW.md` defines the ticket status lifecycle for the root workflow, and
`skills/adlc-task/references/tickets.md` folds the same rules in so the installed
skill is self-contained. Two copies drift. Each rule below names the phrase that
carries it in the skill and the phrase that carries it at the root; dropping or
rewording either side fails here rather than silently diverging.
"""

from pathlib import Path
import re
import unittest


ROOT = Path(__file__).resolve().parents[1]
PLAN_WORKFLOW = ROOT / "PLAN-WORKFLOW.md"
TICKETS = ROOT / "skills" / "adlc-task" / "references" / "tickets.md"

STATUSES = frozenset({"To Do", "In Progress", "Blocked", "Done"})

# rule -> (phrase required in the skill's Status Lifecycle, phrase required at the root)
SHARED_RULES = {
    "closed status vocabulary": (
        "Valid statuses are `To Do`, `In Progress`, `Blocked`, and `Done`",
        "Valid statuses are `To Do`, `In Progress`, `Blocked`, and `Done`",
    ),
    "planning seeds placeholders": (
        "`Jira Key: Pending Jira sync` and `Status: To Do`",
        "rows begin as `Pending Jira sync` / `To Do`",
    ),
    "placeholders replaced only by verified values": (
        "only with a live, read-back-verified value",
        "execution replaces them only with verified live values",
    ),
    "parent epic starts in progress": (
        "verify or transition the parent Epic to `In Progress`",
        "verify or transition the parent to `In Progress`",
    ),
    "queued children stay to do": (
        "leave queued children `To Do`",
        "leave queued children `To Do`",
    ),
    "child transitions at pickup and is read back": (
        "read it back before implementing",
        "read it back before implementation",
    ),
    "done requires a verified merge": (
        "merged through the protected path and the merge is read back from the remote",
        "merged through the protected path and read back from the remote",
    ),
    "done requires deployment evidence when applicable": (
        "deployed-revision and live read-back evidence",
        "deployed-revision and live read-back evidence",
    ),
    "parent waits on every child": (
        "every child and every scope-wide gate is verified",
        "every child and every scope-wide gate is verified",
    ),
    "one ticket at a time unless parallel is declared": (
        "independently mergeable parallel tickets",
        "independently mergeable parallel tickets",
    ),
    "history is never synthesized": (
        "Never backdate a transition, fabricate history, or move an issue backward",
        "Never backdate, fabricate, or move an issue backward",
    ),
    "jira ahead of evidence stops the run": (
        "leave it unchanged and stop",
        "leave it unchanged and stop",
    ),
    "unavailable transition fails closed": (
        "keep the last verified status",
        "keep the last verified status",
    ),
}


def normalized(path: Path) -> str:
    return " ".join(path.read_text(encoding="utf-8").split())


class StatusLifecycleDriftTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        tickets = TICKETS.read_text(encoding="utf-8")
        start = tickets.index("## Status Lifecycle")
        end = tickets.index("##", start + len("## Status Lifecycle"))
        cls.skill_section = " ".join(tickets[start:end].split())
        cls.root = normalized(PLAN_WORKFLOW)

    def test_every_shared_rule_survives_in_both_documents(self) -> None:
        for rule, (skill_phrase, root_phrase) in SHARED_RULES.items():
            with self.subTest(rule=rule, document="skill"):
                self.assertIn(skill_phrase, self.skill_section)
            with self.subTest(rule=rule, document="root"):
                self.assertIn(root_phrase, self.root)

    def test_neither_document_introduces_an_unshared_status(self) -> None:
        pattern = re.compile(r"`(To Do|In Progress|Blocked|Done|[A-Z][a-z]+(?: [A-Z][a-z]+)?)`")

        skill_statuses = {
            match for match in pattern.findall(self.skill_section) if match in STATUSES
        }
        self.assertEqual(skill_statuses, set(STATUSES))

        for candidate in pattern.findall(self.skill_section):
            with self.subTest(candidate=candidate):
                if candidate in STATUSES:
                    continue
                # A capitalized backticked token in the status section that is not a
                # canonical status must not be presented as one.
                self.assertNotIn(f"status `{candidate}`", self.skill_section)
                self.assertNotIn(f"transition to `{candidate}`", self.skill_section)


if __name__ == "__main__":
    unittest.main()
