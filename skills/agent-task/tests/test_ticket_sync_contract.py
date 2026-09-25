#!/usr/bin/env python3
"""Contract for the Jira synchronization rules that ship inside the skill."""

from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[1]
TICKETS = ROOT / "references" / "tickets.md"
SHIPPING = ROOT / "references" / "shipping.md"


class TicketSyncContractTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.text = TICKETS.read_text(encoding="utf-8")
        cls.flat = " ".join(cls.text.split())

    def test_preflight_precedes_the_first_write_and_is_bounded(self) -> None:
        self.assertLess(self.text.index("## Synchronization Preflight"), self.text.index("## Synchronization\n"))
        self.assertIn("Complete the entire read-only preflight before the first Jira write", self.flat)
        self.assertIn("Search for the configured Epic within the configured project only", self.flat)
        self.assertIn("Look up each non-placeholder Jira key already stored in the inventory first", self.flat)
        self.assertIn("Never run an instance-wide query", self.flat)
        self.assertIn("Map one unambiguous existing child instead of creating a duplicate", self.flat)
        self.assertIn("before executing any create", self.flat)

    def test_writes_use_the_recorded_surface_and_never_invent_metadata(self) -> None:
        self.assertIn("through the surface recorded in the task's `Initialization Record`", self.flat)
        self.assertIn("never invent a version, key, status, URL, or completion evidence", self.flat)
        self.assertIn("never create a replacement because a local row is stale", self.flat)
        self.assertIn("A partial batch is never complete", self.flat)

    def test_blocked_has_a_rule(self) -> None:
        self.assertIn("Set the `ticket-blocked` configured target status on both the issue and its row only when", self.flat)
        self.assertIn("A failing test or an open review finding is the ticket's own work", self.flat)

    def test_review_transition_is_two_boundary_idempotent_and_read_back(self) -> None:
        self.assertIn("`pull-request-opened` configured target status", self.flat)
        self.assertIn("when routed code review begins", self.flat)
        self.assertIn("After the pull request is opened and read back", self.flat)
        self.assertIn("already exactly equals the configured target", self.flat)
        self.assertIn("do not attempt a transition", self.flat)
        self.assertIn("inspect the issue's available transitions", self.flat)
        self.assertIn("exact `pull-request-opened` configured target status", self.flat)
        self.assertIn("read the issue back and record the returned status", self.flat)
        self.assertIn("keep the last verified status in Jira and the inventory", self.flat)
        self.assertIn("continue the protected merge lifecycle", self.flat)
        self.assertIn("Authentication, authorization, connector, mutation, and read-back failures", self.flat)
        self.assertLess(
            self.flat.index("when routed code review begins"),
            self.flat.index("Never mark a ticket with the `ticket-completed`"),
        )

    def test_review_state_precedes_review_and_survives_ordinary_findings(self) -> None:
        shipping = " ".join(SHIPPING.read_text(encoding="utf-8").split())
        ordered_phrases = (
            "After focused tests pass",
            "apply the `pull-request-opened` configured target",
            "record the exact read-back",
            "perform the full-diff local five-axis review",
            "After the pull request is opened and read back",
            "apply the same configured target again",
            "record the idempotent second read-back",
        )
        missing = []
        for phrase in ordered_phrases:
            if phrase not in shipping:
                missing.append(phrase)
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, shipping)

        if not missing:
            positions = [shipping.index(phrase) for phrase in ordered_phrases]
            self.assertEqual(positions, sorted(positions))
        self.assertNotIn("configured external review surfaces", shipping)
        self.assertIn("before performing local five-axis review", shipping)

        self.assertIn(
            "retain that verified review status through ordinary finding, fix, and re-review cycles",
            self.flat,
        )
        self.assertIn(
            "never transition the issue back to the `ticket-picked-up` target for ordinary review findings",
            self.flat,
        )

    def test_evidence_commits_are_bounded_and_closure_is_single(self) -> None:
        self.assertIn("## Evidence Commits", self.text)
        self.assertIn("Never open a pull request whose only content is a status row", self.flat)
        self.assertIn("## Batch Closure", self.text)
        self.assertIn("Commit the closure evidence as one change through the protected path", self.flat)
        self.assertIn("Do not re-search the project for rows whose keys are already verified", self.flat)


if __name__ == "__main__":
    unittest.main()
