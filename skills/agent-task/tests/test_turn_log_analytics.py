#!/usr/bin/env python3
"""Contracts for evidence-backed analytics at the front of completed turn logs."""

from pathlib import Path
import hashlib
import json
import re
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
FIXTURES = Path(__file__).resolve().parents[3] / "tests/fixtures/synthetic"

CONTRACT = ROOT / "references" / "turn-logging.md"
PROCESSING = ROOT / "references" / "analysis-processing.md"
EXAMPLE = FIXTURES / "views.txt"
TASK_LOG = FIXTURES / "closure.txt"
ENRICHED_REPORT_LOG = FIXTURES / "timing.txt"
ENRICHED_REPORT_RAW_SHA256 = "1e02091e90127cfb3f741aa7489670b606c77a7f1b924a0188d60ee839236b66"
RAW_EVENT_SHA256 = "da782f6106daefbc929ea916aeae933def38063a0cf6bbaebfaea4f053eb0f52"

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

        log = TASK_LOG.read_text(encoding="utf-8")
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

    def test_synthetic_report_uses_recorded_end_to_end_diagrams(self) -> None:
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
        self.assertIn(b"## Turn: sample-next", content)
        self.assertIn(
            b"## Analytics Prelude\n\nTurn: `sample-next`",
            content,
        )

        report = content.split(b"<!-- agent-task-timing-analysis:start -->", 1)[1].split(
            b"<!-- agent-task-timing-analysis:end -->", 1
        )[0].decode("utf-8")
        self.assertEqual(1, report.count("2026-10-02T09:05:00-04:00"))
        gantt, sequence = report.split("### Evidence-driven sequence")
        for label in ("build-all parent", "spec", "plan", "ship to cutoff", "Frozen report cutoff"):
            self.assertIn(label, gantt)
        self.assertIn("2026-10-02 09:05:00", gantt)
        for actor in ("User", "Codex", "AgentSkills", "LocalChecks", "Actions"):
            self.assertIn(f"participant {actor}", sequence)
        self.assertEqual(2, sequence.count("invoke $agent-skills:using-agent-skills"))
        self.assertIn("Same recorded time", sequence)
        self.assertIn("Actions->>Codex", sequence)
        self.assertNotIn("T+", sequence)

    def test_standalone_refresh_keeps_raw_bytes_and_rejects_missing_invocations(self) -> None:
        validator = ROOT / "scripts" / "validate_timing_analysis.py"
        source = ENRICHED_REPORT_LOG.read_text()
        raw = source[source.index("## Turn: "):]
        for valid in (True, False):
            with self.subTest(valid=valid), tempfile.TemporaryDirectory() as directory:
                target = Path(directory) / "sample.md"
                candidate = source if valid else source.replace("invoke $agent-skills:using-agent-skills", "missing", 1)
                target.write_text(candidate)
                result = subprocess.run([sys.executable, str(validator), "--log", str(target), "--sequence-coverage"],
                                        capture_output=True, text=True)
                self.assertEqual(valid, result.returncode == 0, result.stderr)
                self.assertTrue(target.read_text().endswith(raw))


if __name__ == "__main__":
    unittest.main()
