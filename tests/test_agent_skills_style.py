#!/usr/bin/env python3
"""Contracts that keep agent-task aligned with the pinned Agent Skills anatomy."""

from pathlib import Path
import re
import subprocess
import unittest


ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "skills" / "agent-task" / "SKILL.md"
SCRIPTS = ROOT / "skills" / "agent-task" / "scripts"


class AgentSkillsStyleTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.skill = SKILL.read_text(encoding="utf-8")

    def section(self, heading: str) -> str:
        return self.skill.split(f"## {heading}", 1)[1].split("\n## ", 1)[0]

    def test_skill_uses_the_standard_entry_point_shape(self) -> None:
        self.assertIn("# Agent Task\n", self.skill)
        headings = [
            "## Overview",
            "## When to Use",
            "## Common Rationalizations",
            "## Red Flags",
            "## Verification",
        ]
        positions = [self.skill.index(heading) for heading in headings]
        self.assertEqual(sorted(positions), positions)

    def test_common_rationalizations_use_the_upstream_table_pattern(self) -> None:
        rationalizations = self.section("Common Rationalizations")
        self.assertRegex(
            rationalizations,
            re.compile(
                r"\| Rationalization \| Reality \|\n"
                r"\| --- \| --- \|\n"
                r"(?:\| .+ \| .+ \|\n)+"
            ),
        )

    def test_verification_is_an_evidence_checklist(self) -> None:
        verification = self.section("Verification")
        checks = re.findall(r"^- \[ \] .+$", verification, re.MULTILINE)
        self.assertGreaterEqual(len(checks), 5)
        self.assertIn("read-back", verification.lower())

    def test_runnable_helpers_follow_agent_skills_script_conventions(self) -> None:
        helpers = sorted(path for path in SCRIPTS.iterdir() if path.is_file())
        self.assertEqual([
            "collect_local_usage.py", "enrich_timing_sequence.py", "prepare_local_timing_analysis.py",
            "record_skill_invocations.py",
            "render_invocation_elapsed.py", "resolve_artifact_names.py", "resolve_completion_report_config.py", "resolve_task_names.sh",
            "resolve_timing_analysis_config.py", "resolve_turn_runtime.py", "retrieve_agento11y_usage.py",
            "statusline_runtime_evidence.py", "timing_presentation.py",
            "validate_completion_report.py", "validate_timing_analysis.py", "validate_traceability.py",
        ], [path.name for path in helpers])
        traceability = SCRIPTS / "validate_traceability.py"
        help_text = subprocess.run([str(traceability), "--help"], capture_output=True, text=True)
        self.assertEqual(0, help_text.returncode, help_text.stderr)
        for flag in ("--source", "--spec", "--plan", "--candidate", "--readback"):
            self.assertIn(flag, help_text.stdout)
        local_preparation = SCRIPTS / "prepare_local_timing_analysis.py"
        self.assertTrue(local_preparation.read_text(encoding="utf-8").startswith("#!/usr/bin/env python3\n"))
        self.assertTrue(local_preparation.stat().st_mode & 0o111)
        self.assertEqual(0, subprocess.run([str(local_preparation), "--help"], capture_output=True).returncode)
        enrichment = SCRIPTS / "enrich_timing_sequence.py"
        self.assertTrue(enrichment.read_text(encoding="utf-8").startswith("#!/usr/bin/env python3\n"))
        self.assertTrue(enrichment.stat().st_mode & 0o111)
        enrichment_help = subprocess.run([str(enrichment), "--help"], capture_output=True, text=True)
        self.assertEqual(0, enrichment_help.returncode, enrichment_help.stderr)
        self.assertIn("--prepared", enrichment_help.stdout)
        timing_config = SCRIPTS / "resolve_timing_analysis_config.py"
        self.assertTrue(timing_config.read_text(encoding="utf-8").startswith("#!/usr/bin/env python3\n"))
        self.assertTrue(timing_config.stat().st_mode & 0o111)
        self.assertEqual(0, subprocess.run([str(timing_config), "--help"], capture_output=True).returncode)
        collector = SCRIPTS / "collect_local_usage.py"
        self.assertTrue(collector.read_text(encoding="utf-8").startswith("#!/usr/bin/env python3\n"))
        self.assertTrue(collector.stat().st_mode & 0o111)
        collector_help = subprocess.run([str(collector), "--help"], capture_output=True, text=True)
        self.assertEqual(0, collector_help.returncode, collector_help.stderr)
        self.assertIn("--task-evidence", collector_help.stdout)
        chart_renderer = SCRIPTS / "render_invocation_elapsed.py"
        self.assertTrue(chart_renderer.read_text(encoding="utf-8").startswith("#!/usr/bin/env python3\n"))
        self.assertTrue(chart_renderer.stat().st_mode & 0o111)
        self.assertEqual(0, subprocess.run([str(chart_renderer), "--help"], capture_output=True).returncode)
        helper = SCRIPTS / "resolve_task_names.sh"
        text = helper.read_text(encoding="utf-8")
        self.assertTrue(text.startswith("#!/bin/bash\nset -e\n"))
        self.assertTrue(helper.stat().st_mode & 0o111)
        runtime = SCRIPTS / "resolve_turn_runtime.py"
        self.assertTrue(runtime.read_text(encoding="utf-8").startswith("#!/usr/bin/env python3\n"))
        self.assertTrue(runtime.stat().st_mode & 0o111)
        result = subprocess.run([str(runtime), "--help"], capture_output=True, text=True)
        self.assertEqual(0, result.returncode, result.stderr)
        self.assertIn("capture", result.stdout)
        self.assertIn("render", result.stdout)
        presentation = SCRIPTS / "timing_presentation.py"
        self.assertTrue(presentation.read_text(encoding="utf-8").startswith("#!/usr/bin/env python3\n"))
        self.assertTrue(presentation.stat().st_mode & 0o111)
        presentation_help = subprocess.run([str(presentation), "--help"], capture_output=True, text=True)
        self.assertEqual(0, presentation_help.returncode, presentation_help.stderr)
        self.assertIn("--input", presentation_help.stdout)
        validator = SCRIPTS / "validate_timing_analysis.py"
        self.assertTrue(validator.read_text(encoding="utf-8").startswith("#!/usr/bin/env python3\n"))
        self.assertTrue(validator.stat().st_mode & 0o111)
        validation_help = subprocess.run([str(validator), "--help"], capture_output=True, text=True)
        self.assertEqual(0, validation_help.returncode, validation_help.stderr)
        self.assertIn("--observed-mode", validation_help.stdout)
        telemetry = SCRIPTS / "retrieve_agento11y_usage.py"
        self.assertTrue(telemetry.read_text(encoding="utf-8").startswith("#!/usr/bin/env python3\n"))
        self.assertTrue(telemetry.stat().st_mode & 0o111)
        self.assertEqual(0, subprocess.run([str(telemetry), "--help"], capture_output=True).returncode)

    def test_active_docs_name_the_bash_resolver(self) -> None:
        for relative in (
            "skills/agent-task/references/initialization.md",
        ):
            with self.subTest(relative=relative):
                text = (ROOT / relative).read_text(encoding="utf-8")
                self.assertIn("resolve_task_names.sh", text)
                self.assertNotIn("resolve_task_names.py", text)


if __name__ == "__main__":
    unittest.main()
