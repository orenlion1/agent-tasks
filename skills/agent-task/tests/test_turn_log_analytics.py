#!/usr/bin/env python3
"""Contracts for evidence-backed analytics at the front of completed turn logs."""

from pathlib import Path
import hashlib
import json
import re
import subprocess
import sys
import unittest


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT.parents[1] / "tests"))
from historical_logs import historical_file
sys.path.pop(0)

CONTRACT = ROOT / "references" / "turn-logging.md"
PROCESSING = ROOT / "references" / "analysis-processing.md"
EXAMPLE = historical_file("logs/LOG-configurable-ticket-status.md")
TASK_LOG = historical_file("logs/LOG-optimize-timing-analysis.md")
GANTT_REGRESSION_LOG = (
    historical_file("logs/LOG-allow-timing-analysis-to-rewrite-the-log-file.md")
)
ENRICHED_REPORT_LOG = historical_file("logs/LOG-simplify-ticket-headers.md")
ENRICHED_REPORT_RAW_SHA256 = "a2b59d849ef9f1abb2fcbe1b4b37eda40f4965eaf876897c522b72e374070a7e"
STANDALONE_REFRESH_LOG = historical_file("logs/LOG-save-timing-analysis-above-raw-turn-log.md")
STANDALONE_REFRESH_RAW_SHA256 = "31a6208b3232e55b90516014ec5a80f12c5d7cd56df8b4d96a23f4283adee441"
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
    def test_shared_processor_uses_local_entry_and_explicit_selected_views(self) -> None:
        processing = PROCESSING.read_text(encoding="utf-8")
        for helper in ("prepare_local_timing_analysis.py", "resolve_timing_analysis_config.py"):
            self.assertTrue(helper in processing, f"shared processor must use {helper}")
        for flag in ("--repository-root", "--slug", "--log", "--manifest", "--config", "--materialize",
                     "--codex-root", "--claude-root", "--raw-log"):
            with self.subTest(flag=flag):
                self.assertTrue(flag in processing, f"shared processor must document {flag}")
        for view in ("End-to-end Gantt timeline", "Evidence-driven sequence"):
            with self.subTest(view=view):
                self.assertRegex(processing, rf"--view\s+['\"]{re.escape(view)}['\"]")

    def test_selected_view_validation_keeps_historical_default_distinct(self) -> None:
        processing = normalized(PROCESSING)
        for term in ("effective_views", "--sequence-coverage", "--raw-log", "--view"):
            with self.subTest(term=term):
                self.assertTrue(term in processing, f"selected-view validation must document {term}")
        paragraphs = [" ".join(part.split()).lower()
                      for part in PROCESSING.read_text(encoding="utf-8").split("\n\n")]
        for terms in (("--view", "six", "legacy"),
                      ("--sequence-coverage", "selected"),
                      ("disabled", "view", "generate")):
            with self.subTest(terms=terms):
                self.assertTrue(any(all(term in paragraph for term in terms)
                                    for paragraph in paragraphs), terms)
        self.assertFalse("five local timing views" in processing.lower(),
                         "new report processing must follow the effective selected views")

    def test_shared_presentation_guidance_uses_executable_evidence_formatting(self):
        processing = PROCESSING.read_text(encoding="utf-8")
        self.assertTrue('python3 "$AGENT_TASK_SKILL_ROOT/scripts/timing_presentation.py"' in processing,
                        "shared guidance must invoke the presentation helper")
        self.assertIn('"$PRESENTATION_EVIDENCE"', processing)
        example = re.search(r"```json\n(.*?)\n```", processing, re.S)
        self.assertIsNotNone(example, "shared guidance needs a copyable JSON evidence example")
        request = json.loads(example[1])
        result = subprocess.run([sys.executable, str(ROOT / "scripts/timing_presentation.py")],
                                input=json.dumps(request), text=True, capture_output=True)
        self.assertEqual(0, result.returncode, result.stderr)
        output = json.loads(result.stdout)
        self.assertEqual(set(request), set(output))
        for section in ("intervals", "usage", "issue", "diagram"):
            self.assertIn(section, output)
        for phrase in ("preceding timed checkpoint", "Untimed arrows and notes do not reset",
                       "Same recorded time", "fractional exact endpoints", "Epic / <recorded title> (<key>)",
                       "Task / <recorded title> (<key>)", "cached input is a subset of input",
                       "duration-definition and no-review-summary bars", "effective exported styles",
                       "single- and double-digit", "unboxed labels, arrows, and axes"):
            self.assertIn(phrase, normalized(PROCESSING))
        self.assertNotIn("label each timestamped arrow `T+", processing)
        self.assertIn("analysis-processing.md#shared-presentation", CONTRACT.read_text(encoding="utf-8"))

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

    def test_source_boundaries_use_local_observations_and_retained_views(self) -> None:
        contract = normalized(CONTRACT)

        for phrase in (
            "read-only",
            "collect_local_usage.py",
            "effective_views",
            "unobserved gap",
            "token usage as usage units, not cost",
            "never prorate",
            "render-test every mermaid diagram",
        ):
            with self.subTest(phrase=phrase):
                self.assertTrue(phrase in contract.lower(), f"missing local source boundary: {phrase}")

    def test_local_guardrails_keep_usage_and_execution_evidence_separate(self) -> None:
        paragraphs = [" ".join(part.split()).lower()
                      for part in CONTRACT.read_text(encoding="utf-8").split("\n\n")]
        for terms in (("usage", "cutoff", "response start"),
                      ("context", "observation", "separate"),
                      ("child", "ancestry", "inherited"),
                      ("execution", "unavailable"),
                      ("tool/test outcomes", "deployment validation")):
            with self.subTest(terms=terms):
                self.assertTrue(any(all(term in paragraph for term in terms)
                                    for paragraph in paragraphs), terms)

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

    def test_gantt_view_uses_compact_layout_and_preserves_historical_axis_evidence(self) -> None:
        contract = normalized(CONTRACT).lower()
        for phrase in (
            "compact gantt labels",
            "gantt init directive",
            "adjacent phase table",
            "compact responsive layout",
            "measured label gutters and bottom padding",
            "without overlap or truncation",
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
        raw_start = content.index(b"## Turn: ")
        next_prelude = content.find(b"\n## Analytics Prelude\n", raw_start)
        next_turn = content.find(b"\n## Turn: ", raw_start + len(b"## Turn: "))
        raw_end = min(
            position for position in (next_prelude, next_turn, len(content)) if position >= 0
        )
        raw = content[raw_start:raw_end]
        self.assertEqual(ENRICHED_REPORT_RAW_SHA256, hashlib.sha256(raw).hexdigest())
        self.assertEqual(2, content.count(b"## Turn: "))
        self.assertIn(b"## Turn: f31145ff-475b-4ff6-b702-170e8f522f3b", content)
        self.assertIn(
            b"## Analytics Prelude\n\nTurn: `f31145ff-475b-4ff6-b702-170e8f522f3b`",
            content,
        )

        report = content.split(b"<!-- agent-task-timing-analysis:start -->", 1)[1].split(
            b"<!-- agent-task-timing-analysis:end -->", 1
        )[0].decode("utf-8")
        self.assertEqual(1, report.count("2026-09-25T09:14:21-04:00"))
        gantt = report.split("### End-to-end Gantt timeline\n\n", 1)[1].split(
            "```mermaid\n", 1
        )[1].split("\n```", 1)[0]
        for label in (
            "build-all parent", "spec", "plan", "ship to cutoff",
            "section Epic / Simplify Ticket headers (SAMPLE-0741)",
            "To Do read-back", "In Progress at cutoff",
            "section Task / Move ticket metadata<br/>header to descriptions<br/>"
            "and simplify comment headers (SAMPLE-0742)",
            "Pickup to PR open", "PR 522 open to protected merge", "Jira Done",
            "Frozen report cutoff",
        ):
            with self.subTest(lane=label):
                self.assertTrue(label in gantt, f"missing Gantt lane: {label}")
        for timestamp in ("2026-09-25 12:53:19", "2026-09-25 13:08:33", "2026-09-25 13:12:41"):
            with self.subTest(timestamp=timestamp):
                self.assertTrue(timestamp in gantt, f"missing Gantt endpoint: {timestamp}")
        self.assertNotRegex(gantt, r"Phase [1-9]")
        self.assertNotRegex(gantt, r"section [ET]1 / DEMO-")
        self.assertTrue("Exact start (UTC)" in report and "Start source" in report)
        self.assertIn("2026-09-25T13:12:41.205Z", report)

        sequence = report.split("### Evidence-driven sequence", 1)[1].split(
            "```mermaid\n", 1
        )[1].split("\n```", 1)[0]
        for participant in (
            "participant U as User", "participant A as Codex", "participant S as Agent Skills",
            "participant R as Repository<br/>and tests", "participant J as Jira",
            "participant G as GitHub", "participant W as Actions", "participant C as Copilot",
        ):
            with self.subTest(participant=participant):
                self.assertTrue(participant in sequence, f"missing sequence participant: {participant}")
        for event in (
            "Start - build-all request", "2m 05s - spec skill invoked",
            "Same recorded time - planning skill invoked",
            "focused RED then GREEN checks", "stacked-header issue",
            "1m 35s - PR created", "6s - required Tests started", "REST 201",
            "1m 55s - poll found no submitted review", "review optional for PR 522",
            "1m 05s - empty review scan",
            "Protected merge of exact head", "Main-push Tests", "SAMPLE-0742 to Done",
            "frozen analysis cutoff recorded", "Later events excluded",
        ):
            with self.subTest(event=event):
                self.assertTrue(event in sequence, f"missing sequence event: {event}")
        self.assertNotIn("T+", sequence)
        self.assertNotIn("No review submitted by final scan", sequence)
        self.assertIn("Untimed arrows and notes do not reset that reference", report)
        self.assertIn("No Copilot submission or delivery timestamp was observed", report)
        self.assertIn("P1 to ship start, 49 responses", sequence)
        self.assertIn("P4 to cutoff, 33 responses", sequence)
        self.assertIn("192 | 21,623,403", report)
        self.assertIn("retired-revision", content.decode("utf-8"))
        self.assertIn("retired-revision", content.decode("utf-8"))

    def test_standalone_refresh_keeps_raw_bytes_and_reports_bounded_usage(self) -> None:
        content = STANDALONE_REFRESH_LOG.read_bytes()
        raw = content[content.index(b"## Turn: "):]
        self.assertEqual(STANDALONE_REFRESH_RAW_SHA256, hashlib.sha256(raw).hexdigest())
        self.assertEqual(1, content.count(b"<!-- agent-task-timing-analysis:start -->"))
        self.assertEqual(1, content.count(b"<!-- agent-task-timing-analysis:end -->"))
        report = content.split(b"<!-- agent-task-timing-analysis:start -->", 1)[1].split(
            b"<!-- agent-task-timing-analysis:end -->", 1
        )[0].decode("utf-8")
        self.assertIn("Frozen cutoff: `2026-09-18T19:35:10.066095Z`", report)
        gantt = report.split("### End-to-end Gantt timeline", 1)[1].split("### Evidence-driven sequence", 1)[0]
        for lane in ("build-all observed window (start backfilled)",
                     "PR391 open to close without merge", "PR392 open to close without merge",
                     "PR394 open to protected merge", "Merge to Jira Done", "Frozen report cutoff"):
            self.assertIn(lane, gantt)
        sequence = report.split("### Evidence-driven sequence", 1)[1].split(
            "### Copilot request-to-review latency", 1
        )[0]
        for evidence in ("participant U as User", "participant S as Agent Skills",
                         "participant C as Copilot", "T+35m32s frozen analysis cutoff",
                         "Observed pre-cutoff subtotal | 94 | 14,803,218 | 14,674,176 | 33,636 | 5,943"):
            self.assertIn(evidence, sequence)
        self.assertIn("219 response records reconcile **exactly**", report)
        self.assertIn("canonical leaf start/end IDs were not recorded", report)
        for chart in ("volume", "composition"):
            for theme in ("dark", "light"):
                for suffix in ("png", "svg"):
                    name = f"LOG-save-timing-analysis-above-raw-turn-log-model-usage-{chart}-{theme}.{suffix}"
                    self.assertTrue(historical_file(f"logs/assets/{name}").is_file(), name)


if __name__ == "__main__":
    unittest.main()
