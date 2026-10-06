#!/usr/bin/env python3
"""Default-on completion policy, preservation, and exclusive creation behavior."""

import importlib.util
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
SCRIPT = ROOT / "scripts/resolve_completion_report_config.py"
ASSET = ROOT / "assets/completion-report.md"
TRUE = b"# Completion Report\n\nSchema: `agent-task-completion-report/v1`\n\n- **Enabled:** `true`\n"
FALSE = TRUE.replace(b"`true`", b"`false`")


class CompletionReportConfigurationTest(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.config = self.root / "configuration/completion-report.md"

    def module(self):
        self.assertTrue(SCRIPT.is_file(), "the completion policy resolver is missing")
        spec = importlib.util.spec_from_file_location("completion_policy", SCRIPT)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module

    def run_cli(self, *extra):
        self.assertTrue(SCRIPT.is_file(), "the completion policy resolver is missing")
        return subprocess.run(
            [sys.executable, str(SCRIPT), "--config", str(self.config), *extra],
            capture_output=True, text=True,
        )

    def write_config(self, source):
        self.config.parent.mkdir(parents=True, exist_ok=True)
        self.config.write_bytes(source)

    def test_packaged_default_is_enabled_and_schema_is_exact(self):
        self.assertTrue(ASSET.is_file(), "the packaged enabled default is missing")
        self.assertEqual(TRUE, ASSET.read_bytes())

    def test_cli_materializes_enabled_default_with_exact_readback(self):
        result = self.run_cli()
        self.assertEqual(0, result.returncode, result.stderr)
        self.assertEqual({"enabled": True, "path": str(self.config), "materialized": True}, json.loads(result.stdout))
        self.assertEqual(ASSET.read_bytes(), self.config.read_bytes())

    def test_existing_false_and_permissions_are_preserved(self):
        source = FALSE.replace(b"\n", b"\r\n")
        self.write_config(source)
        self.config.chmod(0o640)
        result = self.run_cli()
        self.assertEqual(0, result.returncode, result.stderr)
        self.assertEqual({"enabled": False, "path": str(self.config), "materialized": False}, json.loads(result.stdout))
        self.assertEqual(source, self.config.read_bytes())
        self.assertEqual(0o640, stat.S_IMODE(self.config.stat().st_mode))

    def test_second_resolution_does_not_rematerialize(self):
        first = self.run_cli()
        self.assertEqual(0, first.returncode, first.stderr)
        before = self.config.stat()
        second = self.run_cli()
        self.assertEqual(0, second.returncode, second.stderr)
        self.assertFalse(json.loads(second.stdout)["materialized"])
        self.assertEqual((before.st_ino, before.st_mtime_ns), (self.config.stat().st_ino, self.config.stat().st_mtime_ns))

    def test_legacy_incomplete_file_is_not_filled_from_defaults(self):
        source = b"- **Enabled:** `false`\n"
        self.write_config(source)
        result = self.run_cli()
        self.assertNotEqual(0, result.returncode)
        self.assertIn("configuration", result.stderr.lower())
        self.assertEqual(source, self.config.read_bytes())

    def test_rejects_duplicate_unknown_hidden_or_malformed_metadata(self):
        variants = (
            TRUE + b"- **Enabled:** `false`\n",
            TRUE + b"- **Mode:** `off`\n",
            TRUE.replace(b"/v1", b"/v2"),
            TRUE.replace(b"`true`", b"true"),
            TRUE.replace(b"`true`", b"`TRUE`"),
            TRUE.replace(b"`true`", b"`0`"),
            TRUE.replace(b"# Completion Report", b"# Another Report"),
            b"```md\n" + TRUE + b"```\n",
            b"<!--\n" + TRUE + b"-->\n",
            b"<div>\n" + TRUE + b"</div>\n",
            TRUE.replace(b"- **Enabled:**", b"    - **Enabled:**"),
            TRUE.replace(b"\n", "\u2028".encode("utf-8")),
            TRUE + b"# Extra heading\n",
        )
        for source in variants:
            with self.subTest(source=source):
                self.write_config(source)
                result = self.run_cli()
                self.assertNotEqual(0, result.returncode)
                self.assertEqual(source, self.config.read_bytes())

    def test_invalid_utf8_fails_without_fallback(self):
        self.write_config(b"\xff")
        result = self.run_cli()
        self.assertNotEqual(0, result.returncode)
        self.assertIn("UTF-8", result.stderr)
        self.assertEqual(b"\xff", self.config.read_bytes())

    def test_directory_entry_is_not_replaced(self):
        self.config.mkdir(parents=True)
        sentinel = self.config / "preserved"
        sentinel.write_bytes(b"user data")
        result = self.run_cli()
        self.assertNotEqual(0, result.returncode)
        self.assertIn("regular file", result.stderr)
        self.assertEqual(b"user data", sentinel.read_bytes())

    def test_existing_and_broken_symlinks_are_not_followed(self):
        self.config.parent.mkdir()
        target = self.root / "user-file.md"
        target.write_bytes(FALSE)
        self.config.symlink_to(target)
        result = self.run_cli()
        self.assertNotEqual(0, result.returncode)
        self.assertIn("symlink", result.stderr)
        self.assertEqual(FALSE, target.read_bytes())
        target.unlink()
        result = self.run_cli()
        self.assertNotEqual(0, result.returncode)
        self.assertTrue(self.config.is_symlink())
        self.assertFalse(target.exists())

    def test_invalid_stock_is_rejected_before_creating_any_directory(self):
        resolver = self.module()
        stock = self.root / "invalid-stock.md"
        stock.write_bytes(TRUE + b"unknown metadata\n")
        with self.assertRaises(ValueError):
            resolver.resolve(self.config, stock)
        self.assertFalse(self.config.parent.exists())

    def test_symlink_or_directory_stock_cannot_be_materialized(self):
        resolver = self.module()
        target = self.root / "stock-target.md"
        target.write_bytes(TRUE)
        stock = self.root / "stock.md"
        stock.symlink_to(target)
        with self.assertRaises(ValueError):
            resolver.resolve(self.config, stock)
        stock.unlink()
        stock.mkdir()
        with self.assertRaises(ValueError):
            resolver.resolve(self.config, stock)
        self.assertFalse(self.config.parent.exists())

    def test_existing_policy_does_not_read_or_layer_stock(self):
        resolver = self.module()
        self.write_config(FALSE)
        result = resolver.resolve(self.config, self.root / "absent-stock.md")
        self.assertFalse(result["enabled"])
        self.assertFalse(result["materialized"])
        self.assertEqual(FALSE, self.config.read_bytes())

    def test_unreadable_existing_policy_never_falls_back(self):
        resolver = self.module()
        self.write_config(FALSE)
        with patch.object(resolver, "read_regular", side_effect=PermissionError("cannot read user configuration")) as read:
            with self.assertRaises(PermissionError):
                resolver.resolve(self.config)
        self.assertEqual([self.config], [call.args[0] for call in read.call_args_list])
        self.assertEqual(FALSE, self.config.read_bytes())

    def test_concurrent_false_winner_is_read_without_clobbering(self):
        resolver = self.module()
        real_open = resolver.os.open

        def competing_open(path, flags, *args):
            if flags & os.O_EXCL:
                self.config.write_bytes(FALSE)
                raise FileExistsError("another process created the policy")
            return real_open(path, flags, *args)

        with patch.object(resolver.os, "open", side_effect=competing_open):
            result = resolver.resolve(self.config)
        self.assertFalse(result["enabled"])
        self.assertFalse(result["materialized"])
        self.assertEqual(FALSE, self.config.read_bytes())

    def test_concurrent_invalid_winner_is_not_replaced(self):
        resolver = self.module()
        real_open = resolver.os.open

        def competing_open(path, flags, *args):
            if flags & os.O_EXCL:
                self.config.write_bytes(b"invalid winner\n")
                raise FileExistsError("another process created the policy")
            return real_open(path, flags, *args)

        with patch.object(resolver.os, "open", side_effect=competing_open):
            with self.assertRaises(ValueError):
                resolver.resolve(self.config)
        self.assertEqual(b"invalid winner\n", self.config.read_bytes())

    def test_concurrent_symlink_winner_fails_closed(self):
        resolver = self.module()
        target = self.root / "concurrent-target.md"
        target.write_bytes(FALSE)
        real_open = resolver.os.open

        def competing_open(path, flags, *args):
            if flags & os.O_EXCL:
                self.config.symlink_to(target)
                raise FileExistsError("another process created the policy")
            return real_open(path, flags, *args)

        with patch.object(resolver.os, "open", side_effect=competing_open):
            with self.assertRaises(ValueError):
                resolver.resolve(self.config)
        self.assertEqual(FALSE, target.read_bytes())
        self.assertTrue(self.config.is_symlink())

    def test_readback_mismatch_fails_without_repairing_concurrent_change(self):
        resolver = self.module()
        real_read = resolver.read_regular

        def competing_read(path):
            if path == self.config and path.exists():
                path.write_bytes(FALSE)
            return real_read(path)

        with patch.object(resolver, "read_regular", side_effect=competing_read):
            with self.assertRaisesRegex(ValueError, "read-back"):
                resolver.resolve(self.config)
        self.assertEqual(FALSE, self.config.read_bytes())

    def test_default_location_is_the_persistent_user_policy(self):
        resolver = self.module()
        self.assertEqual(Path.home() / ".config/agent-task/completion-report.md", resolver.DEFAULT_CONFIG)

    def test_cli_does_not_offer_implicit_configuration_edits(self):
        result = self.run_cli("--enabled", "false")
        self.assertEqual(2, result.returncode)
        self.assertFalse(self.config.exists())


if __name__ == "__main__":
    unittest.main()
