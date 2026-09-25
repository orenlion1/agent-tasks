#!/usr/bin/env python3
"""Behavioral checks for per-turn invocation timing and chart artifacts."""

import importlib.util
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[3]
SCRIPT = ROOT / "skills/agent-task/scripts/render_invocation_elapsed.py"
SPEC = importlib.util.spec_from_file_location("render_invocation_elapsed", SCRIPT)
assert SPEC and SPEC.loader
module = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(module)


class InvocationElapsedChartsTest(unittest.TestCase):
    def test_legacy_routing_cues_start_at_router_not_anchor(self):
        text = (ROOT / "logs/LOG-simplify-modes.md").read_text()
        turn, = module.analyze_log(text, exclude_skills={"release-plugin"})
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
        default_turn, = module.analyze_log(text)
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
            def render_fixture(command, **_):
                target = Path(command[command.index("-o") + 1])
                if command[0] == "mmdc":
                    target.write_text('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 50"/>')
                else:
                    target.write_bytes(b"\x89PNG\r\n\x1a\nfixture")

            with patch("shutil.which", return_value="/fixture/tool"), patch("subprocess.run", side_effect=render_fixture):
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
        source, _ = module._mode_source(turn, "dark")
        self.assertIn("Elapsed time by mode (UTC)", source)


if __name__ == "__main__":
    unittest.main()
