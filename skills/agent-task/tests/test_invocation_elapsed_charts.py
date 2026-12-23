#!/usr/bin/env python3
"""Behavioral checks for per-turn invocation timing and chart artifacts."""

import importlib.util
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
from datetime import datetime
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tests"))
from historical_logs import historical_file
sys.path.pop(0)

SCRIPT = ROOT / "skills/agent-task/scripts/render_invocation_elapsed.py"
SPEC = importlib.util.spec_from_file_location("render_invocation_elapsed", SCRIPT)
assert SPEC and SPEC.loader
module = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(module)


class InvocationElapsedChartsTest(unittest.TestCase):
    def explicit_plan_identity_log(self):
        return """## Turn: explicit-plan
Last activity: 2026-10-12T12:00:00-04:00
### Mode started: 2026-10-12T11:52:13-04:00
Invocation ID: workflow-naming-plan-1
Parent invocation ID: workflow-naming-build-all-1
Mode: plan
### Skill invocation 1: 2026-10-12T11:52:13-04:00
$agent-skills:planning-and-task-breakdown
### Mode ended: 2026-10-12T11:54:09-04:00
Invocation ID: workflow-naming-plan-1
Parent invocation ID: workflow-naming-build-all-1
Mode: plan
Outcome: plan and complete Jira inventory read back; parent SAMPLE-0807, children SAMPLE-0808/SAMPLE-0809/SAMPLE-0810
"""

    def test_explicit_boundary_identity_fields_ignore_descriptive_parent_prose(self):
        turn, = module.analyze_log(self.explicit_plan_identity_log())
        self.assertIn("Plan", turn.spans)
        self.assertEqual(116, turn.spans["Plan"].seconds)
        self.assertFalse(any("identity" in issue for issue in turn.issues))

    def test_duplicate_explicit_boundary_identity_fields_remain_ambiguous(self):
        text = self.explicit_plan_identity_log().split("Outcome:", 1)[0]
        for field in ("Invocation ID: workflow-naming-plan-1", "Invocation ID: another-plan",
                      "Parent invocation ID: workflow-naming-build-all-1", "Parent invocation ID: another-parent"):
            with self.subTest(field=field):
                turn, = module.analyze_log(text + field + "\n")
                self.assertNotIn("Plan", turn.spans)
                self.assertTrue(any("identity" in issue for issue in turn.issues))

    def test_malformed_explicit_boundary_values_cannot_create_identity(self):
        for value in ("", "``", "`unterminated", "''", "'unterminated"):
            text = self.explicit_plan_identity_log().replace("Invocation ID: workflow-naming-plan-1",
                                                            "Invocation ID: " + value)
            turn, = module.analyze_log(text)
            self.assertNotIn("Plan", turn.spans)
            self.assertTrue(any("identity" in issue for issue in turn.issues))

    def original_heading_log(self):
        return """## Turn: original
Last activity: 2026-10-12T11:48:56-04:00
### Skill invocation 1: 2026-10-12T11:48:56-04:00

$agent-skills:spec-driven-development; invoking parent: $agent-tasks:agent-task
### Skill invocations 7-10: 2026-10-12T11:54:09-04:00

$agent-skills:incremental-implementation; invoking parent: $agent-skills:using-agent-skills
$agent-skills:test-driven-development; invoking parent: $agent-skills:using-agent-skills
$agent-skills:git-workflow-and-versioning; invoking parent: $agent-skills:using-agent-skills
$skill-creator; invoking parent: $agent-skills:using-agent-skills
"""

    def test_grouped_original_headings_preserve_each_call_and_header_timestamp(self):
        turn, = module.analyze_log(self.original_heading_log())
        self.assertEqual(["spec-driven-development", "incremental-implementation",
                          "test-driven-development", "git-workflow-and-versioning", "skill-creator"],
                         [call.name for call in turn.invocations])
        self.assertEqual([datetime.fromisoformat("2026-10-12T11:54:09-04:00")] * 4,
                         [call.at for call in turn.invocations[1:]])
        self.assertEqual(sorted(call.position for call in turn.invocations),
                         [call.position for call in turn.invocations])

    def test_append_only_final_activity_metadata_closes_the_same_turn(self):
        text = self.original_heading_log() + """### Turn completion: 2026-10-12T12:00:00-04:00

Turn ID: original
Turn status: Completed
Last activity: 2026-10-12T12:00:00-04:00
"""
        turn, = module.analyze_log(text)
        self.assertEqual(datetime.fromisoformat("2026-10-12T12:00:00-04:00"), turn.last_activity)
        self.assertEqual(5, len(turn.invocations))
        self.assertGreater(module.combine_turns([turn]).spans["Ship"].seconds, 0)

    def test_final_activity_metadata_rejects_ambiguous_or_other_turn_values(self):
        metadata = """### Turn completion: 2026-10-12T12:00:00-04:00
Turn ID: original
Turn status: Completed
Last activity: 2026-10-12T12:00:00-04:00
"""
        for suffix in (metadata.replace("Turn ID: original", "Turn ID: another"),
                       metadata + "Last activity: 2026-10-12T12:01:00-04:00\n",
                       metadata.replace("Last activity: 2026-10-12T12:00:00", "Last activity: 2026-10-12T11:40:00"),
                       metadata.replace("Turn status: Completed", "Turn status: Unknown"),
                       metadata.replace("Turn completion: 2026-10-12T12:00:00", "Turn completion: 2026-10-12T11:59:59"),
                       metadata.replace("Turn completion: 2026-10-12T12:00:00-04:00", "Turn completion: unavailable")):
            with self.subTest(suffix=suffix):
                turn, = module.analyze_log(self.original_heading_log() + suffix)
                self.assertIsNone(turn.last_activity)
                self.assertTrue(any("Last activity" in issue for issue in turn.issues))

    def test_examples_and_derived_preludes_cannot_supply_final_activity(self):
        original = """## Turn: original
Last activity: 2026-10-12T00:00:10-04:00
### Skill invocation 1: 2026-10-12T00:00:00-04:00
$agent-skills:spec-driven-development
"""
        example = """### Turn completion: 2026-10-12T00:00:20-04:00
Turn ID: original
Turn status: Completed
Last activity: 2026-10-12T00:00:20-04:00
"""
        for suffix in ("### Evidence\nLast activity: 2026-10-12T00:00:20-04:00\n",
                       "~~~markdown\n" + example + "~~~\n",
                       "<pre>\n" + example + "</pre>\n",
                       "<!-- closed --> <!--\n" + example + "-->\n",
                       "## Analytics Prelude\n" + example):
            with self.subTest(suffix=suffix):
                turn, = module.analyze_log(original + suffix)
                self.assertEqual(datetime.fromisoformat("2026-10-12T00:00:10-04:00"), turn.last_activity)

    def test_grouped_heading_cardinality_mismatch_refuses_timing(self):
        text = self.original_heading_log().replace("$skill-creator; invoking parent: $agent-skills:using-agent-skills\n", "")
        turn, = module.analyze_log(text)
        self.assertIsNone(turn.last_activity)
        self.assertTrue(any("grouped" in issue for issue in turn.issues))

    def test_grouped_heading_unsupported_range_or_extra_timestamp_refuses_timing(self):
        for title in ("7-ten: 2026-10-12T11:54:09-04:00", "7-10: 2026-10-12T11:54:09-04:00 and 2026-10-12T12:00:00-04:00"):
            text = self.original_heading_log().replace("7-10: 2026-10-12T11:54:09-04:00", title)
            turn, = module.analyze_log(text)
            self.assertIsNone(turn.last_activity)
            self.assertTrue(any("grouped" in issue for issue in turn.issues))

    def test_singular_range_heading_cannot_drop_the_rest_of_the_group(self):
        text = self.original_heading_log().replace("Skill invocations 7-10", "Skill invocation 7-10")
        turn, = module.analyze_log(text)
        self.assertIsNone(turn.last_activity)
        self.assertTrue(any("grouped" in issue for issue in turn.issues))

    def test_hidden_header_activity_does_not_supply_a_turn_endpoint(self):
        text = """## Turn: hidden
```markdown
Last activity: 2026-10-12T00:00:10-04:00
```
### Skill invocation 1: 2026-10-12T00:00:00-04:00
$agent-skills:spec-driven-development
"""
        turn, = module.analyze_log(text)
        self.assertIsNone(turn.last_activity)
        self.assertFalse(turn.spans)

    def test_indented_event_examples_are_not_skill_invocations(self):
        for indent in ("    ", "\t"):
            text = ("## Turn: example\nLast activity: 2026-10-12T10:02:00-04:00\n"
                    "### Events\n" + indent +
                    "2026-10-12T10:00:00-04:00 Skill invocation: $spec-driven-development\n")
            turn, = module.analyze_log(text)
            self.assertEqual([], turn.invocations)
            self.assertFalse(turn.spans)

    def test_renderer_reference_resolves_from_sibling_log_to_copied_skill(self):
        text = """## Turn: configured
- Last activity: 2026-09-14T00:00:10+00:00
### Skill invocations
1. `2026-09-14T00:00:00+00:00` — invoked `$agent-skills:spec-driven-development`.
"""
        with tempfile.TemporaryDirectory() as temporary:
            base = Path(temporary).resolve()
            repo = base / "repo"
            repo.mkdir()
            config = repo / "workflow-artifact-naming.json"
            config.write_text(json.dumps({"schema": "workflow-artifact-naming/v1", "locations": {"LOG": "../logs"}}))
            before = config.read_bytes()
            copied = repo / ".agents/skills/agent-task"
            shutil.copytree(SCRIPT.parent.parent, copied)
            copied_script = copied / "scripts/render_invocation_elapsed.py"
            spec = importlib.util.spec_from_file_location("copied_elapsed_renderer", copied_script)
            renderer = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(renderer)
            log = base / "logs/LOG-configured.md"
            log.parent.mkdir()
            log.write_text(text)
            turns = renderer.analyze_log(text)
            markdown = renderer.markdown_for_log(turns, renderer.combine_turns(turns), log.stem,
                                                 log_document=log, repository_root=repo)
            self.assertIn("[Renderer and duration key](../repo/.agents/skills/agent-task/scripts/render_invocation_elapsed.py)", markdown)
            self.assertIn("(assets/LOG-configured-log-buckets-dark.png)", markdown)
            self.assertEqual(before, config.read_bytes())

    def test_malformed_location_configuration_refuses_before_chart_output(self):
        with tempfile.TemporaryDirectory() as temporary:
            repo = Path(temporary).resolve()
            log = repo / "logs/LOG-fixture.md"
            log.parent.mkdir()
            log.write_text("## Turn: unavailable\n")
            config = repo / "workflow-artifact-naming.json"
            config.write_bytes(b"{bad settings\n")
            before = config.read_bytes()
            output = log.parent / "assets"
            result = subprocess.run([sys.executable, "-B", str(SCRIPT), "--log", str(log),
                                     "--output-dir", str(output)], capture_output=True, text=True)
            self.assertEqual(1, result.returncode, result.stdout)
            self.assertIn("workflow-artifact-naming.json", result.stderr)
            self.assertNotIn("Traceback", result.stderr)
            self.assertFalse(output.exists())
            self.assertEqual(before, config.read_bytes())

    def test_local_chart_conversion_preserves_recorded_evidence_offsets(self):
        text = """## Turn: source-offset
- Last activity: 2026-01-01T00:00:20.123456-05:00
### Events
1. 2026-01-01T00:00:00.123456-05:00 — Mode started: lifecycle mode `ship`.
2. 2026-01-01T00:00:00.123456-05:00 — Skill invocation: `$agent-skills:incremental-implementation`.
3. 2026-01-01T00:00:05.123456-05:00 — Mode started: lifecycle mode `timing-analysis`.
4. 2026-01-01T00:00:05.123456-05:00 — Skill invocation: `$agent-tasks:agent-task`.
5. 2026-01-01T00:00:10.123456-05:00 — Mode ended: lifecycle mode `timing-analysis`.
6. 2026-01-01T00:00:20.123456-05:00 — Mode ended: lifecycle mode `ship`.
"""
        turns = module.analyze_log(text)
        turn, = turns
        source, _ = module._mode_source(turn, "light", display_zone=ZoneInfo("Asia/Kathmandu"))
        self.assertIn("Asia/Kathmandu", source)
        markdown = module.markdown_for_log(turns, module.combine_turns(turns), "LOG-offset")
        self.assertIn("| 2026-01-01T00:00:00.123456-05:00 | 2026-01-01T00:00:20.123456-05:00 |", markdown)
        self.assertEqual(20, turn.parent_spans["Ship"].seconds)

    def test_clock_chart_uses_os_zone_and_absolute_instants_through_dst(self):
        zone = ZoneInfo("America/New_York")
        start = datetime.fromisoformat("2026-11-01T05:30:00+00:00").astimezone(zone)
        end = datetime.fromisoformat("2026-11-01T06:30:00+00:00").astimezone(zone)
        turn = module.TurnAnalysis("fold", end)
        turn.invocations = [module.Invocation(1, start, "fixture", "", 0)]
        turn.spans = {"Spec": module.Span("Spec", start, end, 0, 1, "fixture")}
        self.assertEqual(3600, turn.spans["Spec"].seconds)
        source, _ = module._mode_source(turn, "dark", display_zone=zone)
        self.assertIn("America/New_York", source)
        self.assertIn("dateFormat x", source)
        self.assertIn("axisFormat %H:%M %Z", source)
        self.assertIn(f"{int(start.timestamp() * 1000)}, 3600s", source)
        self.assertEqual(start, turn.spans["Spec"].start)

    def test_aggregate_clock_ticks_are_hidden_and_not_presented_as_observations(self):
        text = """## Turn: duration
- Last activity: 2026-01-01T00:01:05Z
### Events
1. 2026-01-01T00:00:00Z — Mode started: lifecycle mode `spec`.
2. 2026-01-01T00:00:00Z — Skill invocation: `$agent-skills:spec-driven-development`.
3. 2026-01-01T00:01:05Z — Mode ended: lifecycle mode `spec`.
"""
        combined = module.combine_turns(module.analyze_log(text))
        source, _ = module._mode_source(combined, "light", display_zone=ZoneInfo("America/New_York"))
        self.assertIn("cumulative elapsed; turn gaps excluded", source)
        self.assertIn(".grid .tick text { display: none !important; }", source)
        self.assertEqual(65, combined.spans["Spec"].seconds)

    def test_mode_chart_reuses_shared_presentation_without_changing_intervals(self):
        text = """## Turn: presentation
- Last activity: 2026-01-01T00:01:05Z
### Events
1. 2026-01-01T00:00:00Z — Mode started: lifecycle mode `spec`.
2. 2026-01-01T00:00:00Z — Skill invocation: `$agent-skills:spec-driven-development`.
3. 2026-01-01T00:01:05Z — Mode ended: lifecycle mode `spec`.
"""
        turn, = module.analyze_log(text)
        bodies = []
        for theme, background, ink, bar in (("dark", "#0b1220", "#f8fafc", "#3b82f6"),
                                            ("light", "#ffffff", "#0f172a", "#2563eb")):
            with self.subTest(theme=theme):
                source, actual_background = module._mode_source(turn, theme)
                directive, body = source.split("\n", 1)
                bodies.append(body)
                config = json.loads(directive[len("%%{init: "):-len("}%%")])
                self.assertEqual(background, actual_background)
                self.assertEqual("#dbeafe", config["themeVariables"]["taskBkgColor"])
                self.assertEqual(bar, config["themeVariables"]["doneTaskBkgColor"])
                self.assertEqual("#ffffff", config["themeVariables"]["taskTextColor"])
                self.assertEqual(ink, config["themeVariables"]["taskTextOutsideColor"])
                self.assertEqual(1900, config["gantt"]["useWidth"])
                self.assertEqual(240, config["gantt"]["leftPadding"])
                self.assertEqual(1, config["themeCSS"].count("transform: rotate(0deg)"))
                self.assertIn("font-size: 16px", config["themeCSS"])
                self.assertIn("SPEC 1m05s :done, mode", body)
                self.assertIn("1767225600000, 65s", body)
        self.assertEqual(*bodies)
        self.assertEqual(65, turn.spans["Spec"].seconds)

    def test_standalone_analysis_cutoff_excludes_later_activity_and_turn_gap(self):
        historical = historical_file("logs/LOG-simplify-modes.md").read_text()
        current = """
## Turn: analysis
- Last activity: 2026-09-27T00:00:20+00:00
### Events
1. 2026-09-27T00:00:10+00:00 — Mode started: lifecycle mode `timing-analysis`.
2. 2026-09-27T00:00:10+00:00 — Skill invocation: `$agent-tasks:agent-task`.
### Agent feedback
Observed analysis preparation.
### Events
3. 2026-09-27T00:00:15+00:00 — Mode analysis cutoff: lifecycle mode `timing-analysis`.
4. 2026-09-27T00:00:19+00:00 — Skill invocation: `$agent-skills:extra-skill`.
5. 2026-09-27T00:00:20+00:00 — Mode ended: lifecycle mode `timing-analysis`.
"""
        parsed = module.analyze_log(historical + current, exclude_skills={"release-plugin"})
        turns = [parsed[0], parsed[-1]]
        analysis = turns[-1]
        self.assertEqual(5, analysis.spans["Timing Analysis"].seconds)
        self.assertIn("partial interval", analysis.spans["Timing Analysis"].source)
        self.assertEqual("2026-09-27T00:00:15+00:00", analysis.last_activity.isoformat())
        self.assertEqual(["agent-task"], [row.name for row in analysis.rows])
        combined = module.combine_turns(turns)
        self.assertEqual({"Init": 0, "Spec": 303, "Plan": 139, "Ship": 1798, "Timing Analysis": 5},
                         {mode: span.seconds for mode, span in combined.spans.items()})
        markdown = module.markdown_for_log(turns, combined, "LOG-simplify-modes")
        self.assertIn("| Timing Analysis |", markdown)
        self.assertIn("partial interval", markdown)
        self.assertIn("true mode end remains unavailable", markdown)
        self.assertIn("Timing Analysis", module._skill_svg(combined, "dark").decode())

    def test_analysis_requires_explicit_endpoint_instead_of_last_activity(self):
        text = """## Turn: incomplete
- Last activity: 2026-09-27T00:00:20+00:00
### Events
1. 2026-09-27T00:00:10+00:00 — Mode started: lifecycle mode `timing-analysis`.
2. 2026-09-27T00:00:10+00:00 — Skill invocation: `$agent-tasks:agent-task`.
"""
        turn, = module.analyze_log(text)
        self.assertNotIn("Timing Analysis", turn.spans)
        self.assertTrue(any("Timing Analysis end unavailable" in issue for issue in turn.issues))

    def test_completed_analysis_uses_explicit_heading_end(self):
        text = """## Turn: completed
Last activity: 2026-09-27T00:00:20+00:00
### Mode started
Lifecycle mode: timing-analysis
Timestamp: 2026-09-27T00:00:10+00:00
### Skill invocation
Timestamp: 2026-09-27T00:00:10+00:00
Invocation: @Agent-Tasks
### Mode ended
Lifecycle mode: timing-analysis
Timestamp: 2026-09-27T00:00:16+00:00
"""
        turn, = module.analyze_log(text)
        self.assertEqual(6, turn.spans["Timing Analysis"].seconds)
        self.assertEqual("explicit; local timing only; invocation identity unavailable",
                         turn.spans["Timing Analysis"].source)
        self.assertEqual(4, turn.unassigned_seconds)

    def test_nested_analysis_leaf_totals_preserve_parent_endpoints(self):
        text = """## Turn: nested
- Last activity: 2026-09-27T00:00:20+00:00
### Events
1. 2026-09-27T00:00:00+00:00 — Mode started: lifecycle mode `ship`.
2. 2026-09-27T00:00:00+00:00 — Skill invocation: `$agent-skills:incremental-implementation`.
3. 2026-09-27T00:00:10+00:00 — Mode started: lifecycle mode `timing-analysis`.
4. 2026-09-27T00:00:10+00:00 — Skill invocation: `$agent-tasks:agent-task`.
5. 2026-09-27T00:00:15+00:00 — Mode ended: lifecycle mode `timing-analysis`.
6. 2026-09-27T00:00:15+00:00 — Skill invocation: `$agent-skills:shipping-and-launch`.
7. 2026-09-27T00:00:20+00:00 — Mode ended: lifecycle mode `ship`.
"""
        turn, = module.analyze_log(text)
        self.assertEqual({"Ship": 15, "Timing Analysis": 5},
                         {mode: span.seconds for mode, span in turn.spans.items()})
        self.assertEqual(20, turn.parent_spans["Ship"].seconds)
        self.assertEqual(0, turn.unassigned_seconds)
        self.assertEqual([("Ship", 10), ("Timing Analysis", 5), ("Ship", 5)],
                         [(row.mode, row.seconds) for row in turn.rows])
        markdown = module.markdown_for_log([turn], module.combine_turns([turn]), "LOG-nested")
        self.assertIn("non-additive", markdown)
        self.assertIn("2026-09-27T00:00:20+00:00", markdown)
        source, _ = module._mode_source(turn, "dark")
        self.assertIn("TIMING ANALYSIS 5s", source)

    def test_heading_cutoff_is_partial_without_a_fabricated_end(self):
        text = """## Turn: headed-cutoff
Last activity: 2026-09-27T00:00:20+00:00
### Event 1 — Mode boundary — 2026-09-27T00:00:10+00:00
Lifecycle mode: timing-analysis; boundary: start.
### Skill invocation
Timestamp: 2026-09-27T00:00:10+00:00
Invocation: @Agent-Tasks
### Mode analysis cutoff
Lifecycle mode: timing-analysis
Timestamp: 2026-09-27T00:00:16+00:00
"""
        turn, = module.analyze_log(text)
        self.assertEqual(6, turn.spans["Timing Analysis"].seconds)
        self.assertIn("partial interval", turn.spans["Timing Analysis"].source)

    def test_analysis_conflicting_or_backward_boundaries_are_unavailable(self):
        base = """## Turn: invalid-analysis
- Last activity: 2026-09-27T00:00:20+00:00
### Events
1. 2026-09-27T00:00:10+00:00 — Mode started: lifecycle mode `timing-analysis`.
2. 2026-09-27T00:00:10+00:00 — Skill invocation: `$agent-tasks:agent-task`.
"""
        endpoints = (
            "3. 2026-09-27T00:00:09+00:00 — Mode analysis cutoff: lifecycle mode `timing-analysis`.\n",
            "3. 2026-09-27T00:00:15+00:00 — Mode ended: lifecycle mode `timing-analysis`.\n"
            "4. 2026-09-27T00:00:16+00:00 — Mode ended: lifecycle mode `timing-analysis`.\n",
        )
        for endpoint in endpoints:
            with self.subTest(endpoint=endpoint):
                turn, = module.analyze_log(base + endpoint)
                self.assertNotIn("Timing Analysis", turn.spans)
                self.assertTrue(turn.issues)

    def test_unresolved_analysis_is_not_charged_to_its_parent(self):
        text = """## Turn: unresolved-child
- Last activity: 2026-09-27T00:00:20+00:00
### Events
1. 2026-09-27T00:00:00+00:00 — Mode started: lifecycle mode `ship`.
2. 2026-09-27T00:00:00+00:00 — Skill invocation: `$agent-skills:incremental-implementation`.
3. 2026-09-27T00:00:10+00:00 — Mode started: lifecycle mode `timing-analysis`.
4. 2026-09-27T00:00:10+00:00 — Skill invocation: `$agent-tasks:agent-task`.
"""
        turn, = module.analyze_log(text)
        self.assertEqual(10, turn.spans["Ship"].seconds)
        self.assertEqual(10, turn.unassigned_seconds)
        self.assertNotIn("Timing Analysis", turn.spans)
        self.assertFalse(any(row.visible and row.name == "agent-task" for row in turn.rows))

    def test_crossing_or_conflicting_analysis_does_not_inflate_parent_totals(self):
        base = """## Turn: ambiguous-child
- Last activity: 2026-09-27T00:00:20+00:00
### Events
1. 2026-09-27T00:00:00+00:00 — Mode started: lifecycle mode `ship`.
2. 2026-09-27T00:00:00+00:00 — Skill invocation: `$agent-skills:incremental-implementation`.
3. 2026-09-27T00:00:05+00:00 — Mode started: lifecycle mode `timing-analysis`.
4. 2026-09-27T00:00:05+00:00 — Skill invocation: `$agent-tasks:agent-task`.
"""
        tails = (
            "5. 2026-09-27T00:00:10+00:00 — Mode ended: lifecycle mode `ship`.\n"
            "6. 2026-09-27T00:00:15+00:00 — Mode ended: lifecycle mode `timing-analysis`.\n",
            "5. 2026-09-27T00:00:06+00:00 — Mode started: lifecycle mode `timing-analysis`.\n"
            "6. 2026-09-27T00:00:15+00:00 — Mode ended: lifecycle mode `timing-analysis`.\n"
            "7. 2026-09-27T00:00:20+00:00 — Mode ended: lifecycle mode `ship`.\n",
        )
        for tail in tails:
            with self.subTest(tail=tail):
                turn, = module.analyze_log(base + tail)
                self.assertEqual({}, turn.spans)
                self.assertIn("Ship", turn.parent_spans)
                self.assertTrue(turn.issues)

    def test_analysis_endpoint_identity_must_match_its_start(self):
        text = """## Turn: mismatched-identity
- Last activity: 2026-09-27T00:00:20+00:00
### Events
1. 2026-09-27T00:00:10+00:00 — Mode started: lifecycle mode `timing-analysis`; invocation ID first.
2. 2026-09-27T00:00:10+00:00 — Skill invocation: `$agent-tasks:agent-task`.
3. 2026-09-27T00:00:15+00:00 — Mode analysis cutoff: lifecycle mode `timing-analysis`; invocation ID second.
"""
        turn, = module.analyze_log(text)
        self.assertNotIn("Timing Analysis", turn.spans)
        self.assertTrue(any("identity" in issue for issue in turn.issues))

    def test_full_opaque_identity_and_existing_event_forms_are_compared(self):
        forms = ("invocation ID {value}", "invocation: {value}", "invocation `{value}`",
                 "invocation ID: `{value}`")
        for form in forms:
            for end_id, valid in (("run:first", True), ("run:second", False)):
                with self.subTest(form=form, end_id=end_id):
                    text = """## Turn: full-identity
- Last activity: 2026-09-27T00:00:20+00:00
### Events
1. 2026-09-27T00:00:10+00:00 — Mode started: lifecycle mode `timing-analysis`; START.
2. 2026-09-27T00:00:10+00:00 — Skill invocation: `$agent-tasks:agent-task`.
3. 2026-09-27T00:00:15+00:00 — Mode analysis cutoff: lifecycle mode `timing-analysis`; END.
""".replace("START", form.format(value="run:first")).replace("END", form.format(value=end_id))
                    turn, = module.analyze_log(text)
                    self.assertEqual(valid, "Timing Analysis" in turn.spans)
                    if not valid:
                        self.assertTrue(any("identity" in issue for issue in turn.issues))

    def test_explicit_analysis_parent_identity_must_match_end_and_overlapped_parent(self):
        for start_parent, end_parent, valid in (("run:ship", "run:ship", True),
                                                ("other", "other", False),
                                                ("run:ship", "changed", False),
                                                ("None", "None", False)):
            with self.subTest(start_parent=start_parent, end_parent=end_parent):
                text = """## Turn: parents
- Last activity: 2026-09-27T00:00:20+00:00
### Events
1. 2026-09-27T00:00:00+00:00 — Mode started: lifecycle mode `ship`; invocation: run:ship; parent: run:build-all.
2. 2026-09-27T00:00:00+00:00 — Skill invocation: `$agent-skills:incremental-implementation`.
3. 2026-09-27T00:00:05+00:00 — Mode started: lifecycle mode `timing-analysis`; invocation ID run:analysis; parent invocation ID START_PARENT.
4. 2026-09-27T00:00:05+00:00 — Skill invocation: `$agent-tasks:agent-task`.
5. 2026-09-27T00:00:10+00:00 — Mode ended: lifecycle mode `timing-analysis`; invocation ID run:analysis; parent invocation ID END_PARENT.
6. 2026-09-27T00:00:20+00:00 — Mode ended: lifecycle mode `ship`; invocation: run:ship; parent: run:build-all.
""".replace("START_PARENT", start_parent).replace("END_PARENT", end_parent)
                turn, = module.analyze_log(text)
                self.assertEqual(valid, "Timing Analysis" in turn.spans)
                self.assertEqual(20, turn.parent_spans["Ship"].seconds)
                if valid:
                    self.assertEqual(15, turn.spans["Ship"].seconds)
                else:
                    self.assertTrue(any("parent identity" in issue for issue in turn.issues))
                    self.assertGreater(turn.unassigned_seconds, 0)

    def test_legacy_analysis_without_identity_is_explicitly_local_evidence(self):
        text = """## Turn: legacy
- Last activity: 2026-09-27T00:00:20+00:00
### Events
1. 2026-09-27T00:00:10+00:00 — Mode started: lifecycle mode `timing-analysis`.
2. 2026-09-27T00:00:10+00:00 — Skill invocation: `$agent-tasks:agent-task`.
3. 2026-09-27T00:00:15+00:00 — Mode ended: lifecycle mode `timing-analysis`.
"""
        turn, = module.analyze_log(text)
        self.assertEqual(5, turn.spans["Timing Analysis"].seconds)
        self.assertIn("local timing only", turn.spans["Timing Analysis"].source)
        self.assertIn("identity unavailable", turn.spans["Timing Analysis"].source)

    def test_conflicting_analysis_preserves_disjoint_completed_phases(self):
        text = """## Turn: disjoint
- Last activity: 2026-09-27T00:00:20+00:00
### Events
1. 2026-09-27T00:00:00+00:00 — Mode started: lifecycle mode `spec`.
2. 2026-09-27T00:00:00+00:00 — Skill invocation: `$agent-skills:spec-driven-development`.
3. 2026-09-27T00:00:02+00:00 — Mode ended: lifecycle mode `spec`.
4. 2026-09-27T00:00:02+00:00 — Mode started: lifecycle mode `plan`.
5. 2026-09-27T00:00:02+00:00 — Skill invocation: `$agent-skills:planning-and-task-breakdown`.
6. 2026-09-27T00:00:04+00:00 — Mode ended: lifecycle mode `plan`.
7. 2026-09-27T00:00:04+00:00 — Mode started: lifecycle mode `ship`.
8. 2026-09-27T00:00:04+00:00 — Skill invocation: `$agent-skills:incremental-implementation`.
9. 2026-09-27T00:00:05+00:00 — Mode started: lifecycle mode `timing-analysis`; invocation ID first.
10. 2026-09-27T00:00:06+00:00 — Mode started: lifecycle mode `timing-analysis`; invocation ID second.
11. 2026-09-27T00:00:10+00:00 — Mode ended: lifecycle mode `timing-analysis`; invocation ID second.
12. 2026-09-27T00:00:20+00:00 — Mode ended: lifecycle mode `ship`.
"""
        turn, = module.analyze_log(text)
        self.assertEqual({"Spec": 2, "Plan": 2}, {mode: span.seconds for mode, span in turn.spans.items()})
        self.assertEqual(16, turn.unassigned_seconds)
        self.assertEqual(16, turn.parent_spans["Ship"].seconds)

    def test_legacy_routing_cues_start_at_router_not_anchor(self):
        text = historical_file("logs/LOG-simplify-modes.md").read_text()
        turn = module.analyze_log(text, exclude_skills={"release-plugin"})[0]
        self.assertEqual("25b1cc2c-faba-460f-88df-3c1c2b6bb5e5", turn.turn_id)
        self.assertEqual({"Init": 0, "Spec": 303, "Plan": 139, "Ship": 1798},
                         {name: span.seconds for name, span in turn.spans.items()})
        self.assertEqual({"Spec": "routing", "Plan": "routing", "Ship": "routing"},
                         {name: span.source for name, span in turn.spans.items() if name != "Init"})
        self.assertEqual(12, len(turn.invocations))
        self.assertEqual(["spec-driven-development", "planning-and-task-breakdown",
                          "incremental-implementation", "test-driven-development",
                          "code-review-and-quality", "git-workflow-and-versioning",
                          "shipping-and-launch"],
                         [row.name for row in turn.rows if row.visible])
        self.assertEqual(537, turn.spans["Ship"].seconds - sum(
            row.seconds for row in turn.rows if row.mode == "Ship" and row.visible))
        self.assertFalse(any("release-plugin" in row.name and row.visible for row in turn.rows))
        default_turn = module.analyze_log(text)[0]
        release, = (row for row in default_turn.rows if row.name == "release-plugin")
        self.assertTrue(release.visible)
        self.assertEqual(537, release.seconds)
        markdown = module.markdown_for_turn(turn, "LOG-simplify-modes")
        self.assertIn("| Ship | 29m58s | 21m01s | 8m57s |", markdown)

    def test_explicit_events_override_routers_and_preserve_gaps(self):
        text = """# Agent Task Turn Log: fixture
Schema: agent-task-turn-log/v1

## Turn: first
- Last activity: 2026-09-14T00:00:20+00:00
### Events
1. 2026-09-14T00:00:00+00:00 — Skill invocation: `$agent-tasks:agent-task`.
2. 2026-09-14T00:00:01+00:00 — Skill invocation: `$agent-skills:using-agent-skills`; specification routing.
3. 2026-09-14T00:00:02+00:00 — Mode started: lifecycle mode `spec`.
4. 2026-09-14T00:00:03+00:00 — Skill invocation: `$agent-skills:spec-driven-development`.
5. 2026-09-14T00:00:05+00:00 — Mode ended: lifecycle mode `spec`.
6. 2026-09-14T00:00:07+00:00 — Mode started: lifecycle mode `plan`.
7. 2026-09-14T00:00:08+00:00 — Skill invocation: `$agent-skills:planning-and-task-breakdown`.
8. 2026-09-14T00:00:10+00:00 — Mode ended: lifecycle mode `plan`.
9. 2026-09-14T00:00:12+00:00 — Mode started: lifecycle mode `ship`.
10. 2026-09-14T00:00:13+00:00 — Skill invocation: `$agent-skills:new-skill`.
11. 2026-09-14T00:00:18+00:00 — Mode ended: lifecycle mode `ship`.
"""
        turn, = module.analyze_log(text)
        self.assertEqual({"Init": 2, "Spec": 3, "Plan": 3, "Ship": 6},
                         {name: span.seconds for name, span in turn.spans.items()})
        self.assertEqual("explicit", turn.spans["Spec"].source)
        self.assertEqual("Init", turn.rows[1].mode)
        self.assertIn("new-skill", [row.name for row in turn.rows if row.visible])
        self.assertEqual(6, turn.unassigned_seconds)
        self.assertEqual(20, sum(span.seconds for span in turn.spans.values()) + turn.unassigned_seconds)

    def test_anchor_fallback_and_equal_timestamp_repeats_keep_order(self):
        text = """## Turn: anchors
- Last activity: 2026-09-14T00:00:10+00:00
### Skill invocations
1. `2026-09-14T00:00:00+00:00` — invoked `$agent-tasks:agent-task`.
2. `2026-09-14T00:00:01+00:00` — invoked `$agent-skills:spec-driven-development`.
3. `2026-09-14T00:00:03+00:00` — invoked `$agent-skills:planning-and-task-breakdown`.
4. `2026-09-14T00:00:03+00:00` — invoked `$agent-skills:planning-and-task-breakdown`.
5. `2026-09-14T00:00:04+00:00` — invoked `$agent-skills:incremental-implementation`.
6. `2026-09-14T00:00:06+00:00` — invoked `$agent-skills:extra-skill`.
"""
        turn, = module.analyze_log(text)
        self.assertEqual({"Init": 1, "Spec": 2, "Plan": 1, "Ship": 6},
                         {name: span.seconds for name, span in turn.spans.items()})
        self.assertTrue(all(span.source == "anchor" for name, span in turn.spans.items() if name != "Init"))
        self.assertEqual([0, 1], [row.seconds for row in turn.rows if row.name == "planning-and-task-breakdown"])
        self.assertEqual([3, 4], [row.index for row in turn.rows if row.name == "planning-and-task-breakdown"])

    def test_conflicting_cues_are_unresolved_and_turns_do_not_mix(self):
        text = """## Turn: conflict
- Last activity: 2026-09-14T00:00:10+00:00
### Skill invocations
1. `2026-09-14T00:00:00+00:00` — invoked `$agent-tasks:agent-task`.
2. `2026-09-14T00:00:01+00:00` — invoked `$agent-skills:using-agent-skills`; specification routing.
3. `2026-09-14T00:00:02+00:00` — invoked `$agent-skills:using-agent-skills`; specification routing.
4. `2026-09-14T00:00:03+00:00` — invoked `$agent-skills:spec-driven-development`.
## Turn: second
- Last activity: 2026-09-14T00:00:21+00:00
### Skill invocations
1. `2026-09-14T00:00:20+00:00` — invoked `$agent-skills:incremental-implementation`.
"""
        first, second = module.analyze_log(text)
        self.assertNotIn("Spec", first.spans)
        self.assertTrue(any("Spec" in issue for issue in first.issues))
        self.assertEqual({"Ship": 1}, {name: span.seconds for name, span in second.spans.items()})

    def test_heading_style_skill_and_mode_records(self):
        text = """## Turn: headed
Last activity: 2026-09-14T00:00:10+00:00
### Skill invocation
Timestamp: 2026-09-14T00:00:00+00:00
Invocation: @Agent-Tasks
### Mode started
Lifecycle mode: spec
Timestamp: 2026-09-14T00:00:01+00:00
### Skill invocation
Timestamp: 2026-09-14T00:00:02+00:00
Invocation: $agent-skills:spec-driven-development
### Mode ended
Lifecycle mode: spec
Timestamp: 2026-09-14T00:00:05+00:00
### Event 5 — Mode boundary — 2026-09-14T00:00:07+00:00
Lifecycle mode: plan; boundary: start.
### Event 6 — Skill invocation — 2026-09-14T00:00:08+00:00
`$agent-skills:planning-and-task-breakdown`; phase: plan.
"""
        turn, = module.analyze_log(text)
        self.assertEqual(3, len(turn.invocations))
        self.assertEqual({"Init": 1, "Spec": 4, "Plan": 3},
                         {name: span.seconds for name, span in turn.spans.items()})
        self.assertEqual(2, turn.unassigned_seconds)

    def test_missing_middle_boundary_does_not_extend_previous_mode(self):
        text = """## Turn: missing-plan
- Last activity: 2026-09-14T00:00:10+00:00
### Skill invocations
1. `2026-09-14T00:00:00+00:00` — invoked `$agent-skills:spec-driven-development`.
2. `2026-09-14T00:00:08+00:00` — invoked `$agent-skills:incremental-implementation`.
"""
        turn, = module.analyze_log(text)
        self.assertNotIn("Spec", turn.spans)
        self.assertEqual(2, turn.spans["Ship"].seconds)
        self.assertEqual(8, turn.unassigned_seconds)
        self.assertTrue(any("Plan" in issue for issue in turn.issues))

    def test_missing_turn_header_does_not_borrow_a_later_activity_note(self):
        text = """## Turn: no-header
### Skill invocations
1. `2026-09-14T00:00:00+00:00` — invoked `$agent-skills:spec-driven-development`.
### Evidence
Last activity: 2026-09-14T00:00:10+00:00
"""
        turn, = module.analyze_log(text)
        self.assertEqual({}, turn.spans)
        self.assertIn("Missing or invalid Last activity", turn.issues)

    def test_ambiguous_routing_comment_does_not_silently_fall_back(self):
        text = """## Turn: ambiguous-route
- Last activity: 2026-09-14T00:00:10+00:00
### Skill invocations
1. `2026-09-14T00:00:00+00:00` — invoked `$agent-skills:using-agent-skills`; specification routing and planning routing.
2. `2026-09-14T00:00:03+00:00` — invoked `$agent-skills:spec-driven-development`.
3. `2026-09-14T00:00:05+00:00` — invoked `$agent-skills:planning-and-task-breakdown`.
"""
        turn, = module.analyze_log(text)
        self.assertNotIn("Spec", turn.spans)
        self.assertNotIn("Plan", turn.spans)
        self.assertTrue(any("ambiguous routing" in issue for issue in turn.issues))

    def test_explicit_mode_can_start_before_first_skill_invocation(self):
        text = """## Turn: early-start
- Last activity: 2026-09-14T00:00:10+00:00
### Events
1. 2026-09-14T00:00:00+00:00 — Mode started: lifecycle mode `spec`.
2. 2026-09-14T00:00:03+00:00 — Skill invocation: `$agent-skills:spec-driven-development`.
"""
        turn, = module.analyze_log(text)
        self.assertEqual(10, turn.spans["Spec"].seconds)
        self.assertEqual(0, turn.unassigned_seconds)

    def test_artifact_names_and_content_are_stable(self):
        text = """## Turn: stable
- Last activity: 2026-09-14T00:00:10+00:00
### Skill invocations
1. `2026-09-14T00:00:00+00:00` — invoked `$agent-skills:spec-driven-development`.
2. `2026-09-14T00:00:05+00:00` — invoked `$agent-skills:brand-new-skill`.
"""
        turn, = module.analyze_log(text)
        with tempfile.TemporaryDirectory() as temp:
            output = Path(temp)
            def render_fixture(command, **options):
                target = Path(command[command.index("-o") + 1])
                if command[0] == "mmdc":
                    self.assertEqual(module.presentation.resolve_os_timezone().key, options["env"]["TZ"])
                    target.write_text('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 50"/>')
                else:
                    target.write_bytes(b"\x89PNG\r\n\x1a\nfixture")

            with patch.dict(os.environ, {"TZ": "Pacific/Honolulu"}), patch("shutil.which", return_value="/fixture/tool"), patch("subprocess.run", side_effect=render_fixture):
                paths = module.render_turn(turn, "LOG-dynamic-skill-invocation-timing-analysis", output)
            self.assertEqual(10, len(paths))
            for path in paths:
                self.assertTrue(path.name.startswith("LOG-dynamic-skill-invocation-timing-analysis-stable-"))
                self.assertGreater(path.stat().st_size, 0)
            self.assertIn("Skill Elapsed Times", next(path for path in paths if path.name.endswith("skill-elapsed-dark.svg")).read_text())
            self.assertNotIn(">0s<", next(path for path in paths if path.name.endswith("skill-elapsed-dark.svg")).read_text())
            source = next(path for path in paths if path.name.endswith("buckets-dark.mmd")).read_text()
            self.assertIn("SPEC 10s", source)
            self.assertNotIn("Buckets", source)
            rendered_mode = next(path for path in paths if path.name.endswith("buckets-dark.svg")).read_text()
            self.assertIn("Exact elapsed values", rendered_mode)
            self.assertIn("SPEC 10s", rendered_mode)
            self.assertIn("display widths not to scale", rendered_mode)
            before = {p.name: p.read_bytes() for p in paths}
            module.render_turn(turn, "LOG-dynamic-skill-invocation-timing-analysis", output)
            self.assertEqual(before, {p.name: p.read_bytes() for p in paths})
            mode_svg = next(path for path in paths if path.name.endswith("buckets-dark.svg"))
            mode_svg.write_text(mode_svg.read_text().replace('data-invocation-chart-version="2"', ''))
            with patch("shutil.which", return_value="/fixture/tool"), patch("subprocess.run", side_effect=render_fixture):
                module.render_turn(turn, "LOG-dynamic-skill-invocation-timing-analysis", output)
            self.assertIn('data-invocation-chart-version="2"', mode_svg.read_text())
            png = next(path for path in paths if path.name.endswith("skill-elapsed-dark.png"))
            png.write_bytes(b"corrupt")
            with self.assertRaises(ValueError):
                module.render_turn(turn, "LOG-dynamic-skill-invocation-timing-analysis", output)

    def test_dangling_output_symlink_is_rejected_before_rendering(self):
        text = """## Turn: symlink
- Last activity: 2026-09-14T00:00:02+00:00
### Skill invocations
1. `2026-09-14T00:00:00+00:00` — invoked `$agent-skills:spec-driven-development`.
"""
        turn, = module.analyze_log(text)
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            output = root / "assets"
            output.mkdir()
            outside = root / "outside.mmd"
            (output / "LOG-dynamic-skill-invocation-timing-analysis-symlink-buckets-dark.mmd").symlink_to(outside)
            with self.assertRaises(ValueError):
                module.render_turn(turn, "LOG-dynamic-skill-invocation-timing-analysis", output)
            self.assertFalse(outside.exists())

    def test_changed_turn_refreshes_its_existing_chart_assets(self):
        text = """## Turn: refresh
- Last activity: 2026-09-14T00:00:10+00:00
### Skill invocations
1. `2026-09-14T00:00:00+00:00` — invoked `$agent-skills:spec-driven-development`.
"""
        def render_fixture(command, **_):
            target = Path(command[command.index("-o") + 1])
            if command[0] == "mmdc":
                target.write_text('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 50"/>')
            else:
                target.write_bytes(b"\x89PNG\r\n\x1a\nfixture")

        with tempfile.TemporaryDirectory() as temp, patch("shutil.which", return_value="/fixture/tool"), patch("subprocess.run", side_effect=render_fixture):
            output = Path(temp)
            paths = module.render_turn(module.analyze_log(text)[0], "LOG-dynamic-skill-invocation-timing-analysis", output)
            source = next(path for path in paths if path.name.endswith("buckets-dark.mmd"))
            self.assertIn("SPEC 10s", source.read_text())
            updated = module.analyze_log(text.replace("00:00:10", "00:00:12"))[0]
            module.render_turn(updated, "LOG-dynamic-skill-invocation-timing-analysis", output)
            self.assertIn("SPEC 12s", source.read_text())
            self.assertEqual(10, len(list(output.iterdir())))

    def test_log_pair_sums_independent_turns_without_between_turn_gap(self):
        text = """## Turn: first
- Last activity: 2026-09-14T00:00:10+00:00
### Skill invocations
1. `2026-09-14T00:00:00+00:00` — invoked `$agent-skills:spec-driven-development`.

## Turn: second
- Last activity: 2026-09-14T01:00:05+00:00
### Skill invocations
1. `2026-09-14T01:00:00+00:00` — invoked `$agent-skills:spec-driven-development`.
"""
        turns = module.analyze_log(text)
        combined = module.combine_turns(turns)
        self.assertEqual(15, combined.spans["Spec"].seconds)
        self.assertEqual(0, combined.unassigned_seconds)
        self.assertEqual(["T1 · spec-driven-development", "T2 · spec-driven-development"],
                         [row.name for row in combined.rows if row.visible])
        markdown = module.markdown_for_log(turns, combined, "LOG-dynamic-skill-invocation-timing-analysis")
        self.assertIn("inter-turn gaps are excluded", markdown)
        self.assertIn("| T1 | first |", markdown)
        self.assertIn("| T2 | second |", markdown)
        self.assertEqual(2, markdown.count("spec-driven-development`"))
        self.assertIn("LOG-dynamic-skill-invocation-timing-analysis-log-buckets-dark.png", markdown)
        self.assertIn("[Renderer and duration key](../skills/agent-task/scripts/render_invocation_elapsed.py)", markdown)
        unsafe_turns = module.analyze_log(text.replace("## Turn: first", "## Turn: first|<img>"))
        safe_markdown = module.markdown_for_log(unsafe_turns, module.combine_turns(unsafe_turns),
                                                "LOG-dynamic-skill-invocation-timing-analysis")
        self.assertIn("first\\|&lt;img&gt;", safe_markdown)

    def test_refresh_rejects_unrelated_existing_source(self):
        text = """## Turn: collision
- Last activity: 2026-09-14T00:00:10+00:00
### Skill invocations
1. `2026-09-14T00:00:00+00:00` — invoked `$agent-skills:spec-driven-development`.
"""
        with tempfile.TemporaryDirectory() as temp:
            output = Path(temp)
            source = output / "LOG-dynamic-skill-invocation-timing-analysis-collision-buckets-dark.mmd"
            source.write_text("unrelated chart source")
            with self.assertRaises(FileExistsError):
                module.render_turn(module.analyze_log(text)[0], "LOG-dynamic-skill-invocation-timing-analysis", output)
            self.assertEqual("unrelated chart source", source.read_text())

    def test_real_turn_named_log_keeps_recorded_time_title(self):
        text = """## Turn: log
- Last activity: 2026-09-14T00:00:10+00:00
### Skill invocations
1. `2026-09-14T00:00:00+00:00` — invoked `$agent-skills:spec-driven-development`.
"""
        turn, = module.analyze_log(text)
        source, _ = module._mode_source(turn, "dark", display_zone=ZoneInfo("America/New_York"))
        self.assertIn("Elapsed time by mode (America/New_York; local time with offset)", source)


if __name__ == "__main__":
    unittest.main()
