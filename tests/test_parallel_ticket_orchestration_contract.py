#!/usr/bin/env python3
"""Structural checks for the parallel child safety and reconciliation contract."""

from datetime import datetime
from pathlib import Path
import re
import unittest

from historical_logs import historical_file


ROOT = Path(__file__).resolve().parents[1]
# Byte-identical copies of the original workflow documents, so docs/ can stay local.
FIXTURES = ROOT / "tests" / "fixtures" / "historical-docs"
PLAN = FIXTURES / "PLAN-parallel-ticket-orchestration-for-agent-tasks.md.txt"
TASK = FIXTURES / "TASK-parallel-ticket-orchestration-for-agent-tasks.md.txt"
SPEC = FIXTURES / "SPEC-parallel-ticket-orchestration-for-agent-tasks.md.txt"
REFERENCE = ROOT / "skills" / "agent-task" / "references" / "parallel-ticket-orchestration.md"
TURN_LOGGING = ROOT / "skills" / "agent-task" / "references" / "turn-logging.md"
PARENT_LOG = historical_file("logs/LOG-parallel-ticket-orchestration-for-agent-tasks.md")
CHILD_LOG = historical_file("logs/LOG-parallel-ticket-orchestration-for-agent-tasks-PTO-001.md")
CURRENT_TURN_ID = "7c7d3f9a-3d8a-4e69-bc7e-0a4b4f2e8c11"
TIMESTAMP_SOURCE = r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:Z|[+-]\d{2}:\d{2})"
TIMESTAMP_RE = re.compile(rf"{TIMESTAMP_SOURCE}\Z")
RECORD_TIMESTAMP_RE = re.compile(
    rf"(?m)^(?:#{{2,6}} .*?(?:: | — )|Timestamp: )(?P<timestamp>{TIMESTAMP_SOURCE})$"
)


def normalized(path: Path) -> str:
    return " ".join(path.read_text(encoding="utf-8").split())


def record_timestamps(text: str) -> list[str]:
    return [match.group("timestamp") for match in RECORD_TIMESTAMP_RE.finditer(text)]


def newest_timestamp(timestamps: list[str]) -> str:
    return max(
        timestamps,
        key=lambda timestamp: datetime.fromisoformat(timestamp.replace("Z", "+00:00")),
    )


def turn_records(text: str, turn_id: str) -> str:
    headings = list(re.finditer(r"(?m)^## Turn: (?P<turn_id>\S+)$", text))
    records = []
    for index, heading in enumerate(headings):
        if heading.group("turn_id") != turn_id:
            continue
        end = headings[index + 1].start() if index + 1 < len(headings) else len(text)
        records.append(text[heading.start():end])
    return "".join(records)


class ParallelTicketOrchestrationContractTest(unittest.TestCase):
    def test_admission_and_captured_base_rules_are_explicit(self) -> None:
        contract = normalized(REFERENCE)
        for phrase in (
            "^[A-Z0-9]+(?:-[A-Z0-9]+)*$",
            "Independently mergeable",
            "dependency graph is acyclic",
            "captured base revision",
            "origin/main",
            "Mutable paths",
        ):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, contract)

    def test_plan_declares_nonempty_mutable_path_allowlists_and_disjoint_independent_rows(self) -> None:
        inventory = PLAN.read_text(encoding="utf-8").split("## Ticket Inventory", 1)[1]
        inventory = inventory.split("### Ownership boundary", 1)[0]
        table = [line.strip() for line in inventory.splitlines() if line.strip().startswith("|")]
        header = [cell.strip() for cell in table[0].strip("|").split("|")]
        indexes = {name: header.index(name) for name in ("Local Ticket ID", "Independently mergeable", "Mutable paths")}

        rows = {}
        ticket_ids = []
        for line in table[2:]:
            cells = [cell.strip() for cell in line.strip("|").split("|")]
            if not cells or not cells[0].isdigit():
                continue
            ticket_id = cells[indexes["Local Ticket ID"]]
            ticket_ids.append(ticket_id)
            rows[ticket_id] = {
                name: cells[index]
                for name, index in indexes.items()
            }

        self.assertEqual(
            {"PTO-001", "PTO-002", "PTO-003", "PTO-004"},
            set(ticket_ids),
        )
        self.assertEqual(len(ticket_ids), len(set(ticket_ids)))
        self.assertEqual(len(ticket_ids), 4)
        path_sets = {}
        for ticket, row in rows.items():
            paths = {path.strip() for path in row["Mutable paths"].split(";") if path.strip()}
            self.assertTrue(paths, ticket)
            path_sets[ticket] = paths

        independent_ids = [
            ticket for ticket, row in rows.items() if row["Independently mergeable"] == "Yes"
        ]
        self.assertEqual(["PTO-003", "PTO-004"], independent_ids)
        self.assertEqual(len(independent_ids), len(set(independent_ids)))
        independent = [path_sets[ticket] for ticket in independent_ids]
        self.assertEqual(2, len(independent))
        self.assertTrue(independent[0].isdisjoint(independent[1]))
        self.assertIn("tests/test_parallel_ticket_orchestration_contract.py", path_sets["PTO-001"])
        self.assertNotIn("tests/test_parallel_ticket_orchestration_contract.py", path_sets["PTO-003"])
        self.assertEqual(
            {
                "scripts/sync-plugin-dist.js",
                "tests/test_plugin_distribution.py",
                "tests/test_skill_installers.py",
                "README.md",
                "VERSIONING.md",
                "plugin/skills/agent-task/references/parallel-ticket-orchestration.md",
                "plugin/skills/agent-task/references/shipping.md",
                "plugin/skills/agent-task/references/tickets.md",
                "plugin/skills/agent-task/references/turn-logging.md",
            },
            path_sets["PTO-004"],
        )

    def test_worktree_safety_requires_atomic_handoff_and_fail_closed_behavior(self) -> None:
        contract = normalized(REFERENCE)
        for phrase in (
            "atomic no-follow handoff",
            "prevents rename, replacement, and symlink substitution",
            "An open descriptor without a creation handoff is insufficient",
            "must not invoke Git and must return a blocker",
            "those checks detect unexpected state but do not replace the atomic handoff",
        ):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, contract)
        for document in (TASK, SPEC):
            self.assertIn("atomic no-follow handoff", normalized(document))

    def test_child_logging_isolated_path_and_schema_are_wired(self) -> None:
        logging = normalized(TURN_LOGGING)
        for phrase in (
            "Child logging: per-ticket",
            "logs/LOG-{slug}-{ticket}.md",
            "agent-task-child-turn-log/v1",
            "never initializes, reads for mutation, or appends the parent",
            "A missing, conflicting, or schema-mismatched child log is a blocker",
        ):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, logging)
        for document in (TASK, SPEC):
            text = normalized(document)
            self.assertIn("Child logging: per-ticket", text)
            self.assertIn("LOG-parallel-ticket-orchestration-for-agent-tasks-TICKET-001.md", text)

        child_log = CHILD_LOG.read_text(encoding="utf-8")
        self.assertIn(
            "# Agent Task Child Turn Log: parallel-ticket-orchestration-for-agent-tasks: PTO-001",
            child_log,
        )
        self.assertIn("Schema: agent-task-child-turn-log/v1", child_log)
        self.assertRegex(child_log, r"(?m)^Child Invocation ID: unavailable$")
        self.assertRegex(child_log, rf"(?m)^Last activity: {TIMESTAMP_SOURCE}$")
        self.assertRegex(child_log, r"(?m)^Turn status: (In Progress|Completed|Blocked|Degraded)$")
        self.assertRegex(child_log, r"(?m)^Outcome: .+$")
        self.assertRegex(
            child_log,
            r"(?m)^Evidence provenance: parent-authored unavailable placeholder$",
        )
        self.assertIn("Parent-owned no-start placeholder (not child evidence)", child_log)
        self.assertNotIn("## Event ", child_log)
        last_activity = re.search(r"(?m)^Last activity: (?P<timestamp>\S+)$", child_log)
        child_record_timestamps = record_timestamps(child_log)
        self.assertIsNotNone(last_activity)
        self.assertTrue(child_record_timestamps)
        for timestamp in child_record_timestamps:
            self.assertIsNotNone(TIMESTAMP_RE.fullmatch(timestamp))
            self.assertEqual(0, datetime.fromisoformat(timestamp.replace("Z", "+00:00")).microsecond)
        self.assertEqual(last_activity.group("timestamp"), newest_timestamp(child_record_timestamps))

        parent_log = PARENT_LOG.read_text(encoding="utf-8")
        parent_last_activity = re.search(rf"(?m)^Last activity: (?P<timestamp>{TIMESTAMP_SOURCE})$", parent_log)
        parent_record_timestamps = record_timestamps(parent_log)
        self.assertIsNotNone(parent_last_activity)
        self.assertTrue(parent_record_timestamps)
        for timestamp in parent_record_timestamps:
            self.assertIsNotNone(TIMESTAMP_RE.fullmatch(timestamp))
            self.assertEqual(0, datetime.fromisoformat(timestamp.replace("Z", "+00:00")).microsecond)

        self.assertIn(f"## Turn: {CURRENT_TURN_ID}", parent_log)
        root_heading = re.search(r"(?m)^## Turn: (?P<turn_id>\S+)$", parent_log)
        self.assertIsNotNone(root_heading)
        root_turn = turn_records(parent_log, root_heading.group("turn_id"))
        root_last_activity = re.search(
            rf"(?m)^Last activity: (?P<timestamp>{TIMESTAMP_SOURCE})$",
            root_turn,
        )
        root_record_timestamps = record_timestamps(root_turn)
        self.assertIsNotNone(root_last_activity)
        self.assertTrue(root_record_timestamps)
        self.assertEqual(
            root_last_activity.group("timestamp"),
            newest_timestamp(root_record_timestamps),
        )
        current_turn = turn_records(parent_log, CURRENT_TURN_ID)
        current_turn_last_activity = re.search(
            rf"(?m)^Last activity: (?P<timestamp>{TIMESTAMP_SOURCE})$",
            current_turn,
        )
        current_turn_record_timestamps = record_timestamps(current_turn)
        self.assertIsNotNone(current_turn_last_activity)
        self.assertTrue(current_turn_record_timestamps)
        self.assertEqual(
            current_turn_last_activity.group("timestamp"),
            newest_timestamp(current_turn_record_timestamps),
        )

    def test_timestamp_parser_covers_heading_and_legacy_records_chronologically(self) -> None:
        fixture = "\n".join(
            (
                "### Event",
                "Timestamp: 2026-09-21T09:00:00-04:00",
                "## Metadata Correction — 2026-09-21T09:05:00-04:00",
                "## Event 1 — later event: 2026-09-21T09:10:00-04:00",
            )
        )
        timestamps = record_timestamps(fixture)
        self.assertEqual(
            [
                "2026-09-21T09:00:00-04:00",
                "2026-09-21T09:05:00-04:00",
                "2026-09-21T09:10:00-04:00",
            ],
            timestamps,
        )
        self.assertEqual("2026-09-21T09:10:00-04:00", newest_timestamp(timestamps))

    def test_turn_timestamp_scope_combines_continuations_without_other_turns(self) -> None:
        first = (
            "## Turn: root\n"
            "Last activity: 2026-09-21T09:10:00-04:00\n"
            "Timestamp: 2026-09-21T09:00:00-04:00\n"
        )
        continuation = (
            "## Turn: root\n"
            "Timestamp: 2026-09-21T09:10:00-04:00\n"
        )
        historical = (
            "## Turn: historical\n"
            "Timestamp: 2026-09-22T09:32:46-04:00\n"
        )
        current = (
            f"## Turn: {CURRENT_TURN_ID}\n"
            "Timestamp: 2026-09-22T16:43:12-04:00\n"
        )
        text = first + historical + continuation + current

        root_records = turn_records(text, "root")
        self.assertEqual(first + continuation, root_records)
        self.assertEqual("2026-09-21T09:10:00-04:00", newest_timestamp(record_timestamps(root_records)))
        self.assertEqual(historical, turn_records(text, "historical"))
        self.assertEqual(current, turn_records(text, CURRENT_TURN_ID))
        self.assertEqual("", turn_records(text, "missing"))

    def test_parent_log_has_one_current_turn_heading(self) -> None:
        parent_log = PARENT_LOG.read_text(encoding="utf-8")
        self.assertGreaterEqual(
            len(re.findall(rf"(?m)^## Turn: {re.escape(CURRENT_TURN_ID)}$", parent_log)),
            1,
        )

    def test_parent_enforces_declared_mutable_paths_before_handoff(self) -> None:
        for document in (TASK, SPEC, REFERENCE):
            text = normalized(document)
            with self.subTest(document=document.name):
                for phrase in (
                    "parent-side diff validation",
                    "git -C <worktree> diff --name-status --no-renames",
                    "--diff-filter=ACDMRTUXB <captured-base>...<child-head>",
                    "git -C <worktree> diff --cached --name-status --no-renames",
                    "git -C <worktree> ls-files --others --exclude-standard",
                    "git -C <worktree> ls-files --others --ignored --exclude-standard",
                    "git -C <worktree> status --porcelain=v1 --untracked-files=all --ignored",
                    "both endpoints exposed by `--no-renames`",
                    "exact declared `Mutable paths`",
                    "must not hand off, cherry-pick, push, or open",
                    "parent-enforced boundary",
                ):
                    self.assertIn(phrase, text)
        self.assertGreaterEqual(normalized(SPEC).count("parent-side diff validation"), 2)

    def test_parent_authored_no_start_placeholder_is_distinguished_from_child_evidence(self) -> None:
        for document in (TASK, SPEC, REFERENCE, TURN_LOGGING):
            text = normalized(document)
            with self.subTest(document=document.name):
                self.assertIn("parent-authored unavailable placeholder", text)
        for phrase in (
            "never treat it as child evidence",
            "not child evidence",
            "Child Invocation ID: unavailable",
            "Evidence provenance: parent-authored unavailable placeholder",
        ):
            with self.subTest(phrase=phrase):
                self.assertIn(
                    phrase,
                    normalized(TASK)
                    + normalized(SPEC)
                    + normalized(REFERENCE)
                    + CHILD_LOG.read_text(encoding="utf-8"),
                )

    def test_headless_examples_use_bounded_claude_permissions(self) -> None:
        for document in (TASK, SPEC, REFERENCE):
            text = normalized(document)
            with self.subTest(document=document.name):
                self.assertIn("--allowedTools", text)
                self.assertIn("Bash(codegraph *)", text)
                self.assertIn("Bash(git status)", text)
                self.assertIn("--permission-mode acceptEdits", text)
                self.assertIn("--permission-prompts none", text)
                if document is not REFERENCE:
                    self.assertIn("--model <pinned-model>", text)
                self.assertNotIn("wt-TICKET-001", text)
                self.assertNotIn("wt-PTO-001", text)
                self.assertNotIn("--dangerously-skip-permissions", text)
                expected_worktree = "../wt-pto-001" if document is REFERENCE else "../wt-ticket-001"
                self.assertIn(f"cd {expected_worktree} && claude -p --add-dir .", text)
                self.assertNotRegex(text, re.compile(r"Bash\(node\s+\*\)"))
                self.assertNotRegex(text, re.compile(r"Bash\(npm\s+\*\)"))
                self.assertIn("Bash(npm pack --dry-run)", text)
                self.assertIn("Child logging: per-ticket", text)
                expected_log = (
                    "LOG-{slug}-PTO-001.md"
                    if document is REFERENCE
                    else "LOG-parallel-ticket-orchestration-for-agent-tasks-TICKET-001.md"
                )
                self.assertIn(expected_log, text)
        self.assertNotIn("parallel-ticket-orchestration-for-agent-tasks", REFERENCE.read_text(encoding="utf-8"))

    def test_reconciliation_barrier_precedes_protected_delivery(self) -> None:
        contract = normalized(REFERENCE)
        self.assertIn('"status": "ready-for-reconciliation"', contract)
        self.assertIn("returns `ready-for-reconciliation`", contract)
        self.assertIn("records a parent-owned `ready-for-pr` result", contract)
        self.assertIn("parent owns the final revalidation stage", contract)
        self.assertIn("parent-owned `ready-for-pr` result", contract)
        for document in (TASK, SPEC):
            text = normalized(document)
            self.assertIn("parent-owned final revalidation", text)
            self.assertIn("parent to deliver every sub-agent result through a protected PR merge", text)
        self.assertLess(
            contract.index("returns `ready-for-reconciliation`"),
            contract.index("Only then does the parent open the protected pull request"),
        )
        self.assertNotIn("W1 -->|PR + merge rev|", normalized(SPEC))
        self.assertIn("ready result", normalized(TASK))

    def test_structural_test_and_parent_only_state_rules_are_named(self) -> None:
        contract = normalized(REFERENCE)
        for phrase in (
            "The parent is the only writer of shared inventory and shared log state",
            "The parent waits for every member of a concurrent batch",
            "Per-ticket logs are read after the child exits",
            "A child never appends to the shared turn log",
        ):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, contract)


if __name__ == "__main__":
    unittest.main()
