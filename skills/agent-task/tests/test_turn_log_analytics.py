#!/usr/bin/env python3
"""Contracts for evidence-backed analytics at the front of completed turn logs."""

from pathlib import Path
import hashlib
import re
import unittest


ROOT = Path(__file__).resolve().parents[1]
CONTRACT = ROOT / "references" / "turn-logging.md"
EXAMPLE = ROOT.parents[1] / "logs" / "LOG-configurable-ticket-status.md"
TASK_LOG = ROOT.parents[1] / "logs" / "LOG-optimize-timing-analysis.md"
GANTT_REGRESSION_LOG = (
    ROOT.parents[1] / "logs" / "LOG-allow-timing-analysis-to-rewrite-the-log-file.md"
)
ENRICHED_REPORT_LOG = ROOT.parents[1] / "logs" / "LOG-simplify-ticket-headers.md"
ENRICHED_REPORT_RAW_SHA256 = "a2b59d849ef9f1abb2fcbe1b4b37eda40f4965eaf876897c522b72e374070a7e"
RAW_EVENT_SHA256 = "82f443ea4685cce1727f3a4a3cbf8dc7305503d5e0fd3598a05a022014f7735e"

VIEW_HEADINGS = (
    "AgentO11y Telemetry Boundary",
    "Turn-Log and AgentO11y Generation-Span Overlay",
    "Active-Span Versus Unobserved-Gap Decomposition",
    "Token Composition by Generation",
    "Cumulative Context-Growth Curve",
    "Tool-Call Pareto and Per-Generation Mix",
    "Work Concentration by Generation",
    "Branch-Phase Swimlane",
    "Cross-Source Coverage Matrix",
    "Agent-Task Mode Correlation and Model-Usage Profile",
)


def normalized(path: Path) -> str:
    return " ".join(path.read_text(encoding="utf-8").split())


class TurnLogAnalyticsContractTest(unittest.TestCase):
    def test_completed_enabled_logs_prepend_analytics_to_raw_evidence(self) -> None:
        contract = normalized(CONTRACT)

        for phrase in (
            "analytics prelude",
            "before the raw turn record",
            "only when turn logging is enabled",
            "raw event content and relative chronological order",
            "completed turn",
        ):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, contract.lower())

        self.assertLess(
            EXAMPLE.read_text(encoding="utf-8").index("## Timing Analysis"),
            EXAMPLE.read_text(encoding="utf-8").index("## Turn:"),
        )

        raw_record = EXAMPLE.read_text(encoding="utf-8").split("## Turn:", 1)[1]
        raw_digest = hashlib.sha256(f"## Turn:{raw_record}".encode("utf-8")).hexdigest()
        self.assertEqual(RAW_EVENT_SHA256, raw_digest)

    def test_disabled_and_incomplete_conformance_fixtures_have_no_analytics(self) -> None:
        contract = normalized(CONTRACT)
        self.assertIn("initialization never enables turn logging", contract.lower())
        self.assertIn(
            "on an incomplete turn, keep appending raw events and do not synthesize completion analytics",
            contract.lower(),
        )

        fixtures = {
            "disabled": "# Log\n\nSchema: agent-task-turn-log/v1\n\n## Turn: disabled\n- Mode: `init`\n",
            "in-progress": "# Log\n\nSchema: agent-task-turn-log/v1\n\n## Turn: active\n- Turn status: `In Progress`\n",
            "blocked": "# Log\n\nSchema: agent-task-turn-log/v1\n\n## Turn: blocked\n- Turn status: `Blocked`\n",
            "degraded": "# Log\n\nSchema: agent-task-turn-log/v1\n\n## Turn: degraded\n- Turn status: `Degraded`\n",
        }

        for name, fixture in fixtures.items():
            with self.subTest(name=name):
                self.assertNotIn("## Timing Analysis", fixture)

    def test_multi_turn_preludes_stay_beside_their_own_raw_turns(self) -> None:
        contract = normalized(CONTRACT)
        self.assertIn(
            "in a multi-turn log, place each prelude immediately before its own completed `## turn:` "
            "block without moving or rewriting any prior raw turn",
            contract.lower(),
        )

        first_raw = "## Turn: first\n- Turn status: `Completed`\n- Event: first raw event\n\n"
        second_raw = "## Turn: second\n- Turn status: `Completed`\n- Event: second raw event\n"
        completed_fixture = (
            "# Log\n\nSchema: agent-task-turn-log/v1\n\n"
            "## Timing Analysis\n\nFirst analytics.\n\n"
            f"{first_raw}"
            "## Timing Analysis\n\nSecond analytics.\n\n"
            f"{second_raw}"
        )
        analytics_positions = [match.start() for match in re.finditer(r"^## Timing Analysis$", completed_fixture, re.M)]
        turn_positions = [match.start() for match in re.finditer(r"^## Turn:", completed_fixture, re.M)]

        self.assertEqual(2, len(analytics_positions))
        self.assertEqual(2, len(turn_positions))
        self.assertLess(analytics_positions[0], turn_positions[0])
        self.assertLess(turn_positions[0], analytics_positions[1])
        self.assertLess(analytics_positions[1], turn_positions[1])
        self.assertEqual(first_raw, completed_fixture[turn_positions[0] : analytics_positions[1]])
        self.assertEqual(second_raw, completed_fixture[turn_positions[1] :])

        incomplete_raw = "## Turn: second\n- Turn status: `In Progress`\n- Event: second raw event\n"
        incomplete_fixture = (
            "# Log\n\nSchema: agent-task-turn-log/v1\n\n"
            "## Timing Analysis\n\nFirst analytics.\n\n"
            f"{first_raw}{incomplete_raw}"
        )
        self.assertEqual(1, incomplete_fixture.count("## Timing Analysis"))
        self.assertEqual(2, incomplete_fixture.count("## Turn:"))
        self.assertIn(f"{first_raw}{incomplete_raw}", incomplete_fixture)

    def test_all_stable_analytics_ids_are_permanent_and_complete(self) -> None:
        contract = CONTRACT.read_text(encoding="utf-8")

        for requirement_id in (*(f"R{number}" for number in range(1, 11)), "G1"):
            with self.subTest(requirement_id=requirement_id):
                self.assertEqual(1, contract.count(f"`{requirement_id}`:"))
        self.assertIn("never renumber", contract)

    def test_each_view_has_one_takeaway_and_one_suggestion(self) -> None:
        contract = normalized(CONTRACT)

        self.assertIn("exactly one `**Key takeaway:**` paragraph", contract)
        self.assertIn("immediately followed by exactly one `**Key suggestion:**` paragraph", contract)
        self.assertIn("`G1` is cross-cutting", contract)

        example = EXAMPLE.read_text(encoding="utf-8")
        analytics = example[example.index("## Timing Analysis") : example.index("## Turn:")]
        for heading in VIEW_HEADINGS:
            with self.subTest(heading=heading):
                match = re.search(
                    rf"^### {re.escape(heading)}\n(?P<body>.*?)(?=^### |\Z)",
                    analytics,
                    re.M | re.S,
                )
                self.assertIsNotNone(match)
                body = match.group("body")
                self.assertEqual(1, body.count("**Key takeaway:**"))
                self.assertEqual(1, body.count("**Key suggestion:**"))
                self.assertRegex(
                    body,
                    r"(?s)\*\*Key takeaway:\*\*.+?\n\n\*\*Key suggestion:\*\*",
                )
        self.assertNotRegex(analytics, r"(?m)^### G1\b")

    def test_source_boundaries_and_live_retrieval_are_explicit(self) -> None:
        contract = normalized(CONTRACT)

        for phrase in (
            "read-only",
            "`agento11y`",
            "`gcx`",
            "unique",
            "tagged",
            "time-contained",
            "boundary-crossing",
            "outside or ambiguous",
            "end-to-end agent span",
            "unobserved gap",
            "call counts without duration",
            "token usage as usage units, not cost",
            "never prorate",
            "render-test every mermaid diagram",
        ):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, contract.lower())

    def test_timing_analysis_guardrails_preserve_explicit_boundaries(self) -> None:
        contract = normalized(CONTRACT)
        for phrase in (
            "endpoint table",
            "complete generation record",
            "gen a",
            "task elapsed time",
            "person, provider, or tool",
            "exact-turn total",
            "dollar estimate",
            "gen b",
            "completion-aligned",
            "b1 mapping",
            "interpolate usage",
            "sum cumulative metadata again",
            "per-call timestamps and durations may be absent",
            "complete child-agent coverage",
            "each denominator visible",
            "field/value pair",
            "independently timestamped git evidence",
            "missing joins from missing activity",
            "evaluation coverage",
            "tool/test outcomes",
            "deployment validation",
            "direct task/turn/mode tags",
            "exact-turn totals remain unavailable",
        ):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, contract.lower())

    def test_example_contains_each_required_analytics_view(self) -> None:
        example = EXAMPLE.read_text(encoding="utf-8")
        for heading in VIEW_HEADINGS:
            with self.subTest(heading=heading):
                self.assertEqual(1, len(re.findall(rf"^### {re.escape(heading)}$", example, re.M)))

    def test_task_timing_analysis_closure_has_five_required_views(self) -> None:
        log = TASK_LOG.read_text(encoding="utf-8")
        timing = log[log.index("## Timing Analysis") :]
        for marker in (
            "### End-to-End Gantt Timeline",
            "### Five-Entity Sequence",
            "### Copilot Request-to-Review Latency",
            "### Review Feedback Loop",
            "### Timing Totals",
        ):
            with self.subTest(marker=marker):
                self.assertEqual(1, timing.count(marker))

    def test_gantt_view_uses_compact_labels_spacious_layout_and_angled_time_axis(self) -> None:
        contract = normalized(CONTRACT).lower()
        for phrase in (
            "compact gantt labels",
            "gantt init directive",
            "adjacent phase table",
            "wide gantt layout",
            "angled time-axis labels",
            "do not overlap or truncate",
        ):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, contract)

        log = GANTT_REGRESSION_LOG.read_text(encoding="utf-8")
        match = re.search(
            r"^### End-to-End Gantt Timeline\n\n```mermaid\n(?P<diagram>.*?)^```$",
            log,
            re.M | re.S,
        )
        self.assertIsNotNone(match)
        diagram = match.group("diagram")
        self.assertIn(
            '%%{init: {"themeCSS": ".grid .tick text { transform: rotate(-45deg); '
            'transform-origin: 0 0; text-anchor: end !important; }", "gantt": '
            '{"useWidth": 1200, "leftPadding": 240, "rightPadding": 90, '
            '"barHeight": 30, "barGap": 14, "topPadding": 80, "fontSize": 16, '
            '"sectionFontSize": 16, "useMaxWidth": false}}}%%',
            diagram,
        )
        self.assertIn("    section Local workflow", diagram)
        self.assertIn("    Phase 1 :done, phase1,", diagram)
        self.assertIn("    Phase 4 :done, phase4,", diagram)
        self.assertNotIn("Spec, plan, Jira setup, and pickup :", diagram)
        self.assertNotIn("PR review, fix-forward, and exact-head checks :", diagram)

        table_start = log.index("| Phase |")
        table_end = log.index("\n\n", table_start)
        self.assertIn("Spec / plan / Jira / pickup", log[table_start:table_end])

    def test_named_historical_report_uses_recorded_end_to_end_diagrams(self) -> None:
        content = ENRICHED_REPORT_LOG.read_bytes()
        self.assertEqual(1, content.count(b"<!-- agent-task-timing-analysis:start -->"))
        self.assertEqual(1, content.count(b"<!-- agent-task-timing-analysis:end -->"))
        self.assertEqual(1, content.count(b"## Timing Analysis\n"))
        raw = content[content.index(b"## Turn: "):]
        self.assertEqual(ENRICHED_REPORT_RAW_SHA256, hashlib.sha256(raw).hexdigest())

        report = content.split(b"<!-- agent-task-timing-analysis:start -->", 1)[1].split(
            b"<!-- agent-task-timing-analysis:end -->", 1
        )[0].decode("utf-8")
        self.assertEqual(1, report.count("2026-09-25T09:14:21-04:00"))
        gantt = report.split("### End-to-End Gantt Timeline\n\n```mermaid\n", 1)[1].split("\n```", 1)[0]
        for label in (
            "build-all parent", "spec", "plan", "ship to cutoff", "Pickup to PR open",
            "PR 522 open to merge", "Merge to Jira Done", "Frozen report cutoff",
        ):
            with self.subTest(lane=label):
                self.assertTrue(label in gantt, f"missing Gantt lane: {label}")
        for timestamp in ("2026-09-25 12:53:19", "2026-09-25 13:08:33", "2026-09-25 13:12:41"):
            with self.subTest(timestamp=timestamp):
                self.assertTrue(timestamp in gantt, f"missing Gantt endpoint: {timestamp}")
        self.assertNotRegex(gantt, r"Phase [1-9]")
        self.assertTrue("Exact start (UTC)" in report and "Start source" in report)

        sequence = report.split("### End-to-End Sequence\n\n```mermaid\n", 1)[1].split("\n```", 1)[0]
        for participant in (
            "participant User", "participant Codex", "participant Jira", "Local Tests",
            "participant GitHub", "GitHub Actions", "participant Copilot",
        ):
            with self.subTest(participant=participant):
                self.assertTrue(participant in sequence, f"missing sequence participant: {participant}")
        for event in (
            "Focused red", "Focused green", "Context budget", "Local five-axis review",
            "PR 522 created 12:53:19Z", "PR read-back 12:54:23Z", "Tests success",
            "REST 201 observed", "No submitted review", "review optional for PR 522",
            "Final review scan", "Protected merge 13:08:33Z", "Main-push Tests",
            "SAMPLE-0742 Done", "Frozen cutoff 13:14:21Z",
        ):
            with self.subTest(event=event):
                self.assertTrue(event in sequence, f"missing sequence event: {event}")
        self.assertNotIn("SAMPLE-0741 Done", sequence)
        self.assertIn("retired-revision", report)
        self.assertIn("retired-revision", report)


if __name__ == "__main__":
    unittest.main()
