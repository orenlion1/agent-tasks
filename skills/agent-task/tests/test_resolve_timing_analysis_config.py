#!/usr/bin/env python3
"""Runtime configuration preserves user policy and selects local timing work."""

import importlib.util
from contextlib import contextmanager
import json
import os
from pathlib import Path
import stat
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts/resolve_timing_analysis_config.py"
STOCK = ROOT / "assets/timing-analysis.md"
FIELDS = {
    "gantt": "End-to-end Gantt timeline",
    "sequence": "Evidence-driven sequence",
    "copilot_latency": "Copilot Request-to-Review Latency",
    "review_feedback": "Review Feedback Loop",
    "timing_totals": "Timing Totals",
    "per_mode_usage": "Per-Mode Model Usage",
    "invocation_charts": "Skill Invocation Charts",
    **{f"R{number}": f"R{number}" for number in range(1, 11)},
}
DEFAULTS = {key: key in {"gantt", "sequence"} for key in FIELDS}
PREFIX = "# Timing Analysis\n\nSchema: `agent-task-timing-analysis/v1`\n\n"


def source(enabled=True, legacy=None, views=None):
    text = PREFIX + f"- **Enabled:** `{str(enabled).lower()}`\n"
    if legacy is not None:
        text += f"- **AgentO11y Enabled:** `{str(legacy).lower()}`\n"
    for key, value in (views or {}).items():
        text += f"- **{FIELDS[key]} Enabled:** `{str(value).lower()}`\n"
    return text.encode()


def module():
    spec = importlib.util.spec_from_file_location("timing_configuration", SCRIPT)
    result = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(result)
    return result


@contextmanager
def temporary_directory():
    # Resolve macOS system aliases; deliberate symlink fixtures remain unnormalized.
    with tempfile.TemporaryDirectory() as directory:
        yield Path(directory).resolve()


class TimingConfigurationResolverTest(unittest.TestCase):
    def test_stock_explicitly_selects_only_the_two_retained_views(self):
        self.assertEqual(source(views=DEFAULTS), STOCK.read_bytes())

    def test_legacy_enabled_and_dependency_values_remain_independent(self):
        config = module()
        for enabled in (False, True):
            for legacy in (None, False, True):
                with self.subTest(enabled=enabled, legacy=legacy):
                    parsed = config.parse(source(enabled, legacy))
                    self.assertIs(parsed["enabled"], enabled)
                    self.assertIs(parsed["legacy_agento11y_enabled"], legacy)
                    self.assertEqual(parsed["configured_views"], {})
                    self.assertEqual(parsed["views"], DEFAULTS)
                    self.assertEqual(parsed["effective_views"],
                                     {key: enabled and value for key, value in DEFAULTS.items()})
                    self.assertFalse(parsed["telemetry_required"])
                    self.assertEqual(parsed["usage_source"], "local")

    def test_explicit_view_disables_and_other_selections_are_resolved(self):
        parsed = module().parse(source(views={"gantt": False, "copilot_latency": True}))
        self.assertFalse(parsed["effective_views"]["gantt"])
        self.assertTrue(parsed["effective_views"]["sequence"])
        self.assertTrue(parsed["effective_views"]["copilot_latency"])
        self.assertEqual(parsed["configured_views"], {"gantt": False, "copilot_latency": True})

    def test_all_selected_views_disabled_prevents_usage_collection(self):
        parsed = module().parse(source(views={"gantt": False, "sequence": False}))
        self.assertFalse(any(parsed["effective_views"].values()))
        self.assertFalse(parsed["collect_usage"])
        self.assertFalse(module().parse(source(False))["collect_usage"])
        self.assertTrue(module().parse(source())["collect_usage"])

    def test_invalid_or_hidden_configuration_is_rejected_without_defaults(self):
        config = module()
        invalid = (
            b"\xff", b"", source().replace(b"/v1", b"/v2"),
            source().replace(b"# Timing Analysis", b"# Other"),
            source().replace(b"`true`", b"true"),
            source().replace(b"`true`", b"`True`"),
            source().replace(b"`true`", b"`1`"),
            source() + b"- **Enabled:** `true`\n",
            source() + b"- **AgentO11y Enabled:** `false`\n" * 2,
            source() + b"- **Mystery Enabled:** `false`\n",
            source() + b"<!-- - **Evidence-driven sequence Enabled:** `false` -->\n",
            source() + b"```\n- **Evidence-driven sequence Enabled:** `false`\n```\n",
            source() + b"## Other\n",
            source() + b"- **R1 Enabled:** `false`\n" * 2,
            source().replace(b"- **Enabled:** `true`\n", b""),
            PREFIX.encode() + b"- **R1 Enabled:** `false`\n- **Enabled:** `true`\n",
        )
        for candidate in invalid:
            with self.subTest(candidate=candidate[:80]), self.assertRaises(ValueError):
                config.parse(candidate)

    def test_configuration_reads_are_bounded(self):
        config = module()
        with temporary_directory() as directory:
            destination = directory / "timing-analysis.md"
            destination.write_bytes(source() + b" " * config.MAX_CONFIG_BYTES)
            for operation in (lambda: config.resolve(destination),
                              lambda: config.apply_two_view_selection(destination)):
                with self.assertRaises(ValueError):
                    operation()
            self.assertGreater(destination.stat().st_size, config.MAX_CONFIG_BYTES)

    def test_symlink_parent_is_rejected_for_read_materialize_and_update(self):
        config = module()
        with temporary_directory() as directory:
            folder = directory / "real"
            folder.mkdir()
            target = folder / "timing-analysis.md"
            target.write_bytes(source())
            link = directory / "linked"
            link.symlink_to(folder, target_is_directory=True)
            for destination in (link / target.name, link / "absent.md"):
                for operation in (lambda: config.resolve(destination),
                                  lambda: config.resolve(destination, materialize=True),
                                  lambda: config.apply_two_view_selection(destination)):
                    with self.subTest(path=destination.name), self.assertRaises(ValueError):
                        operation()
            self.assertEqual(target.read_bytes(), source())
            self.assertFalse((folder / "absent.md").exists())

    def test_changed_inode_between_lstat_and_open_fails_closed(self):
        config = module()
        original_open = os.open
        with temporary_directory() as directory:
            destination = directory / "timing-analysis.md"
            destination.write_bytes(source())

            def race(path, flags, *args, **kwargs):
                if Path(path) == destination and not flags & os.O_CREAT:
                    winner = directory / "winner.md"
                    winner.write_bytes(source())
                    os.replace(winner, destination)
                return original_open(path, flags, *args, **kwargs)

            with patch.object(config.os, "open", side_effect=race), self.assertRaises(ValueError):
                config.resolve(destination)

    def test_absent_read_only_resolution_creates_nothing(self):
        config = module()
        with temporary_directory() as directory:
            destination = Path(directory) / "missing/timing-analysis.md"
            result = config.resolve(destination)
            self.assertEqual(result["source"], "stock")
            self.assertFalse(result["materialized"])
            self.assertFalse(destination.parent.exists())
            self.assertEqual(result["views"], DEFAULTS)

    def test_read_only_and_materialization_never_change_existing_legacy_bytes(self):
        config = module()
        with temporary_directory() as directory:
            destination = Path(directory) / "timing-analysis.md"
            original = source(False, True).replace(b"\n", b"\r\n") + b"\r\n"
            destination.write_bytes(original)
            destination.chmod(0o640)
            for materialize in (False, True):
                result = config.resolve(destination, materialize=materialize)
                self.assertFalse(result["enabled"])
                self.assertFalse(result["materialized"])
                self.assertEqual(result["source"], "persistent")
                self.assertEqual(destination.read_bytes(), original)
                self.assertEqual(stat.S_IMODE(destination.stat().st_mode), 0o640)

    def test_exclusive_materialization_copies_stock_and_reads_back(self):
        config = module()
        with temporary_directory() as directory:
            destination = Path(directory) / "new/timing-analysis.md"
            result = config.resolve(destination, materialize=True)
            self.assertTrue(result["materialized"])
            self.assertEqual(result["source"], "persistent")
            self.assertEqual(destination.read_bytes(), STOCK.read_bytes())
            self.assertEqual(stat.S_IMODE(destination.stat().st_mode), 0o600)
            self.assertFalse(config.resolve(destination, materialize=True)["materialized"])

    def test_invalid_stock_is_rejected_before_directory_creation(self):
        config = module()
        with temporary_directory() as directory:
            stock = Path(directory) / "invalid.md"
            stock.write_bytes(source(False, views=DEFAULTS))
            destination = Path(directory) / "absent/timing-analysis.md"
            for materialize in (False, True):
                with self.assertRaises(ValueError):
                    config.resolve(destination, stock=stock, materialize=materialize)
                self.assertFalse(destination.parent.exists())

    def test_existing_invalid_file_never_falls_back_or_changes(self):
        config = module()
        with temporary_directory() as directory:
            destination = Path(directory) / "timing-analysis.md"
            destination.write_bytes(b"invalid")
            for operation in (lambda: config.resolve(destination),
                              lambda: config.resolve(destination, materialize=True),
                              lambda: config.apply_two_view_selection(destination)):
                with self.assertRaises(ValueError):
                    operation()
                self.assertEqual(destination.read_bytes(), b"invalid")

    def test_non_files_and_broken_symlinks_fail_closed(self):
        config = module()
        with temporary_directory() as directory:
            root = Path(directory)
            target = root / "target.md"
            target.write_bytes(source())
            link = root / "link.md"
            link.symlink_to(target)
            broken = root / "broken.md"
            broken.symlink_to(root / "not-there")
            folder = root / "folder"
            folder.mkdir()
            fifo = root / "pipe"
            os.mkfifo(fifo)
            for destination in (link, broken, folder, fifo):
                for operation in (lambda: config.resolve(destination, materialize=True),
                                  lambda: config.apply_two_view_selection(destination)):
                    with self.subTest(path=destination.name), self.assertRaises(ValueError):
                        operation()
            self.assertEqual(target.read_bytes(), source())
            self.assertTrue(broken.is_symlink())

    def test_concurrent_materialization_preserves_and_validates_the_winner(self):
        config = module()
        original_open = os.open
        with temporary_directory() as directory:
            destination = Path(directory) / "timing-analysis.md"
            winner = source(False, False)

            def race(path, flags, *args, **kwargs):
                if Path(path) == destination and flags & os.O_EXCL:
                    destination.write_bytes(winner)
                return original_open(path, flags, *args, **kwargs)

            with patch.object(config.os, "open", side_effect=race):
                result = config.resolve(destination, materialize=True)
            self.assertFalse(result["materialized"])
            self.assertFalse(result["enabled"])
            self.assertEqual(destination.read_bytes(), winner)

    def test_materialization_read_back_mismatch_is_reported(self):
        config = module()
        original_read = config.read_regular
        with temporary_directory() as directory:
            destination = Path(directory) / "timing-analysis.md"

            def changed(path):
                if Path(path) == destination and destination.exists():
                    return source(False, views=DEFAULTS)
                return original_read(path)

            with patch.object(config, "read_regular", side_effect=changed), self.assertRaises(ValueError):
                config.resolve(destination, materialize=True)

    def test_targeted_selection_preserves_legacy_prefix_mode_and_disabled_views(self):
        config = module()
        with temporary_directory() as directory:
            destination = Path(directory) / "timing-analysis.md"
            original = source(False, True, {"gantt": False}).replace(b"\n", b"\r\n") + b"\r\n"
            destination.write_bytes(original)
            destination.chmod(0o640)
            result = config.apply_two_view_selection(destination)
            current = destination.read_bytes()
            self.assertTrue(current.startswith(original))
            self.assertFalse(result["enabled"])
            self.assertTrue(result["legacy_agento11y_enabled"])
            self.assertFalse(result["views"]["gantt"])
            self.assertTrue(result["views"]["sequence"])
            self.assertEqual(set(result["configured_views"]), set(FIELDS))
            self.assertTrue(result["updated"])
            self.assertEqual(stat.S_IMODE(destination.stat().st_mode), 0o640)
            self.assertNotIn(b"\n", current.replace(b"\r\n", b""))
            self.assertFalse(config.apply_two_view_selection(destination)["updated"])
            self.assertEqual(destination.read_bytes(), current)

    def test_targeted_selection_changes_only_other_view_boolean_values(self):
        config = module()
        with temporary_directory() as directory:
            destination = Path(directory) / "timing-analysis.md"
            before = source(True, False, {key: True for key in FIELDS}) + b"\n\n"
            destination.write_bytes(before)
            expected = before
            for key, title in FIELDS.items():
                if key not in {"gantt", "sequence"}:
                    expected = expected.replace(f"- **{title} Enabled:** `true`".encode(),
                                                f"- **{title} Enabled:** `false`".encode())
            result = config.apply_two_view_selection(destination)
            self.assertEqual(destination.read_bytes(), expected)
            self.assertEqual(result["views"], DEFAULTS)
            self.assertFalse(result["legacy_agento11y_enabled"])

    def test_targeted_selection_handles_no_final_newline(self):
        config = module()
        with temporary_directory() as directory:
            destination = Path(directory) / "timing-analysis.md"
            original = source().rstrip(b"\n")
            destination.write_bytes(original)
            result = config.apply_two_view_selection(destination)
            self.assertTrue(destination.read_bytes().startswith(original + b"\n"))
            self.assertEqual(result["views"], DEFAULTS)

    def test_targeted_selection_materializes_stock_if_absent(self):
        config = module()
        with temporary_directory() as directory:
            destination = Path(directory) / "new/timing-analysis.md"
            result = config.apply_two_view_selection(destination)
            self.assertTrue(result["materialized"])
            self.assertFalse(result["updated"])
            self.assertEqual(destination.read_bytes(), STOCK.read_bytes())

    def test_concurrent_edit_aborts_selection_without_replacing_new_bytes(self):
        config = module()
        original_read = config.read_regular
        with temporary_directory() as directory:
            destination = Path(directory) / "timing-analysis.md"
            destination.write_bytes(source())
            winner = source(False)
            reads = 0

            def race(path):
                nonlocal reads
                if Path(path) == destination:
                    reads += 1
                    if reads == 2:
                        destination.write_bytes(winner)
                return original_read(path)

            with patch.object(config, "read_regular", side_effect=race), self.assertRaises(ValueError):
                config.apply_two_view_selection(destination)
            self.assertEqual(destination.read_bytes(), winner)
            self.assertEqual(list(Path(directory).iterdir()), [destination])

    def test_selection_detects_same_bytes_replaced_with_a_new_inode(self):
        config = module()
        original_read = config.read_regular
        with temporary_directory() as directory:
            destination = Path(directory) / "timing-analysis.md"
            original = source()
            destination.write_bytes(original)
            reads = 0

            def race(path):
                nonlocal reads
                if Path(path) == destination:
                    reads += 1
                    if reads == 2:
                        winner = Path(directory) / "winner.md"
                        winner.write_bytes(original)
                        os.replace(winner, destination)
                return original_read(path)

            with patch.object(config, "read_regular", side_effect=race), self.assertRaises(ValueError):
                config.apply_two_view_selection(destination)
            self.assertEqual(destination.read_bytes(), original)

    def test_cli_is_read_only_unless_a_write_mode_is_explicit(self):
        with temporary_directory() as directory:
            destination = Path(directory) / "missing/timing-analysis.md"
            command = [sys.executable, "-B", str(SCRIPT), "--config", str(destination)]
            read = subprocess.run(command, text=True, capture_output=True, check=False)
            self.assertEqual(read.returncode, 0, read.stderr)
            self.assertFalse(destination.parent.exists())
            self.assertFalse(json.loads(read.stdout)["materialized"])
            write = subprocess.run(command + ["--apply-two-view-selection"], text=True,
                                   capture_output=True, check=False)
            self.assertEqual(write.returncode, 0, write.stderr)
            self.assertTrue(destination.is_file())
            self.assertEqual(json.loads(write.stdout)["views"], DEFAULTS)
            conflict = subprocess.run(command + ["--materialize", "--apply-two-view-selection"],
                                      text=True, capture_output=True, check=False)
            self.assertNotEqual(conflict.returncode, 0)

    def test_cli_errors_never_echo_untrusted_configuration_field_names(self):
        with temporary_directory() as directory:
            destination = directory / "timing-analysis.md"
            private_marker = "PRIVATE_FIELD_FIXTURE_81d6"
            original = source() + f"- **{private_marker}:** `true`\n".encode()
            destination.write_bytes(original)
            result = subprocess.run([sys.executable, "-B", str(SCRIPT), "--config", str(destination)],
                                    text=True, capture_output=True, check=False)
            self.assertNotEqual(result.returncode, 0)
            self.assertNotIn(private_marker, result.stdout + result.stderr)
            self.assertEqual(destination.read_bytes(), original)


if __name__ == "__main__":
    unittest.main()
