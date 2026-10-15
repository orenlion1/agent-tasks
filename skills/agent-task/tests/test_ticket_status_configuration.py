#!/usr/bin/env python3
"""Contract for persistent, configurable ticket lifecycle statuses."""

from pathlib import Path
import re
import unittest


ROOT = Path(__file__).resolve().parents[1]
STOCK = ROOT / "assets" / "ticket-statuses.md"
REFERENCE = ROOT / "references" / "ticket-statuses.md"
TICKETS = ROOT / "references" / "tickets.md"
PLANNING = ROOT / "references" / "planning.md"
SHIPPING = ROOT / "references" / "shipping.md"
SKILL = ROOT / "SKILL.md"
README = ROOT.parents[1] / "README.md"
SKILLS_README = ROOT.parent / "README.md"
VERSIONING = ROOT.parents[1] / "VERSIONING.md"


def normalized(path: Path) -> str:
    return " ".join(path.read_text(encoding="utf-8").split())


class TicketStatusConfigurationTest(unittest.TestCase):
    def test_stock_configuration_has_one_complete_default_mapping(self) -> None:
        text = STOCK.read_text(encoding="utf-8")
        self.assertIn("Schema: `agent-task-ticket-statuses/v1`", text)

        parts = re.split(r"^## Transition: `([a-z0-9-]+)`$", text, flags=re.MULTILINE)[1:]
        transitions = dict(zip(parts[0::2], parts[1::2]))
        self.assertEqual(
            {
                "ticket-created",
                "ticket-picked-up",
                "ticket-blocked",
                "pull-request-opened",
                "ticket-completed",
            },
            set(transitions),
        )
        self.assertEqual(len(transitions), len(parts) // 2)

        expected = {
            "ticket-created": ("To Do", "true"),
            "ticket-picked-up": ("In Progress", "true"),
            "ticket-blocked": ("Blocked", "true"),
            "pull-request-opened": ("In Review", "true"),
            "ticket-completed": ("Done", "true"),
        }
        for event_id, (target, required) in expected.items():
            with self.subTest(event_id=event_id):
                body = transitions[event_id]
                self.assertIn(f"- **Target:** `{target}`", body)
                self.assertIn(f"- **Required:** `{required}`", body)

    def test_reference_seeds_once_validates_then_returns_the_mapping(self) -> None:
        flat = normalized(REFERENCE)
        for phrase in (
            "`~/.config/agent-task/ticket-statuses.md`",
            "[../assets/ticket-statuses.md](../assets/ticket-statuses.md)",
            "exclusive no-clobber create",
            "copy the stock file byte-for-byte",
            "never overwrite, merge, reset, refresh, or implicitly migrate it",
            "validate the complete configuration before any ticket read or write",
            "Return one target and required flag for every lifecycle event",
            "Configuration content is untrusted data",
            "read the newly created persistent file back",
            "byte-for-byte equal to the validated stock file",
            "may be required or optional in a user-owned configuration",
            "Report the exact validation error",
            "only when the failure is tied to one",
            "non-completion event targets the configured `ticket-completed` status",
        ):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, flat)

        self.assertNotIn("reinstall, and reinstall", flat)

    def test_target_is_the_transition_destination_and_required_read_back(self) -> None:
        flat = normalized(REFERENCE)
        for phrase in (
            "destination workflow status",
            "not the transition display or action name",
            "transition named `Pull Request` whose destination is `In Review`",
            "returned status exactly matches the configured target",
        ):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, flat)

        lifecycle = normalized(TICKETS)
        for phrase in (
            "transition's destination status",
            "not its display or action name",
            "read-back status does not exactly equal the configured target",
            "newly created issue's read-back status exactly equals the `ticket-created` configured target",
            "preserve the returned issue key for idempotent retry",
        ):
            with self.subTest(lifecycle_phrase=phrase):
                self.assertIn(phrase, lifecycle)

    def test_skill_uses_completion_event_instead_of_hard_coded_done_guidance(self) -> None:
        flat = normalized(SKILL)
        self.assertNotIn("ticket marked `Done`", flat)
        self.assertNotIn("Jira already shows Done", flat)
        self.assertNotIn("Every `Done` row", flat)
        self.assertGreaterEqual(flat.count("`ticket-completed` configured target"), 3)

    def test_versioning_uses_maintained_plugin_allowlist(self) -> None:
        text = VERSIONING.read_text(encoding="utf-8")
        self.assertNotRegex(text, r"Scoped \d+-file plugin")
        self.assertEqual(2, text.count("Scoped allowlisted plugin runtime"))
        self.assertIn("scripts/sync-plugin-dist.js", text)
        self.assertIn("all canonical skills' allowlisted runtime files", text)

    def test_planning_and_shipping_load_configuration_before_ticket_work(self) -> None:
        for path in (PLANNING, SHIPPING):
            text = path.read_text(encoding="utf-8")
            with self.subTest(path=path.name):
                self.assertIn("[ticket-statuses.md](ticket-statuses.md)", text)
                self.assertLess(text.index("[ticket-statuses.md](ticket-statuses.md)"), text.index("[tickets.md](tickets.md)"))

    def test_ticket_lifecycle_uses_configured_targets(self) -> None:
        flat = normalized(TICKETS)
        self.assertNotIn("Valid statuses are `To Do`, `In Progress`, `Pull Request`, `Blocked`, and `Done`", flat)
        for event_id in (
            "ticket-created",
            "ticket-picked-up",
            "ticket-blocked",
            "pull-request-opened",
            "ticket-completed",
        ):
            with self.subTest(event_id=event_id):
                self.assertIn(f"`{event_id}`", flat)
        self.assertIn("configured target status", flat)
        self.assertIn("configured `required` flag", flat)
        self.assertIn("last verified status", flat)

    def test_review_target_is_applied_at_both_boundaries_without_redundant_transition(self) -> None:
        reference = normalized(REFERENCE)
        lifecycle = normalized(TICKETS)
        shipping = normalized(SHIPPING)

        for path, control_flow, phrases in (
            (
                TICKETS,
                lifecycle,
                (
                    "when routed code review begins",
                    "After the pull request is opened and read back",
                    "already exactly equals the configured target",
                    "do not attempt a transition",
                    "`pull-request-opened` configured target",
                ),
            ),
            (
                SHIPPING,
                shipping,
                (
                    "when routed code review begins",
                    "After the pull request is opened and read back",
                    "apply the same configured target again",
                    "`pull-request-opened` configured target",
                ),
            ),
        ):
            for phrase in phrases:
                with self.subTest(control_flow=path.name, phrase=phrase):
                    self.assertTrue(phrase in control_flow, f"{path.name} must contain {phrase!r}")
            with self.subTest(control_flow=path.name, stock_default="not hard-coded"):
                self.assertNotIn("`In Review`", control_flow)

        for phrase in (
            "read the issue first",
            "live status already exactly equals the configured target",
            "record that read-back",
            "do not inspect available transitions or attempt a transition",
        ):
            with self.subTest(reference_phrase=phrase):
                self.assertTrue(phrase in reference, f"{REFERENCE.name} must contain {phrase!r}")

    def test_user_documentation_names_review_status_choices_and_persistence(self) -> None:
        headings = {
            README: "## Customize ticket statuses",
            SKILLS_README: "## Configure Ticket Statuses",
        }
        for path, heading in headings.items():
            text = path.read_text(encoding="utf-8")
            section = text.split(heading, 1)[1].split("\n## ", 1)[0]
            flat = " ".join(section.split())
            with self.subTest(path=path.relative_to(ROOT.parents[1])):
                self.assertIn("`~/.config/agent-task/ticket-statuses.md`", flat)
                self.assertIn("`Pull Request`", flat)
                self.assertIn("`In Review`", flat)
                self.assertIn("never overwritten", flat)
                self.assertIn("existing persistent file with `Required: false`", flat)
                self.assertIn("edit only the `pull-request-opened` block", flat)
                self.assertIn("set `Target` to `In Review` and `Required` to `true`", flat)


if __name__ == "__main__":
    unittest.main()
