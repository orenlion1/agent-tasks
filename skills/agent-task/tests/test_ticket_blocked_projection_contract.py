#!/usr/bin/env python3
"""Regression contract for verified Jira blocked-state projection."""

from pathlib import Path
import hashlib
import re
import unicodedata
import unittest


ROOT = Path(__file__).resolve().parents[1]
REPO = ROOT.parents[1]
TICKETS = ROOT / "references" / "tickets.md"
SHIPPING = ROOT / "references" / "shipping.md"
MIRROR = REPO / "plugin" / "skills" / "agent-task"
CUSTOM_STATUS = (
    REPO / "skills" / "agent-task" / "evals" / "fixtures" / "agent-task" / "custom-status"
    / ".config" / "agent-task" / "ticket-statuses.md"
)


def normalized(path: Path) -> str:
    return " ".join(path.read_text(encoding="utf-8").split())


def configured_targets(path: Path) -> dict[str, str]:
    text = path.read_text(encoding="utf-8")
    blocks = re.split(r"^## Transition: `([a-z0-9-]+)`$", text, flags=re.MULTILINE)[1:]
    return {
        event: re.search(r"^- \*\*Target:\*\* `([^`]+)`$", body, flags=re.MULTILINE).group(1)
        for event, body in zip(blocks[0::2], blocks[1::2])
    }


def canonical_blocker_instance(
    blocker_kind: str,
    blocker_source: str,
    immutable_resource_id: str,
    reason_code: str,
) -> str:
    raw_fields = (blocker_kind, blocker_source, immutable_resource_id, reason_code)
    if any("\x1f" in value for value in raw_fields):
        raise ValueError("canonical blocker identity rejects U+001F")
    fields = tuple(
        " ".join(unicodedata.normalize("NFKC", value).split()).casefold()
        for value in raw_fields
    )
    if not all(fields):
        raise ValueError("canonical blocker identity requires every field")
    encoded = tuple(field.encode("utf-8") for field in fields)
    payload = b"".join(str(len(field)).encode("ascii") + b":" + field for field in encoded)
    return f"sha256:{hashlib.sha256(payload).hexdigest()}"


class TicketBlockedProjectionContractTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.tickets = normalized(TICKETS)
        cls.shipping = normalized(SHIPPING)
        cls.mirror_tickets = normalized(MIRROR / "references" / "tickets.md")
        cls.mirror_shipping = normalized(MIRROR / "references" / "shipping.md")
        cls.custom_targets = configured_targets(CUSTOM_STATUS)

    def test_only_external_conditions_can_trigger_blocked(self) -> None:
        for phrase in (
            "### Verified External-Blocker Projection",
            "missing credential",
            "unavailable connector or required transition",
            "required external approval",
            "failed external dependency",
            "Ordinary test failures, open review findings",
            "never trigger the `ticket-blocked` destination",
        ):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, self.tickets)

    def test_blocked_event_is_read_transition_readback_and_inventory_gated(self) -> None:
        ordered = (
            "Read the current Jira workflow status before inspecting "
            "transitions or attempting any mutation",
            "Resolve the configured `ticket-blocked` destination by exact destination status",
            "stock configuration: `Blocked`",
            "never by transition action, display, or name",
            "already exactly equals the resolved `ticket-blocked` destination",
            "zero transition attempts",
            "attempt at most one transition for the event",
            "Read the issue back immediately",
            "exactly equal the resolved `ticket-blocked` destination before",
        )
        for phrase in ordered:
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, self.tickets)
        positions = [self.tickets.index(phrase) for phrase in ordered]
        self.assertEqual(positions, sorted(positions))

    def test_failures_preserve_verified_state_and_retry_evidence(self) -> None:
        for phrase in (
            "transition failure or read-back mismatch",
            "preserve the last verified status",
            "last_verified_status",
            "record recovery evidence",
            "append-only transition-attempt and read-back history",
            "stable retry",
            "may not repeat a transition already attempted for the same event",
            "do not record the resolved `ticket-blocked` target from the failed attempt",
        ):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, self.tickets)

    def test_custom_targets_drive_idempotent_retry_and_unblock_cases(self) -> None:
        selected_events = ("ticket-picked-up", "ticket-blocked", "ticket-completed")
        self.assertTrue(set(selected_events).issubset(self.custom_targets))
        resolved_targets = {
            event: configured_targets(CUSTOM_STATUS)[event] for event in selected_events
        }
        self.assertEqual(
            resolved_targets,
            {event: self.custom_targets[event] for event in selected_events},
        )
        blocked_target = self.custom_targets["ticket-blocked"]
        picked_up_target = self.custom_targets["ticket-picked-up"]
        completed_target = self.custom_targets["ticket-completed"]
        self.assertNotEqual(blocked_target, "Blocked")
        self.assertNotEqual(picked_up_target, "In Progress")
        self.assertNotEqual(completed_target, "Done")
        self.assertIn(
            "stable blocked-event key as `{turn-id}:{jira-key}:{blocker-instance}`",
            self.tickets,
        )
        self.assertIn("may not issue a second transition", self.tickets)

        def stable_event_key(
            turn_id: str,
            jira_key: str,
            blocker_kind: str,
            blocker_source: str,
            immutable_resource_id: str,
            reason_code: str,
        ) -> str:
            return (
                f"{turn_id}:{jira_key}:"
                + canonical_blocker_instance(
                    blocker_kind,
                    blocker_source,
                    immutable_resource_id,
                    reason_code,
                )
            )

        event_keys = {
            "external": stable_event_key(
                "turn-1",
                "SAMPLE-0738",
                "external approval",
                "Review Connector",
                "approval-42",
                "awaiting-approval",
            ),
            "already-blocked": stable_event_key(
                "turn-1",
                "SAMPLE-0738",
                "external approval",
                "Review Connector",
                "approval-42",
                "already-blocked",
            ),
            "failure": stable_event_key(
                "turn-1",
                "SAMPLE-0738",
                "failed external dependency",
                "Jira Connector",
                "dependency-17",
                "unavailable",
            ),
            "wrong-destination": stable_event_key(
                "turn-1",
                "SAMPLE-0738",
                "failed external dependency",
                "Jira Connector",
                "dependency-18",
                "read-back-mismatch",
            ),
            "unblock": stable_event_key(
                "turn-1",
                "SAMPLE-0738",
                "external approval",
                "Review Connector",
                "approval-42",
                "cleared",
            ),
            "retry": stable_event_key(
                "turn-1",
                "SAMPLE-0738",
                "missing credential",
                "Secret Provider",
                "credential-17",
                "missing",
            ),
            "unavailable": stable_event_key(
                "turn-1",
                "SAMPLE-0738",
                "failed external dependency",
                "Jira Connector",
                "dependency-19",
                "transition-unavailable",
            ),
        }
        equivalent_event_key = stable_event_key(
            "turn-1",
            "SAMPLE-0738",
            "External\u00a0Approval",
            "review connector",
            "approval-42",
            "AWAITING-APPROVAL",
        )
        changed_event_key = stable_event_key(
            "turn-1",
            "SAMPLE-0738",
            "external approval",
            "Review Connector",
            "approval-43",
            "awaiting-approval",
        )
        self.assertEqual(event_keys["external"], equivalent_event_key)
        self.assertNotEqual(event_keys["external"], changed_event_key)
        self.assertNotEqual(
            event_keys["external"],
            stable_event_key(
                "turn-2",
                "SAMPLE-0738",
                "external approval",
                "Review Connector",
                "approval-42",
                "awaiting-approval",
            ),
        )
        self.assertNotEqual(
            event_keys["external"],
            stable_event_key(
                "turn-1",
                "SAMPLE-0739",
                "external approval",
                "Review Connector",
                "approval-42",
                "awaiting-approval",
            ),
        )
        no_op_readback_key = stable_event_key(
            "turn-1",
            "SAMPLE-0738",
            "external approval",
            "Review Connector",
            "approval-42",
            "no-op-read-back-mismatch",
        )
        no_op_unavailable_key = stable_event_key(
            "turn-1",
            "SAMPLE-0738",
            "external approval",
            "Review Connector",
            "approval-42",
            "already-blocked-transition-unavailable",
        )

        def projection_record(
            event: str,
            current: str,
            read_back: str,
            event_key: str,
            evidence: dict[str, dict[str, object]],
            transition_succeeded: bool = True,
            required_transition_available: bool = True,
        ) -> dict[str, object]:
            target = self.custom_targets[event]
            prior_attempt = evidence.get(event_key)

            def append_attempt_history(
                previous: dict[str, object],
            ) -> list[dict[str, object]]:
                history = list(previous.get("attempt_history", []))
                history.append(
                    {
                        key: value
                        for key, value in previous.items()
                        if key != "attempt_history"
                    }
                )
                return history

            if current == target:
                attempts = 0
                if read_back == target:
                    outcome = "no-op"
                    evidence[event_key] = {
                        "event_key": event_key,
                        "resolved_target": target,
                        "outcome": outcome,
                        "transition_attempts": attempts,
                        "read_back_status": read_back,
                        "transition_succeeded": True,
                        "inventory_update": True,
                    }
                else:
                    outcome = "read-back-mismatch"
                    transition_succeeded = False
                    evidence[event_key] = {
                        "event_key": event_key,
                        "outcome": outcome,
                        "transition_attempts": attempts,
                        "last_verified_status": current,
                        "read_back_status": read_back,
                        "transition_succeeded": False,
                        "inventory_update": False,
                        "recovery_evidence": True,
                    }
                if prior_attempt is not None:
                    evidence[event_key]["attempt_history"] = append_attempt_history(
                        prior_attempt
                    )
            elif not required_transition_available:
                recovery = {
                    "event_key": event_key,
                    "outcome": "unavailable-transition",
                    "transition_attempts": 0,
                    "last_verified_status": current,
                    "read_back_status": None,
                    "transition_succeeded": False,
                    "inventory_update": False,
                    "recovery_evidence": True,
                }
                if prior_attempt is not None:
                    recovery["attempt_history"] = append_attempt_history(prior_attempt)
                evidence[event_key] = recovery
                return recovery
            elif prior_attempt is not None:
                outcome, attempts = "recover", 0
                recovery = {
                    "event_key": event_key,
                    "outcome": outcome,
                    "transition_attempts": attempts,
                    "last_verified_status": current,
                    "read_back_status": read_back,
                    "transition_succeeded": transition_succeeded,
                    "inventory_update": read_back == target,
                    "recovery_evidence": True,
                    "attempt_history": append_attempt_history(prior_attempt),
                }
                if read_back == target:
                    recovery["resolved_target"] = target
                evidence[event_key] = recovery
            else:
                outcome, attempts = "transition", 1
                if not transition_succeeded:
                    outcome = "failure"
                elif read_back != target:
                    outcome = "wrong-destination"
                evidence[event_key] = {
                    "event_key": event_key,
                    "outcome": outcome,
                    "transition_attempts": attempts,
                    "last_verified_status": current,
                    "read_back_status": read_back,
                    "transition_succeeded": transition_succeeded,
                    "inventory_update": outcome == "transition" and read_back == target,
                    "recovery_evidence": outcome != "transition",
                }
                if outcome == "transition":
                    evidence[event_key]["resolved_target"] = target
            record = {
                "event_key": event_key,
                "outcome": outcome,
                "transition_attempts": attempts,
                "read_back_status": read_back,
                "transition_succeeded": transition_succeeded,
                "inventory_update": outcome in {"no-op", "transition", "recover"}
                and read_back == target,
            }
            if prior_attempt is not None and "attempt_history" in evidence[event_key]:
                record["attempt_history"] = evidence[event_key]["attempt_history"]
            if outcome in {
                "failure",
                "wrong-destination",
                "read-back-mismatch",
                "recover",
            }:
                record["last_verified_status"] = current
            if outcome in {"no-op", "transition"}:
                record["resolved_target"] = target
            elif outcome == "recover":
                record["recovery_evidence"] = True
                record["attempt_history"] = evidence[event_key]["attempt_history"]
                if read_back == target:
                    record["resolved_target"] = target
            else:
                record["recovery_evidence"] = True
            return record

        evidence: dict[str, dict[str, object]] = {}
        cases = (
            (
                "external blocker",
                "ticket-blocked",
                "Review",
                blocked_target,
                event_keys["external"],
                evidence,
                True,
                {
                    "event_key": event_keys["external"],
                    "resolved_target": blocked_target,
                    "outcome": "transition",
                    "transition_attempts": 1,
                    "read_back_status": blocked_target,
                    "transition_succeeded": True,
                    "inventory_update": True,
                },
            ),
            (
                "already blocked",
                "ticket-blocked",
                blocked_target,
                blocked_target,
                event_keys["already-blocked"],
                evidence,
                True,
                {
                    "event_key": event_keys["already-blocked"],
                    "resolved_target": blocked_target,
                    "outcome": "no-op",
                    "transition_attempts": 0,
                    "read_back_status": blocked_target,
                    "transition_succeeded": True,
                    "inventory_update": True,
                },
            ),
            (
                "no-op read-back mismatch",
                "ticket-blocked",
                blocked_target,
                "Review",
                no_op_readback_key,
                evidence,
                False,
                {
                    "event_key": no_op_readback_key,
                    "outcome": "read-back-mismatch",
                    "transition_attempts": 0,
                    "last_verified_status": blocked_target,
                    "read_back_status": "Review",
                    "transition_succeeded": False,
                    "inventory_update": False,
                    "recovery_evidence": True,
                },
            ),
            (
                "transition failure",
                "ticket-blocked",
                "Review",
                "Review",
                event_keys["failure"],
                evidence,
                False,
                {
                    "event_key": event_keys["failure"],
                    "outcome": "failure",
                    "transition_attempts": 1,
                    "last_verified_status": "Review",
                    "read_back_status": "Review",
                    "transition_succeeded": False,
                    "inventory_update": False,
                    "recovery_evidence": True,
                },
            ),
            (
                "wrong destination",
                "ticket-blocked",
                "Review",
                completed_target,
                event_keys["wrong-destination"],
                evidence,
                True,
                {
                    "event_key": event_keys["wrong-destination"],
                    "outcome": "wrong-destination",
                    "transition_attempts": 1,
                    "last_verified_status": "Review",
                    "read_back_status": completed_target,
                    "transition_succeeded": True,
                    "inventory_update": False,
                    "recovery_evidence": True,
                },
            ),
            (
                "blocker clears",
                "ticket-picked-up",
                blocked_target,
                picked_up_target,
                event_keys["unblock"],
                evidence,
                True,
                {
                    "event_key": event_keys["unblock"],
                    "resolved_target": picked_up_target,
                    "outcome": "transition",
                    "transition_attempts": 1,
                    "read_back_status": picked_up_target,
                    "transition_succeeded": True,
                    "inventory_update": True,
                },
            ),
        )
        for (
            name,
            event,
            current,
            read_back,
            event_key,
            case_evidence,
            transition_succeeded,
            expected,
        ) in cases:
            with self.subTest(case=name):
                record = projection_record(
                    event,
                    current,
                    read_back,
                    event_key,
                    case_evidence,
                    transition_succeeded,
                )
                self.assertEqual(expected, record)
                if expected["outcome"] in {
                    "failure",
                    "wrong-destination",
                    "read-back-mismatch",
                }:
                    self.assertNotIn("resolved_target", record)
                    self.assertNotIn("resolved_target", case_evidence[event_key])
                    self.assertTrue(case_evidence[event_key]["recovery_evidence"])
                    self.assertEqual(record["last_verified_status"], current)
                    self.assertEqual(
                        case_evidence[event_key]["last_verified_status"], current
                    )
                else:
                    self.assertEqual(record["resolved_target"], self.custom_targets[event])
                self.assertIn("transition_attempts", record)
                self.assertIn("read_back_status", record)
                self.assertEqual(
                    case_evidence[event_key]["inventory_update"],
                    expected["inventory_update"],
                )

        self.assertEqual(
            evidence[event_keys["already-blocked"]],
            {
                "event_key": event_keys["already-blocked"],
                "resolved_target": blocked_target,
                "outcome": "no-op",
                "transition_attempts": 0,
                "read_back_status": blocked_target,
                "transition_succeeded": True,
                "inventory_update": True,
            },
        )

        retry_key = event_keys["retry"]
        first_retry = projection_record(
            "ticket-blocked", "Review", "Review", retry_key, evidence, False
        )
        second_retry = projection_record(
            "ticket-blocked", "Review", blocked_target, retry_key, evidence
        )
        self.assertEqual(first_retry["transition_attempts"], 1)
        self.assertEqual(second_retry["outcome"], "recover")
        self.assertEqual(second_retry["transition_attempts"], 0)
        self.assertTrue(second_retry["inventory_update"])
        self.assertEqual(
            second_retry["attempt_history"][0]["transition_attempts"],
            1,
        )
        self.assertEqual(
            second_retry["attempt_history"][0]["read_back_status"],
            "Review",
        )
        self.assertEqual(
            evidence[retry_key]["attempt_history"][0]["outcome"],
            "failure",
        )
        self.assertEqual(
            evidence[retry_key],
            {
                "event_key": retry_key,
                "outcome": "recover",
                "transition_attempts": 0,
                "last_verified_status": "Review",
                "read_back_status": blocked_target,
                "transition_succeeded": True,
                "inventory_update": True,
                "recovery_evidence": True,
                "attempt_history": [
                    {
                        "event_key": retry_key,
                        "outcome": "failure",
                        "transition_attempts": 1,
                        "last_verified_status": "Review",
                        "read_back_status": "Review",
                        "transition_succeeded": False,
                        "inventory_update": False,
                        "recovery_evidence": True,
                    }
                ],
                "resolved_target": blocked_target,
            },
        )
        retry_mismatch_key = stable_event_key(
            "turn-1",
            "SAMPLE-0738",
            "missing credential",
            "Secret Provider",
            "credential-17",
            "retry-read-back-mismatch",
        )
        projection_record(
            "ticket-blocked", "Review", "Review", retry_mismatch_key, evidence, False
        )
        retry_mismatch = projection_record(
            "ticket-blocked",
            "Review",
            picked_up_target,
            retry_mismatch_key,
            evidence,
        )
        self.assertEqual(retry_mismatch["outcome"], "recover")
        self.assertNotIn("resolved_target", retry_mismatch)
        self.assertNotIn("resolved_target", evidence[retry_mismatch_key])
        self.assertEqual(evidence[retry_mismatch_key]["last_verified_status"], "Review")
        self.assertEqual(evidence[retry_mismatch_key]["read_back_status"], picked_up_target)
        self.assertFalse(evidence[retry_mismatch_key]["inventory_update"])
        self.assertEqual(
            evidence[retry_mismatch_key]["attempt_history"][0]["transition_attempts"],
            1,
        )
        self.assertEqual(
            evidence[retry_mismatch_key]["attempt_history"][0]["read_back_status"],
            "Review",
        )
        evidence_before_unavailable = {
            key: value.copy() for key, value in evidence.items()
        }
        unavailable_key = event_keys["unavailable"]
        unavailable = projection_record(
            "ticket-blocked",
            "Review",
            completed_target,
            unavailable_key,
            evidence,
            required_transition_available=False,
        )
        self.assertEqual(
            unavailable,
            {
                "event_key": unavailable_key,
                "outcome": "unavailable-transition",
                "transition_attempts": 0,
                "last_verified_status": "Review",
                "read_back_status": None,
                "transition_succeeded": False,
                "inventory_update": False,
                "recovery_evidence": True,
            },
        )
        self.assertEqual(
            evidence_before_unavailable,
            {key: evidence[key] for key in evidence_before_unavailable},
        )
        self.assertEqual(evidence[unavailable_key], unavailable)
        no_op_without_transition = projection_record(
            "ticket-blocked",
            blocked_target,
            blocked_target,
            no_op_unavailable_key,
            evidence,
            required_transition_available=False,
        )
        self.assertEqual(
            no_op_without_transition,
            {
                "event_key": no_op_unavailable_key,
                "resolved_target": blocked_target,
                "outcome": "no-op",
                "transition_attempts": 0,
                "read_back_status": blocked_target,
                "transition_succeeded": True,
                "inventory_update": True,
            },
        )
        self.assertEqual(evidence[no_op_unavailable_key], no_op_without_transition)
        self.assertNotEqual(
            completed_target,
            picked_up_target,
        )

    def test_blocker_identity_normalization_reuses_and_changes_event_keys(self) -> None:
        for phrase in (
            "canonical immutable blocker identity",
            "never a timestamp or free-form observation",
            "Unicode NFKC",
            "length-prefixed UTF-8 tuple",
            "sha256:<lowercase-hex>",
            "same normalized tuple reuses the same `blocker-instance`",
            "a changed tuple starts a new key",
            "no canonical blocker identity can be formed",
        ):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, self.tickets)

        first = canonical_blocker_instance(
            "external approval",
            "Review Connector",
            "approval-42",
            "awaiting-approval",
        )
        equivalent = canonical_blocker_instance(
            " External\u00a0Approval ",
            "review connector",
            "approval-42",
            "AWAITING-APPROVAL",
        )
        changed = canonical_blocker_instance(
            "external approval",
            "Review Connector",
            "approval-43",
            "awaiting-approval",
        )
        self.assertEqual(first, equivalent)
        self.assertNotEqual(first, changed)
        self.assertNotEqual(
            canonical_blocker_instance("ab", "c", "resource-1", "reason"),
            canonical_blocker_instance("a", "bc", "resource-1", "reason"),
        )
        with self.assertRaises(ValueError):
            canonical_blocker_instance("a\x1fb", "source", "resource-1", "reason")
        with self.assertRaises(ValueError):
            canonical_blocker_instance("failed dependency", "", "dependency-1", "unavailable")

    def test_comment_status_divergence_is_reconciled_at_both_boundaries(self) -> None:
        for phrase in (
            "`Turn status: Blocked` is an observed outcome, never a Jira workflow state",
            "eligible feedback boundary",
            "turn-finalization boundary",
            "missed or divergent transition",
            "blocks progress or completion reporting",
            "verified Jira status",
        ):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, self.tickets)
        self.assertIn("### Blocked-State Reconciliation", self.shipping)
        for phrase in (
            "Before projecting feedback",
            "before finalization can report progress or completion",
            "reconcile the configured Jira destination",
            "resolved `ticket-blocked` target",
            "resolved `ticket-picked-up` target",
            "resolved `ticket-completed` target",
        ):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, self.shipping)

        def verified_status(
            current_status: str,
            read_back_status: str,
            required_target: str,
        ) -> str:
            return read_back_status if read_back_status == required_target else current_status

        def feedback_boundary(
            current_status: str,
            read_back_status: str,
            required_target: str,
        ) -> dict[str, object]:
            return {
                "feedback_allowed": read_back_status == required_target,
                "verified_jira_status": verified_status(
                    current_status, read_back_status, required_target
                ),
            }

        def finalization_boundary(
            current_status: str,
            read_back_status: str,
            required_target: str,
        ) -> dict[str, object]:
            return {
                "finalization_allowed": read_back_status == required_target,
                "verified_jira_status": verified_status(
                    current_status, read_back_status, required_target
                ),
            }

        blocked_target = self.custom_targets["ticket-blocked"]
        divergent_feedback = feedback_boundary(
            "Review", self.custom_targets["ticket-completed"], blocked_target
        )
        self.assertFalse(divergent_feedback["feedback_allowed"])
        self.assertEqual(divergent_feedback["verified_jira_status"], "Review")
        converged_feedback = feedback_boundary("Review", blocked_target, blocked_target)
        self.assertTrue(converged_feedback["feedback_allowed"])
        self.assertEqual(converged_feedback["verified_jira_status"], blocked_target)
        divergent_finalization = finalization_boundary(
            "Review", self.custom_targets["ticket-completed"], blocked_target
        )
        self.assertFalse(divergent_finalization["finalization_allowed"])
        self.assertEqual(divergent_finalization["verified_jira_status"], "Review")
        converged_finalization = finalization_boundary(
            "Review", blocked_target, blocked_target
        )
        self.assertTrue(converged_finalization["finalization_allowed"])
        self.assertEqual(converged_finalization["verified_jira_status"], blocked_target)

    def test_unblock_requires_verified_in_progress_and_forbids_direct_done(self) -> None:
        for phrase in (
            "When the external blocker clears, read the current Jira workflow status first",
            "configured `ticket-picked-up` destination (stock configuration: `In Progress`)",
            "require the exact resolved `ticket-picked-up` target before resuming",
            "only then resume",
            "Never transition directly from the resolved `ticket-blocked` target to the "
            "resolved `ticket-completed` target",
        ):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, self.tickets)

    def test_projection_matrix_covers_negative_and_recovery_cases(self) -> None:
        self.assertIn("### Projection Matrix", self.tickets)
        for case in (
            "External blocker",
            "Required transition unavailable",
            "Already at configured blocked target",
            "Transition failure",
            "Wrong destination",
            "Read-back mismatch",
            "Ordinary test failure",
            "Open review finding",
            "Blocker clears",
        ):
            with self.subTest(case=case):
                self.assertIn(case, self.tickets)

        def projection_for_condition(condition: str) -> dict[str, object]:
            if condition in {"ordinary test failure", "open review finding"}:
                return {
                    "blocked_transition": False,
                    "transition_attempts": 0,
                    "inventory_update": False,
                    "outcome": "implementation-or-review-work",
                }
            raise AssertionError(f"unexpected negative-condition fixture: {condition}")

        for condition in ("ordinary test failure", "open review finding"):
            with self.subTest(condition=condition):
                projection = projection_for_condition(condition)
                self.assertFalse(projection["blocked_transition"])
                self.assertEqual(projection["transition_attempts"], 0)
                self.assertFalse(projection["inventory_update"])
                self.assertEqual(projection["outcome"], "implementation-or-review-work")

    def test_native_plugin_mirrors_the_canonical_projection_contract(self) -> None:
        ticket_expected = (
            "### Verified External-Blocker Projection",
            "### Projection Matrix",
            "Never transition directly from the resolved `ticket-blocked` target to the "
            "resolved `ticket-completed` target",
        )
        for phrase in ticket_expected:
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, self.tickets)
                self.assertIn(phrase, self.mirror_tickets)
        for phrase in (
            "### Blocked-State Reconciliation",
            "Before projecting feedback",
            "before finalization can report progress or completion",
        ):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, self.shipping)
                self.assertIn(phrase, self.mirror_shipping)


if __name__ == "__main__":
    unittest.main()
