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
    "references/workflow-artifact-naming.md",
    "references/analysis-processing.md",
    "references/standalone-timing-analysis.md",
    "references/build-all.md",
    "references/completion-report.md",
    "references/shipping.md",
    "references/skill-invocation-records.md",
    "references/initialization.md",
    "references/planning.md",
    "references/prerequisites.md",
    "references/open-edit-close-execute.md",
    "references/specification.md",
    "references/ticket-statuses.md",
    "references/tickets.md",
    "references/parallel-ticket-orchestration.md",
    "references/timing-analysis.md",
    "references/turn-logging.md",
    "scripts/resolve_task_names.sh",
    "scripts/resolve_artifact_names.py",
    "scripts/resolve_turn_runtime.py",
    "scripts/record_skill_invocations.py",
    "scripts/statusline_runtime_evidence.py",
    "scripts/collect_local_usage.py",
    "scripts/prepare_local_timing_analysis.py",
    "scripts/enrich_timing_sequence.py",
    "scripts/render_invocation_elapsed.py",
    "scripts/retrieve_agento11y_usage.py",
    "scripts/timing_presentation.py",
    "scripts/validate_timing_analysis.py",
    "scripts/validate_completion_report.py",
    "scripts/resolve_completion_report_config.py",
    "scripts/resolve_timing_analysis_config.py",
)
ARTIFACT_RUNTIME_FILES = (
    "LICENSE",
    "SKILL.md",
    "agents/openai.yaml",
    "references/workflow-artifact-naming.md",
    "scripts/resolve_artifact_names.py",
)
INPUT_EDITOR_RUNTIME_FILES = (
    "LICENSE",
    "SKILL.md",
    "agents/openai.yaml",
    "references/open-edit-close-execute.md",
    "references/prerequisites.md",
)
SNAPSHOTS = {
    f"skills/agent-task/{relative}": f"skills/workflow-artifact-naming/{relative}"
    for relative in (
        "references/workflow-artifact-naming.md",
        "scripts/resolve_artifact_names.py",
    )
}
SNAPSHOTS.update({
    f"skills/agent-task/references/{name}": f"skills/open-edit-close-execute/references/{name}"
    for name in ("open-edit-close-execute.md", "prerequisites.md")
})
EXTERNAL_DOCS_RUNTIME_FILES = ("SKILL.md", "references/publication.md", "scripts/external_docs.py")
ALLOWED_FILES = {
    "LICENSE",
    ".claude-plugin/plugin.json",
    ".codex-plugin/plugin.json",
    *(f"skills/agent-task/{path}" for path in RUNTIME_SKILL_FILES),
    *(f"skills/workflow-artifact-naming/{path}" for path in ARTIFACT_RUNTIME_FILES),
    *(f"skills/open-edit-close-execute/{path}" for path in INPUT_EDITOR_RUNTIME_FILES),
    *(f"skills/external-docs/{path}" for path in EXTERNAL_DOCS_RUNTIME_FILES),
}


class PluginDistributionTest(unittest.TestCase):
    def make_sync_fixture(self, root: Path) -> Path:
        for relative in ALLOWED_FILES:
            source = ROOT / SNAPSHOTS.get(relative, relative)
            destination = root / relative
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source, destination)
        script = root / "scripts/sync-plugin-dist.js"
        script.parent.mkdir()
        shutil.copy2(SYNC, script)
        return script

    def run_sync(self, script: Path, *arguments: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            ["node", str(script), *arguments], cwd=script.parent.parent,
            capture_output=True, text=True,
        )

    def test_shared_snapshots_match_canonical_bytes_and_modes(self) -> None:
        for destination, source in SNAPSHOTS.items():
            with self.subTest(path=destination):
                self.assertTrue((ROOT / destination).is_file(), destination)
                self.assertEqual((ROOT / source).read_bytes(), (ROOT / destination).read_bytes())
                self.assertEqual((ROOT / source).stat().st_mode & 0o111,
                                 (ROOT / destination).stat().st_mode & 0o111)

    def test_sync_generates_snapshots_repeatably_without_changing_user_configuration(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            script = self.make_sync_fixture(root)
            config = root / "workflow-artifact-naming.json"
            config.write_bytes(b'{"schema":"workflow-artifact-naming/v1","locations":{"LOG":"../logs","SPEC":"../specs"}}\n')
            unrelated = root / "user-notes.txt"
            unrelated.write_bytes(b"preserve user work\n")
            for relative in SNAPSHOTS:
                (root / relative).unlink()
            for _ in range(2):
                result = self.run_sync(script)
                self.assertEqual(0, result.returncode, result.stderr)
                for destination, source in SNAPSHOTS.items():
                    self.assertTrue((root / destination).is_file(), destination)
                    self.assertEqual((root / source).read_bytes(), (root / destination).read_bytes())
                    self.assertEqual((root / source).stat().st_mode & 0o111,
                                     (root / destination).stat().st_mode & 0o111)
                self.assertEqual(b'{"schema":"workflow-artifact-naming/v1","locations":{"LOG":"../logs","SPEC":"../specs"}}\n', config.read_bytes())
                self.assertEqual(b"preserve user work\n", unrelated.read_bytes())
                checked = self.run_sync(script, "--check")
                self.assertEqual(0, checked.returncode, checked.stderr)

    def test_snapshot_drift_check_rejects_missing_changed_and_mode_drift_without_repair(self) -> None:
        for relative in SNAPSHOTS:
            for mutation in ("missing", "changed", "mode"):
                with self.subTest(path=relative, mutation=mutation), tempfile.TemporaryDirectory() as temporary:
                    root = Path(temporary)
                    script = self.make_sync_fixture(root)
                    synced = self.run_sync(script)
                    self.assertEqual(0, synced.returncode, synced.stderr)
                    snapshot = root / relative
                    if mutation == "missing":
                        snapshot.unlink()
                    elif mutation == "changed":
                        snapshot.write_bytes(snapshot.read_bytes() + b"\nstale snapshot\n")
                    else:
                        snapshot.chmod(snapshot.stat().st_mode ^ stat.S_IXUSR)
                    before = {path.relative_to(root): (path.read_bytes(), path.stat().st_mode & 0o111)
                              for path in root.rglob("*") if path.is_file()}
                    result = self.run_sync(script, "--check")
                    self.assertNotEqual(0, result.returncode, result.stdout)
                    self.assertIn(relative, result.stderr)
                    after = {path.relative_to(root): (path.read_bytes(), path.stat().st_mode & 0o111)
                             for path in root.rglob("*") if path.is_file()}
                    self.assertEqual(before, after)

    def test_agent_task_only_copy_executes_configured_naming_without_sibling_skill(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary) / "repository"
            root.mkdir()
            installed = Path(temporary) / "installed/agent-task"
            shutil.copytree(ROOT / "skills/agent-task", installed,
                            ignore=shutil.ignore_patterns("__pycache__", "tests", "evals"))
            helper = installed / "scripts/resolve_artifact_names.py"
            self.assertTrue(helper.is_file(), "independent agent-task lacks naming helper")
            config = root / "workflow-artifact-naming.json"
            original = b'{"schema":"workflow-artifact-naming/v1","locations":{"LOG":"../logs","SPEC":"../specs"}}\n'
            config.write_bytes(original)
            for artifact_type, expected in (("LOG", "../logs/LOG-scheduled-maintenance.md"),
                                            ("SPEC", "../specs/SPEC-scheduled-maintenance.md")):
                result = subprocess.run([
                    "python3", str(helper), "--title", "Scheduled Maintenance", "--type", artifact_type,
                    "--repository-root", str(root),
                ], cwd=Path(temporary), capture_output=True, text=True)
                self.assertEqual(0, result.returncode, result.stderr)
                self.assertEqual(expected, json.loads(result.stdout)["path"])
                self.assertEqual(original, config.read_bytes())
            self.assertEqual(["workflow-artifact-naming.json"], sorted(path.name for path in root.iterdir()))

    def test_npm_package_contains_all_complete_runtimes_and_excludes_local_settings(self) -> None:
        result = subprocess.run(["npm", "pack", "--dry-run", "--json"], cwd=ROOT,
                                capture_output=True, text=True)
        self.assertEqual(0, result.returncode, result.stderr)
        files = {entry["path"] for entry in json.loads(result.stdout)[0]["files"]}
        for relative in ALLOWED_FILES:
            if relative.startswith("skills/"):
                self.assertIn(relative, files)
        self.assertFalse(any("/tests/" in path or "/evals/" in path for path in files))
        self.assertFalse(any(path.endswith("workflow-artifact-naming.json") for path in files))
        self.assertFalse(any(path.startswith("skills/task-open-edit-close/") for path in files))
        self.assertNotIn("skills/agent-task/references/task-open-edit-close.md", files)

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

    def test_external_docs_copied_reinstall_preserves_managed_mapping(self) -> None:
        from test_external_docs import repository
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary).resolve()
            source = repository(root / "service", "https://github.com/example/service")
            repository(root / "delivery-docs", "https://github.com/example/delivery-docs")
            config = root / "profile/external-docs.json"
            installed = root / "installed/external-docs"
            original = None
            for _ in range(3):
                if installed.exists():
                    shutil.rmtree(installed)
                shutil.copytree(DIST / "skills/external-docs", installed)
                helper = installed / "scripts/external_docs.py"
                result = subprocess.run(["python3", str(helper), "configure",
                    "--repository-root", str(source), "--remote", "delivery-docs",
                    "--config", str(config)], capture_output=True, text=True)
                self.assertEqual(0, result.returncode, result.stdout + result.stderr)
                self.assertTrue(json.loads(result.stdout)["enabled"])
                if original is None:
                    original = (config.read_bytes(), config.stat().st_mtime_ns)
                self.assertEqual(original, (config.read_bytes(), config.stat().st_mtime_ns))
                self.assertTrue((installed / "references/publication.md").is_file())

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
            **{
                f"skills/workflow-artifact-naming/{path}": f"skills/workflow-artifact-naming/{path}"
                for path in ARTIFACT_RUNTIME_FILES
            },
            **{
                f"skills/open-edit-close-execute/{path}": f"skills/open-edit-close-execute/{path}"
                for path in INPUT_EDITOR_RUNTIME_FILES
            },
        }

        pairs.update({f"skills/external-docs/{p}": f"skills/external-docs/{p}" for p in EXTERNAL_DOCS_RUNTIME_FILES})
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
                source = ROOT / SNAPSHOTS.get(relative, relative)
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
