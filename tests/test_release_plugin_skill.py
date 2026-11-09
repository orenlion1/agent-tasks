#!/usr/bin/env python3
"""Contracts for the repository-local plugin release skill."""

import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / ".agents" / "skills" / "release-plugin" / "SKILL.md"
BUMPER = SKILL.parent / "scripts" / "bump_version.py"


class ReleasePluginSkillTest(unittest.TestCase):
    def make_release_fixture(self, root: Path, version: str = "1.2.3") -> None:
        (root / ".codex-plugin").mkdir(parents=True)
        (root / ".claude-plugin").mkdir()
        (root / ".agents" / "plugins").mkdir(parents=True)
        (root / "skills" / "agent-task").mkdir(parents=True)
        (root / "plugin" / ".codex-plugin").mkdir(parents=True)
        (root / "plugin" / ".claude-plugin").mkdir(parents=True)
        (root / "plugin" / "skills" / "agent-task").mkdir(parents=True)
        (root / "VERSION").write_text(f"{version}\n", encoding="utf-8")

        for relative in (
            "plugin.json",
            "package.json",
            ".codex-plugin/plugin.json",
            ".claude-plugin/plugin.json",
            "plugin/.codex-plugin/plugin.json",
            "plugin/.claude-plugin/plugin.json",
        ):
            (root / relative).write_text(
                json.dumps({"name": "agent-tasks", "version": version}, indent=2)
                + "\n",
                encoding="utf-8",
            )

        for relative in (
            ".claude-plugin/marketplace.json",
            ".agents/plugins/marketplace.json",
        ):
            (root / relative).write_text(
                json.dumps(
                    {"name": "agent-tasks", "plugins": [{"version": version}]},
                    indent=2,
                )
                + "\n",
                encoding="utf-8",
            )

        skill_text = (
            "---\n"
            "name: agent-task\n"
            "description: Fixture\n"
            "metadata:\n"
            f'  version: "{version}"\n'
            "---\n\n"
            "# Agent Task\n"
        )
        for relative in (
            "skills/agent-task/SKILL.md",
            "plugin/skills/agent-task/SKILL.md",
            "skills/workflow-artifact-naming/SKILL.md",
            "plugin/skills/workflow-artifact-naming/SKILL.md",
            "skills/open-edit-close-execute/SKILL.md",
            "plugin/skills/open-edit-close-execute/SKILL.md",
            "skills/external-docs/SKILL.md",
            "plugin/skills/external-docs/SKILL.md",
        ):
            destination = root / relative
            destination.parent.mkdir(parents=True, exist_ok=True)
            destination.write_text(skill_text.replace("name: agent-task", f"name: {destination.parent.name}"), encoding="utf-8")

    def run_bumper(self, root: Path, *arguments: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            ["python3", str(BUMPER), "--root", str(root), *arguments],
            cwd=ROOT,
            check=False,
            capture_output=True,
            text=True,
        )

    def test_skill_is_repo_local_and_not_part_of_plugin_packages(self) -> None:
        self.assertTrue(SKILL.is_file())
        self.assertFalse((ROOT / "skills" / "release-plugin").exists())

        versioning = (ROOT / "VERSIONING.md").read_text(encoding="utf-8")
        self.assertIn("`release plugin`", versioning)
        self.assertIn("`.agents/skills/release-plugin`", versioning)
        self.assertIn("excluded from the distributed plugin", versioning)

        package_files = json.loads((ROOT / "package.json").read_text())["files"]
        self.assertFalse(any(path.startswith(".agents/") for path in package_files))

        codex_manifest = json.loads(
            (ROOT / ".codex-plugin" / "plugin.json").read_text()
        )
        claude_manifest = json.loads(
            (ROOT / ".claude-plugin" / "plugin.json").read_text()
        )
        self.assertEqual("./skills/", codex_manifest["skills"])
        self.assertEqual("./skills", claude_manifest["skills"])

    def test_skill_routes_release_plugin_and_requires_complete_release_evidence(self) -> None:
        text = SKILL.read_text(encoding="utf-8")
        frontmatter = text.split("---", 2)[1]
        self.assertIn('release plugin', frontmatter.lower())
        for required in (
            "VERSIONING.md",
            "next patch",
            "greatest reachable stable SemVer tag",
            "--match-head-commit",
            "git tag -a",
            "Verify Release",
            "codex plugin marketplace upgrade agent-tasks",
            "claude plugin update agent-tasks@agent-tasks",
            "version read-back",
        ):
            with self.subTest(required=required):
                self.assertIn(required, text)

    def test_skill_requires_a_published_github_release_object(self) -> None:
        text = SKILL.read_text(encoding="utf-8")
        for required in (
            "GitHub Release object",
            "gh release create",
            "--verify-tag",
            "--generate-notes",
            "gh release view",
            "tagName",
            "isDraft",
            "isPrerelease",
            "publishedAt",
        ):
            with self.subTest(required=required):
                self.assertIn(required, text)

    def test_skill_generates_curated_github_release_notes(self) -> None:
        text = " ".join(SKILL.read_text(encoding="utf-8").split())
        for required in (
            "published GitHub Release",
            "PREVIOUS_VERSION",
            "RELEASE_TITLE",
            "RELEASE_COMPARE_URL",
            "gh release create",
            "--verify-tag",
            "--generate-notes",
            "--notes-start-tag",
            "--draft",
            "mktemp",
            "--notes-file",
            "--jq .body",
            "Behavior change",
            "Reliability and platform",
            "Evals and validators",
            "Docs and portability",
            "Full Changelog",
            "tagName == \"$RELEASE_VERSION\"",
            "name == \"$RELEASE_TITLE\"",
            "Full Changelog: $RELEASE_COMPARE_URL",
            "gh release view",
            "isDraft",
            "isPrerelease",
        ):
            with self.subTest(required=required):
                self.assertIn(required, text)
        self.assertIn("only include sections supported by the tag range", text)
        self.assertIn("Do not paste a raw commit log", text)
        self.assertIn("If a release already exists for the target tag, stop", text)
        self.assertNotIn("compare/<previous>...<new>", text)
        self.assertNotIn("Full Changelog: <compare URL>", text)

    def test_bumper_updates_every_canonical_version_source(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            self.make_release_fixture(root)

            result = self.run_bumper(root, "--bump", "patch")

            self.assertEqual(0, result.returncode, result.stderr)
            self.assertIn("1.2.3 -> 1.2.4", result.stdout)
            self.assertEqual("1.2.4", (root / "VERSION").read_text().strip())
            for relative in (
                "plugin.json",
                "package.json",
                ".codex-plugin/plugin.json",
                ".claude-plugin/plugin.json",
                "plugin/.codex-plugin/plugin.json",
                "plugin/.claude-plugin/plugin.json",
            ):
                self.assertEqual(
                    "1.2.4", json.loads((root / relative).read_text())["version"]
                )
            for relative in (
                ".claude-plugin/marketplace.json",
                ".agents/plugins/marketplace.json",
            ):
                self.assertEqual(
                    "1.2.4",
                    json.loads((root / relative).read_text())["plugins"][0]["version"],
                )
            for relative in (
                "skills/agent-task/SKILL.md",
                "plugin/skills/agent-task/SKILL.md",
                "skills/workflow-artifact-naming/SKILL.md",
                "plugin/skills/workflow-artifact-naming/SKILL.md",
                "skills/open-edit-close-execute/SKILL.md",
                "plugin/skills/open-edit-close-execute/SKILL.md",
                "skills/external-docs/SKILL.md",
                "plugin/skills/external-docs/SKILL.md",
            ):
                self.assertIn('version: "1.2.4"', (root / relative).read_text())

    def test_bumper_refuses_new_skill_version_drift_without_writes(self) -> None:
        for relative in ("skills/workflow-artifact-naming/SKILL.md",
                         "plugin/skills/workflow-artifact-naming/SKILL.md",
                         "skills/open-edit-close-execute/SKILL.md",
                         "plugin/skills/open-edit-close-execute/SKILL.md",
                         "skills/external-docs/SKILL.md",
                         "plugin/skills/external-docs/SKILL.md"):
            with self.subTest(path=relative), tempfile.TemporaryDirectory() as temporary:
                root = Path(temporary)
                self.make_release_fixture(root)
                skill = root / relative
                skill.write_text(skill.read_text().replace('version: "1.2.3"', 'version: "9.9.9"'))
                before = {path.relative_to(root): path.read_bytes()
                          for path in root.rglob("*") if path.is_file()}
                result = self.run_bumper(root, "--bump", "patch")
                self.assertNotEqual(0, result.returncode)
                self.assertIn(relative, result.stderr)
                self.assertEqual(before, {path.relative_to(root): path.read_bytes()
                                          for path in root.rglob("*") if path.is_file()})

    def test_release_bump_keeps_complete_runtime_distribution_synchronized(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            for relative in (
                "VERSION", "LICENSE", "plugin.json", "package.json",
                ".codex-plugin/plugin.json", ".claude-plugin/plugin.json",
                ".claude-plugin/marketplace.json", ".agents/plugins/marketplace.json",
                "scripts/sync-plugin-dist.js", "scripts/validate-versions.js",
            ):
                destination = root / relative
                destination.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(ROOT / relative, destination)
            shutil.copytree(ROOT / "skills", root / "skills",
                            ignore=shutil.ignore_patterns("__pycache__", "tests", "evals"))
            config = root / "workflow-artifact-naming.json"
            original = b'{"schema":"workflow-artifact-naming/v1","locations":{"LOG":"../logs","SPEC":"../specs"}}\n'
            config.write_bytes(original)
            synced = subprocess.run(["node", "scripts/sync-plugin-dist.js"], cwd=root,
                                    capture_output=True, text=True)
            self.assertEqual(0, synced.returncode, synced.stderr)
            result = self.run_bumper(root, "--bump", "patch")
            self.assertEqual(0, result.returncode, result.stderr)
            for script in ("scripts/validate-versions.js", "scripts/sync-plugin-dist.js"):
                arguments = ["--check"] if "sync-plugin" in script else []
                checked = subprocess.run(["node", script, *arguments], cwd=root,
                                         capture_output=True, text=True)
                self.assertEqual(0, checked.returncode, checked.stderr)
            self.assertEqual(original, config.read_bytes())

    def test_bumper_check_defaults_to_next_patch_without_writing(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            self.make_release_fixture(root)
            before = {
                path.relative_to(root): path.read_bytes()
                for path in root.rglob("*")
                if path.is_file()
            }

            result = self.run_bumper(root, "--check")

            self.assertEqual(0, result.returncode, result.stderr)
            self.assertIn("1.2.3 -> 1.2.4", result.stdout)
            after = {
                path.relative_to(root): path.read_bytes()
                for path in root.rglob("*")
                if path.is_file()
            }
            self.assertEqual(before, after)

    def test_bumper_fails_without_writing_when_versions_have_drifted(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            self.make_release_fixture(root)
            manifest = root / "plugin.json"
            manifest.write_text(
                json.dumps({"name": "agent-tasks", "version": "9.9.9"}, indent=2)
                + "\n",
                encoding="utf-8",
            )
            before = {
                path.relative_to(root): path.read_bytes()
                for path in root.rglob("*")
                if path.is_file()
            }

            result = self.run_bumper(root, "--bump", "patch")

            self.assertNotEqual(0, result.returncode)
            self.assertIn("version drift", result.stderr.lower())
            after = {
                path.relative_to(root): path.read_bytes()
                for path in root.rglob("*")
                if path.is_file()
            }
            self.assertEqual(before, after)


if __name__ == "__main__":
    unittest.main()
