#!/usr/bin/env python3
"""Contract for the minimal native plugin distribution tree."""

import json
import os
from pathlib import Path
import shutil
import stat
import subprocess
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
DIST = ROOT / "plugin"
SYNC = ROOT / "scripts" / "sync-plugin-dist.js"
VERIFY = ROOT / "scripts" / "verify-plugin-tree.js"
RUNTIME_SKILL_FILES = (
    "SKILL.md",
    "agents/openai.yaml",
    "assets/TASK.md",
    "assets/prerequisites.md",
    "assets/ticket-statuses.md",
    "assets/timing-analysis.md",
    "assets/completion-report.md",
    "references/artifacts.md",
    "references/analysis-processing.md",
    "references/standalone-timing-analysis.md",
    "references/build-all.md",
    "references/completion-report.md",
    "references/shipping.md",
    "references/initialization.md",
    "references/planning.md",
    "references/prerequisites.md",
    "references/specification.md",
    "references/ticket-statuses.md",
    "references/tickets.md",
    "references/parallel-ticket-orchestration.md",
    "references/timing-analysis.md",
    "references/turn-logging.md",
    "scripts/resolve_task_names.sh",
    "scripts/resolve_turn_runtime.py",
    "scripts/render_invocation_elapsed.py",
    "scripts/retrieve_agento11y_usage.py",
    "scripts/timing_presentation.py",
    "scripts/validate_timing_analysis.py",
    "scripts/validate_completion_report.py",
    "scripts/resolve_completion_report_config.py",
)
ALLOWED_FILES = {
    "LICENSE",
    ".claude-plugin/plugin.json",
    ".codex-plugin/plugin.json",
    *(f"skills/agent-task/{path}" for path in RUNTIME_SKILL_FILES),
}


class PluginDistributionTest(unittest.TestCase):
    def test_distributed_runtime_helper_captures_originating_metadata(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            source = Path(temporary) / "session.jsonl"
            snapshot = Path(temporary) / "capture.json"
            source.write_text(
                json.dumps({"type": "session_meta", "payload": {"id": "session-a"}}) + "\n"
                + json.dumps({"type": "turn_context", "payload": {
                    "turn_id": "turn-a", "model": "gpt-6-sol", "effort": "high"}}) + "\n"
            )
            result = subprocess.run([
                str(DIST / "skills/agent-task/scripts/resolve_turn_runtime.py"), "capture",
                "--host", "codex", "--session-id", "session-a", "--turn-id", "turn-a",
                "--source", str(source), "--snapshot", str(snapshot),
            ], capture_output=True, text=True)
            self.assertEqual(0, result.returncode, result.stderr)
            captured = json.loads(snapshot.read_text())
            self.assertEqual("gpt-6-sol", captured["model"])
            self.assertEqual("high", captured["reasoning_effort"])

    def test_distribution_is_the_exact_allowed_file_set(self) -> None:
        actual = {
            path.relative_to(DIST).as_posix()
            for path in DIST.rglob("*")
            if path.is_file()
        }

        self.assertEqual(ALLOWED_FILES, actual)

    def test_distribution_files_match_canonical_sources(self) -> None:
        pairs = {
            "LICENSE": "LICENSE",
            ".claude-plugin/plugin.json": ".claude-plugin/plugin.json",
            ".codex-plugin/plugin.json": ".codex-plugin/plugin.json",
            **{
                f"skills/agent-task/{path}": f"skills/agent-task/{path}"
                for path in RUNTIME_SKILL_FILES
            },
        }

        for destination, source in pairs.items():
            with self.subTest(path=destination):
                self.assertEqual(
                    (ROOT / source).read_bytes(),
                    (DIST / destination).read_bytes(),
                )
                self.assertEqual(
                    (ROOT / source).stat().st_mode & 0o111,
                    (DIST / destination).stat().st_mode & 0o111,
                )

    def test_marketplaces_resolve_the_distribution_subtree(self) -> None:
        codex = json.loads(
            (ROOT / ".agents/plugins/marketplace.json").read_text()
        )["plugins"][0]["source"]
        claude = json.loads(
            (ROOT / ".claude-plugin/marketplace.json").read_text()
        )["plugins"][0]["source"]

        self.assertEqual({"source": "local", "path": "./plugin"}, codex)
        self.assertEqual("./plugin", claude)

    def test_distribution_check_is_clean(self) -> None:
        result = subprocess.run(
            ["node", str(SYNC), "--check"],
            cwd=ROOT,
            check=False,
            capture_output=True,
            text=True,
        )

        self.assertEqual(0, result.returncode, result.stdout + result.stderr)
        for clean_category in (
            "missing=0",
            "unexpected=0",
            "changed=0",
            "mode-drifted=0",
        ):
            with self.subTest(category=clean_category):
                self.assertIn(clean_category, result.stdout)

    def test_distribution_check_uses_canonical_failure_labels(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            source_root = Path(temporary) / "source"
            installed = Path(temporary) / "installed"
            for relative in ALLOWED_FILES:
                source = ROOT / relative
                source_copy = source_root / relative
                installed_copy = installed / relative
                source_copy.parent.mkdir(parents=True, exist_ok=True)
                installed_copy.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(source, source_copy)
                shutil.copy2(source, installed_copy)

            drifted = installed / "skills/agent-task/SKILL.md"
            drifted.chmod(drifted.stat().st_mode | stat.S_IXUSR)
            result = subprocess.run(
                [
                    "node",
                    "-e",
                    "const { check } = require(process.argv[1]);\n"
                    "process.exit(check({ sourceRoot: process.argv[2], "
                    "distributionRoot: process.argv[3] }));",
                    os.fspath(SYNC),
                    os.fspath(source_root),
                    os.fspath(installed),
                ],
                cwd=ROOT,
                check=False,
                capture_output=True,
                text=True,
            )

            self.assertNotEqual(0, result.returncode)
            self.assertIn(
                "mode-drifted: skills/agent-task/SKILL.md",
                result.stderr,
            )

    def test_installed_tree_verifier_rejects_stale_files(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            installed = Path(temporary) / "installed"
            shutil.copytree(DIST, installed)

            clean = subprocess.run(
                ["node", str(VERIFY), str(DIST), str(installed)],
                cwd=ROOT,
                check=False,
                capture_output=True,
                text=True,
            )
            (installed / "stale-from-prior-install.txt").write_text("stale\n")
            stale = subprocess.run(
                ["node", str(VERIFY), str(DIST), str(installed)],
                cwd=ROOT,
                check=False,
                capture_output=True,
                text=True,
            )

            self.assertEqual(0, clean.returncode, clean.stdout + clean.stderr)
            self.assertNotEqual(0, stale.returncode)
            self.assertIn("unexpected: stale-from-prior-install.txt", stale.stderr)


if __name__ == "__main__":
    unittest.main()
