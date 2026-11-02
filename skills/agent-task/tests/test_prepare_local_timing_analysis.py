#!/usr/bin/env python3
"""Local preparation selects work before touching private timing evidence."""

from contextlib import contextmanager
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import Mock


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts/prepare_local_timing_analysis.py"
CONFIG_PREFIX = "# Timing Analysis\nSchema: `agent-task-timing-analysis/v1`\n"


def module():
    spec = importlib.util.spec_from_file_location("local_timing_preparation", SCRIPT)
    result = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(result)
    return result


@contextmanager
def fixture(task=True, enabled=True, extra=""):
    with tempfile.TemporaryDirectory() as directory:
        root = Path(directory).resolve()
        config = root / "timing-analysis.md"
        config.write_text(CONFIG_PREFIX + f"- **Enabled:** `{str(enabled).lower()}`\n" + extra)
        log = root / "logs/LOG-example.md"
        log.parent.mkdir()
        log.write_text("# Agent Task Turn Log: example\n\nSchema: agent-task-turn-log/v1\n\n## Turn: recorded\n")
        if task:
            artifact = root / "docs/tasks/TASK-example.md"
            artifact.parent.mkdir(parents=True)
            artifact.write_text("# Task Title: Example\n")
        manifest = root / "bindings.json"
        manifest.write_text(json.dumps({"task_artifact": "docs/tasks/TASK-example.md"}))
        yield root, config, log, manifest


class PrepareLocalTimingAnalysisTest(unittest.TestCase):
    def test_disabled_policy_never_opens_missing_inputs_or_calls_loaders(self):
        prep = module()
        with fixture(enabled=False) as (root, config, _, _):
            manifest_loader, log_loader, collector = Mock(), Mock(), Mock()
            result = prep.prepare(root / "absent-repository", "example", config=config,
                                  manifest=root / "absent.json", log=root / "absent.md",
                                  codex_roots=(root / "absent-sources",),
                                  manifest_loader=manifest_loader, log_loader=log_loader,
                                  collector=collector)
            self.assertEqual(result["status"], "skipped")
            self.assertEqual(result["reason"], "timing_analysis_disabled")
            for callback in (manifest_loader, log_loader, collector):
                callback.assert_not_called()

    def test_no_effective_views_skips_every_input_and_callback(self):
        with fixture(extra="- **End-to-end Gantt timeline Enabled:** `false`\n"
                           "- **Evidence-driven sequence Enabled:** `false`\n") as (root, config, _, _):
            loader, collector = Mock(), Mock()
            result = module().prepare(root / "absent", "example", config=config,
                                      manifest_loader=loader, log_loader=loader, collector=collector)
            self.assertEqual(result["reason"], "no_enabled_views")
            self.assertEqual(result["selected_keys"], [])
            loader.assert_not_called()
            collector.assert_not_called()

    def test_bad_settings_fail_before_other_loaders(self):
        with fixture() as (root, config, _, _):
            config.write_text("invalid")
            loader, collector = Mock(), Mock()
            with self.assertRaises(ValueError):
                module().prepare(root, "example", config=config,
                                 manifest_loader=loader, log_loader=loader, collector=collector)
            loader.assert_not_called()
            collector.assert_not_called()

    def test_all_enabled_views_and_verified_identity_pass_through(self):
        with fixture(extra="- **Timing Totals Enabled:** `true`\n"
                           "- **R4 Enabled:** `true`\n") as (root, config, log, manifest):
            result_usage = {"task_usage": {"responses": [{"response_id": "observed"}]}}
            collector = Mock(return_value=result_usage)
            result = module().prepare(root, "example", config=config, log=log,
                                      manifest=manifest, collector=collector,
                                      codex_roots=(root / "codex",), claude_roots=(root / "claude",),
                                      claude_runtime_roots=(root / "runtime",))
            self.assertEqual(result["selected_views"],
                             ["End-to-end Gantt timeline", "Evidence-driven sequence", "Timing Totals"])
            self.assertEqual(result["selected_extra_keys"], ["R4"])
            self.assertEqual(result["selected_keys"], ["gantt", "sequence", "timing_totals", "R4"])
            self.assertEqual(result["usage"], result_usage)
            self.assertEqual(result["status"], "ready")
            collector.assert_called_once()
            args, kwargs = collector.call_args
            self.assertEqual(args[0]["task_artifact"], "docs/tasks/TASK-example.md")
            self.assertEqual(kwargs["task_identity"], {
                "repository_root": str(root), "slug": "example", "artifact": "docs/tasks/TASK-example.md"})
            self.assertEqual(kwargs["task_evidence"], log)
            self.assertEqual(kwargs["codex_roots"], (root / "codex",))
            self.assertEqual(kwargs["claude_roots"], (root / "claude",))
            self.assertEqual(kwargs["claude_runtime_roots"], (root / "runtime",))

    def test_configuration_is_resolved_before_log_and_manifest(self):
        with fixture() as (root, config, log, manifest):
            prep = module()
            calls = []
            def resolver(path, **kwargs):
                calls.append("settings")
                return prep.config_policy.resolve(path, **kwargs)
            def read_log(path):
                calls.append("log")
                return path.read_text()
            def read_manifest(path):
                calls.append("manifest")
                return json.loads(path.read_text())
            collector = Mock(return_value={"task_usage": {"responses": []}})
            prep.prepare(root, "example", config=config, log=log, manifest=manifest,
                         config_resolver=resolver, log_loader=read_log,
                         manifest_loader=read_manifest, collector=collector)
            self.assertEqual(calls, ["settings", "log", "manifest"])

    def test_relative_selected_log_is_anchored_to_the_explicit_repository(self):
        with fixture(task=False) as (root, config, _, _):
            result = module().prepare(root, "example", config=config, log="logs/LOG-example.md")
            self.assertEqual(result["status"], "timing-only")
            self.assertEqual(result["log_artifact"], "logs/LOG-example.md")

    def test_named_log_without_task_retains_timing_only_and_never_collects(self):
        with fixture(task=False) as (root, config, log, _):
            loader, collector = Mock(), Mock()
            result = module().prepare(root, "example", config=config, log=log,
                                      manifest=root / "does-not-exist", manifest_loader=loader,
                                      collector=collector)
            self.assertEqual(result["status"], "timing-only")
            self.assertEqual(result["usage_status"], "unavailable")
            self.assertEqual(result["reason"], "task_artifact_unavailable")
            self.assertIsNone(result["task_artifact"])
            self.assertFalse((root / "docs/tasks/TASK-example.md").exists())
            loader.assert_not_called()
            collector.assert_not_called()

    def test_historical_marked_report_after_header_preserves_raw_log_identity(self):
        with fixture(task=False) as (root, config, log, _):
            log.write_text("# Agent Task Turn Log: example\n\n"
                           "Schema: agent-task-turn-log/v1\n\n"
                           "<!-- agent-task-timing-analysis:start -->\n"
                           "## Timing Analysis\n\nFrozen cutoff: `2026-01-01T00:00:00Z`\n"
                           "<!-- agent-task-timing-analysis:end -->\n\n"
                           "## Turn: recorded\n")
            result = module().prepare(root, "example", config=config, log=log)
            self.assertEqual(result["status"], "timing-only")
            self.assertEqual(result["log_artifact"], "logs/LOG-example.md")
            self.assertEqual(result["reason"], "task_artifact_unavailable")


    def test_missing_manifest_and_empty_attributed_usage_have_precise_reasons(self):
        with fixture() as (root, config, log, manifest):
            prep = module()
            collector = Mock()
            result = prep.prepare(root, "example", config=config, log=log, collector=collector)
            self.assertEqual(result["reason"], "binding_manifest_unavailable")
            collector.assert_not_called()
            collector.return_value = {"task_usage": {"responses": []}, "raw_snapshots": []}
            result = prep.prepare(root, "example", config=config, log=log,
                                  manifest=manifest, collector=collector)
            self.assertEqual(result["reason"], "no_attributed_local_usage")
            self.assertEqual(result["usage"], collector.return_value)

    def test_absent_explicit_root_and_selected_source_keep_supported_timing_views(self):
        with fixture() as (root, config, log, manifest):
            manifest.write_text(json.dumps({
                "schema": "agent-task-local-usage-bindings/v1",
                "task_artifact": "docs/tasks/TASK-example.md",
                "window": {"from": "2026-01-01T00:00:00Z", "to": "2026-01-01T00:01:00Z"},
                "bindings": [{"host": "codex", "thread_id": "fixture-root", "turn_id": "fixture-turn",
                              "proof": {"kind": "task_command", "source_line": 3}}],
                "snapshots": [],
            }))
            empty = root / "empty-sources"
            empty.mkdir()
            for source, reason in ((root / "absent-sources", "source_root_unavailable"),
                                   (empty, "selected_source_unavailable")):
                result = module().prepare(root, "example", config=config, log=log,
                                          manifest=manifest, codex_roots=(source,))
                self.assertEqual(result["status"], "timing-only")
                self.assertEqual(result["usage_status"], "unavailable")
                self.assertEqual(result["reason"], reason)
                self.assertIsNone(result["usage"])
                self.assertEqual(result["selected_views"],
                                 ["End-to-end Gantt timeline", "Evidence-driven sequence"])

    def test_only_exact_source_availability_categories_become_timing_only(self):
        with fixture() as (root, config, log, manifest):
            prep = module()
            for reason in ("source_root_unavailable", "selected_source_unavailable", "source_unavailable"):
                result = prep.prepare(root, "example", config=config, log=log, manifest=manifest,
                                      collector=Mock(side_effect=ValueError(reason)))
                self.assertEqual(result["reason"], reason)
                self.assertIsNone(result["usage"])
            for reason in ("invalid_manifest_schema", "task_artifact_identity_mismatch",
                           "task_binding_not_proven", "conflicting_response_usage",
                           "counter_reset", "raw_snapshot_unavailable", "phase_evidence_unavailable",
                           "source_unavailable PRIVATE_FIXTURE"):
                with self.subTest(reason=reason), self.assertRaises(ValueError):
                    prep.prepare(root, "example", config=config, log=log, manifest=manifest,
                                 collector=Mock(side_effect=ValueError(reason)))

    def test_invalid_log_manifest_and_collector_errors_fail_closed(self):
        with fixture() as (root, config, log, manifest):
            prep = module()
            collector = Mock()
            log.write_text("# Agent Task Turn Log: other\n\nSchema: agent-task-turn-log/v1\n")
            with self.assertRaises(ValueError):
                prep.prepare(root, "example", config=config, log=log, manifest=manifest, collector=collector)
            collector.assert_not_called()
            log.write_text("# Agent Task Turn Log: example\n\nSchema: agent-task-turn-log/v1\n")
            manifest.write_text("invalid JSON")
            with self.assertRaises(ValueError):
                prep.prepare(root, "example", config=config, log=log, manifest=manifest, collector=collector)
            collector.assert_not_called()
            manifest.write_text(json.dumps({"task_artifact": "docs/tasks/TASK-other.md"}))
            with self.assertRaises(ValueError):
                prep.prepare(root, "example", config=config, log=log, manifest=manifest, collector=collector)
            collector.assert_not_called()
            manifest.write_text(json.dumps({"task_artifact": "docs/tasks/TASK-example.md"}))
            collector.side_effect = ValueError("conflicting_response_usage")
            with self.assertRaises(ValueError):
                prep.prepare(root, "example", config=config, log=log, manifest=manifest, collector=collector)

    def test_custom_sibling_task_location_is_verified_without_inventing_a_task(self):
        with fixture(task=False) as (root, config, log, manifest):
            sibling = root.parent / (root.name + "-tasks")
            sibling.mkdir()
            self.addCleanup(sibling.rmdir)
            self.addCleanup(lambda: (sibling / "TASK-example.md").unlink())
            (sibling / "TASK-example.md").write_text("# Task Title: Example\n")
            location = "../" + sibling.name
            (root / "workflow-artifact-naming.json").write_text(json.dumps({
                "schema": "workflow-artifact-naming/v1", "locations": {"TASK": location}}))
            artifact = location + "/TASK-example.md"
            manifest.write_text(json.dumps({"task_artifact": artifact}))
            collector = Mock(return_value={"task_usage": {"responses": [{"response_id": "observed"}]}})
            result = module().prepare(root, "example", config=config, log=log,
                                      manifest=manifest, collector=collector)
            self.assertEqual(result["task_artifact"], artifact)
            self.assertEqual(collector.call_args.kwargs["task_identity"]["artifact"], artifact)

    def test_cli_disabled_missing_inputs_succeeds_and_errors_do_not_emit_private_values(self):
        with fixture(enabled=False) as (root, config, _, _):
            command = [sys.executable, "-B", str(SCRIPT), "--repository-root", str(root / "absent"),
                       "--slug", "example", "--config", str(config),
                       "--manifest", str(root / "PRIVATE_MANIFEST_FIXTURE"),
                       "--codex-root", str(root / "PRIVATE_SOURCE_FIXTURE")]
            result = subprocess.run(command, text=True, capture_output=True, check=False)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(json.loads(result.stdout)["status"], "skipped")
            self.assertNotIn("PRIVATE_MANIFEST_FIXTURE", result.stdout + result.stderr)
            self.assertNotIn("PRIVATE_SOURCE_FIXTURE", result.stdout + result.stderr)
            config.write_text("PRIVATE_CONFIG_FIXTURE")
            result = subprocess.run(command, text=True, capture_output=True, check=False)
            self.assertNotEqual(result.returncode, 0)
            self.assertNotIn("PRIVATE_CONFIG_FIXTURE", result.stdout + result.stderr)

    def test_preparation_source_has_no_telemetry_dependency(self):
        source = SCRIPT.read_text()
        self.assertNotIn("retrieve_agento11y", source)
        self.assertNotIn("gcx", source)
        self.assertNotIn("agento11y", source.lower())


if __name__ == "__main__":
    unittest.main()
