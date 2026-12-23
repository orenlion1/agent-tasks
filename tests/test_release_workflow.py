"""Execute the packed OpenCode release smoke against a real npm install."""

import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import textwrap
import unittest


ROOT = Path(__file__).resolve().parents[1]
WORKFLOW = ROOT / ".github" / "workflows" / "release.yml"
STEP = "Verify packed OpenCode V2 adapter"
VERIFIER = ROOT / "scripts" / "verify-packed-opencode-plugin.mjs"
SKILLS = ("agent-task", "workflow-artifact-naming", "open-edit-close-execute", "doc-storage", "profile-manager")
REGISTRATION = "editor.add({ id: skill.name, ...skill });"


def release_run_block():
    """Extract this step's literal shell block without a YAML dependency."""
    lines = WORKFLOW.read_text(encoding="utf-8").splitlines()
    marker = "      - name: " + STEP
    positions = [index for index, line in enumerate(lines) if line == marker]
    if len(positions) != 1:
        raise ValueError("expected exactly one packed OpenCode release step")
    index = positions[0] + 1
    if lines[index] != "        run: |":
        raise ValueError("packed OpenCode step must use a literal shell run block")
    body = []
    for line in lines[index + 1:]:
        if line.strip() and not line.startswith("          "):
            break
        body.append(line)
    result = textwrap.dedent("\n".join(body)).strip() + "\n"
    if not result.strip():
        raise ValueError("packed OpenCode release step has no shell commands")
    return result


class PackedReleaseWorkflowTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temporary = tempfile.TemporaryDirectory(prefix="agent-tasks-release-")
        cls.addClassCleanup(cls.temporary.cleanup)
        cls.directory = Path(cls.temporary.name)
        cls.version = (ROOT / "VERSION").read_text(encoding="utf-8").strip()
        environment = os.environ.copy()
        environment.update(
            RUNNER_TEMP=str(cls.directory), GITHUB_REF_NAME=cls.version,
            GITHUB_WORKSPACE=str(ROOT),
        )
        # The actual workflow performs the one real pack/install used by all cases.
        cls.workflow_result = subprocess.run(
            ["bash", "--noprofile", "--norc", "-e", "-o", "pipefail", "-c", release_run_block()],
            cwd=ROOT, env=environment, capture_output=True, text=True, timeout=120,
        )
        cls.installed = cls.directory / "opencode-smoke" / "node_modules" / "agent-tasks"

    def test_actual_workflow_verifies_real_packed_opencode_install(self):
        result = self.workflow_result
        self.assertEqual(0, result.returncode, result.stdout + result.stderr)
        self.assertEqual(self.receipt(), json.loads(result.stdout.strip().splitlines()[-1]))

    def receipt(self):
        return {"package": "agent-tasks", "version": self.version, "skills": list(SKILLS)}

    def verify(self, installed):
        return subprocess.run(
            ["node", str(VERIFIER), str(installed)], cwd=ROOT,
            capture_output=True, text=True, timeout=15,
        )

    def test_shared_verifier_accepts_all_real_installed_skills(self):
        result = self.verify(self.installed)
        self.assertEqual(0, result.returncode, result.stdout + result.stderr)
        self.assertEqual(self.receipt(), json.loads(result.stdout))

    def test_verifier_accepts_reverse_registration_order(self):
        with tempfile.TemporaryDirectory(dir=self.directory, prefix="mutated-") as directory:
            installed = Path(directory) / "agent-tasks"
            shutil.copytree(self.installed, installed)
            adapter = installed / "opencode-plugin.mjs"
            source = adapter.read_text(encoding="utf-8")
            loop = "for (const skill of skills) {"
            self.assertEqual(1, source.count(loop))
            adapter.write_text(source.replace(loop, "for (const skill of [...skills].reverse()) {"), encoding="utf-8")
            result = self.verify(installed)
            self.assertEqual(0, result.returncode, result.stdout + result.stderr)
            self.assertEqual(set(SKILLS), set(json.loads(result.stdout)["skills"]))

    def assert_bad_adapter(self, replacement):
        with tempfile.TemporaryDirectory(dir=self.directory, prefix="mutated-") as directory:
            installed = Path(directory) / "agent-tasks"
            shutil.copytree(self.installed, installed)
            adapter = installed / "opencode-plugin.mjs"
            original = adapter.read_text(encoding="utf-8")
            self.assertEqual(1, original.count(REGISTRATION), "registration mutation anchor changed")
            adapter.write_text(original.replace(REGISTRATION, replacement), encoding="utf-8")
            result = self.verify(installed)
            self.assertNotEqual(0, result.returncode, result.stdout)
            self.assertTrue(result.stderr.strip(), "invalid registration needs a failure diagnostic")

    def test_rejects_any_missing_skill_registration(self):
        for name in SKILLS:
            with self.subTest(skill=name):
                self.assert_bad_adapter('if (skill.name !== "' + name + '") ' + REGISTRATION)

    def test_rejects_unknown_skill_id(self):
        self.assert_bad_adapter('editor.add({ ...skill, id: skill.name === "workflow-artifact-naming" '
                                '? "unexpected-skill" : skill.name });')

    def test_rejects_duplicate_skill_id(self):
        cases = {
            "extra registration": REGISTRATION + '\n        if (skill.name === "agent-task") ' + REGISTRATION,
            "two registrations with duplicate IDs": 'editor.add({ ...skill, id: "agent-task" });',
        }
        for condition, replacement in cases.items():
            with self.subTest(condition=condition):
                self.assert_bad_adapter(replacement)

    def test_rejects_wrong_name_for_either_registration(self):
        for name in SKILLS:
            with self.subTest(skill=name):
                self.assert_bad_adapter('editor.add({ id: skill.name, ...skill, name: '
                                        'skill.name === "' + name + '" ? "incorrect-name" : skill.name });')

    def test_rejects_wrong_description_for_either_registration(self):
        for name in SKILLS:
            with self.subTest(skill=name):
                self.assert_bad_adapter('editor.add({ id: skill.name, ...skill, description: '
                                        'skill.name === "' + name + '" ? "incorrect description" : skill.description });')

    def test_rejects_wrong_body_for_either_registration(self):
        for name in SKILLS:
            with self.subTest(skill=name):
                self.assert_bad_adapter('editor.add({ id: skill.name, ...skill, content: '
                                        'skill.name === "' + name + '" ? "# Incorrect body" : skill.content });')

    def test_rejects_wrong_path_for_either_registration(self):
        for name in SKILLS:
            with self.subTest(skill=name):
                self.assert_bad_adapter('editor.add({ id: skill.name, ...skill, path: '
                                        'skill.name === "' + name + '" ? "./SKILL.md" : skill.path });')

    def test_rejects_wrong_plugin_id(self):
        with tempfile.TemporaryDirectory(dir=self.directory, prefix="mutated-") as directory:
            installed = Path(directory) / "agent-tasks"
            shutil.copytree(self.installed, installed)
            adapter = installed / "opencode-plugin.mjs"
            source = adapter.read_text(encoding="utf-8")
            self.assertEqual(1, source.count('id: "agent-tasks"'))
            adapter.write_text(source.replace('id: "agent-tasks"', 'id: "incorrect-plugin"'), encoding="utf-8")
            result = self.verify(installed)
            self.assertNotEqual(0, result.returncode, result.stdout)
            self.assertTrue(result.stderr.strip())

    def test_rejects_installed_version_that_differs_from_checkout(self):
        with tempfile.TemporaryDirectory(dir=self.directory, prefix="mutated-") as directory:
            installed = Path(directory) / "agent-tasks"
            shutil.copytree(self.installed, installed)
            manifest = installed / "package.json"
            package = json.loads(manifest.read_text(encoding="utf-8"))
            package["version"] = self.version + "-incorrect"
            manifest.write_text(json.dumps(package) + "\n", encoding="utf-8")
            result = self.verify(installed)
            self.assertNotEqual(0, result.returncode, result.stdout)
            self.assertTrue(result.stderr.strip())

    def test_rejects_missing_or_invalid_installed_skill_metadata(self):
        for name in SKILLS:
            for corruption in ("missing", "invalid"):
                with self.subTest(skill=name, corruption=corruption):
                    with tempfile.TemporaryDirectory(dir=self.directory, prefix="mutated-") as directory:
                        installed = Path(directory) / "agent-tasks"
                        shutil.copytree(self.installed, installed)
                        skill = installed / "skills" / name / "SKILL.md"
                        if corruption == "missing":
                            skill.unlink()
                        else:
                            skill.write_text("# Missing canonical metadata\n", encoding="utf-8")
                        result = self.verify(installed)
                        self.assertNotEqual(0, result.returncode, result.stdout)
                        self.assertTrue(result.stderr.strip())

    def test_rejects_changed_valid_installed_skill_body_or_metadata(self):
        for name in SKILLS:
            for field in ("body", "description"):
                with self.subTest(skill=name, field=field):
                    with tempfile.TemporaryDirectory(dir=self.directory, prefix="mutated-") as directory:
                        installed = Path(directory) / "agent-tasks"
                        shutil.copytree(self.installed, installed)
                        skill = installed / "skills" / name / "SKILL.md"
                        source = skill.read_text(encoding="utf-8")
                        if field == "body":
                            source += "\nChanged installed body.\n"
                        else:
                            descriptions = [line for line in source.splitlines() if line.startswith("description:")]
                            self.assertEqual(1, len(descriptions))
                            source = source.replace(descriptions[0], "description: Changed installed description")
                        skill.write_text(source, encoding="utf-8")
                        # The real adapter faithfully registers this valid but corrupted source.
                        result = self.verify(installed)
                        self.assertNotEqual(0, result.returncode, result.stdout)
                        self.assertTrue(result.stderr.strip())


if __name__ == "__main__":
    unittest.main()
