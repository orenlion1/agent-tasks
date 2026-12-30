"""Init fills a TASK from repository settings before the editor opens."""

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILLS = ROOT / "plugin" / "skills"
PLACEHOLDER = "<GitHub or Bitbucket repository URL or file URI>"


class InitTaskPreparationTests(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.repository = Path(temporary.name)
        subprocess.run(["git", "init", "-q", str(self.repository)], check=True)
        (self.repository / ".gitignore").write_text(".env\n.settings\n", encoding="utf-8")
        self.task = self.repository / "TASK.md"
        self.template = SKILLS / "agent-task" / "assets" / "TASK.md"
        self.task.write_text(self.template.read_text(encoding="utf-8"), encoding="utf-8")

    def prepare(self, settings: str) -> dict:
        store = self.repository / ".settings"
        store.write_text(settings, encoding="utf-8")
        store.chmod(0o600)
        # Run the packaged layout: the receiving repository has no config-manager.json.
        result = subprocess.run(
            [sys.executable, "-B", str(SKILLS / "agent-task/../config-manager/scripts/profile_env.py"),
             "--repository-root", str(self.repository), "--template", str(self.template),
             "prepare-task", "--task", str(self.task)],
            capture_output=True, text=True, check=False)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(store.read_text(encoding="utf-8"), settings)
        return json.loads(result.stdout)

    def test_valid_settings_load_and_a_bad_line_is_only_reported(self) -> None:
        result = self.prepare("SETTINGS__DEFAULT__DOCUMENT_STORAGE='file:///srv/docs'\n"
                              "SETTINGS__DEFAULT__BROKEN\n")
        self.assertIn("- Document storage: `file:///srv/docs`", self.task.read_text(encoding="utf-8"))
        self.assertEqual([item["line"] for item in result["warnings"]], [2])

    def test_a_value_already_in_the_task_wins(self) -> None:
        body = self.task.read_text(encoding="utf-8")
        self.assertIn(PLACEHOLDER, body)
        body = body.replace(PLACEHOLDER, "file:///srv/mine")
        self.task.write_text(body, encoding="utf-8")
        self.prepare("SETTINGS__DEFAULT__DOCUMENT_STORAGE='file:///srv/docs'\n")
        self.assertEqual(self.task.read_text(encoding="utf-8"), body)

    def test_init_prepares_the_task_before_opening_the_editor(self) -> None:
        text = (SKILLS / "agent-task/references/initialization.md").read_text(encoding="utf-8")
        flat = " ".join(text.split())
        self.assertLess(flat.index("Automatic TASK loading"), flat.index("Delegate opening the draft"))
        self.assertIn("`assets/TASK.md` as `--template`", flat)
        self.assertIn("Skip it when re-initializing on drift", flat)
        # Config Manager owns the procedure; init only points at a section that must exist.
        owner = SKILLS / "config-manager/references/split-settings.md"
        self.assertIn("\n## Automatic TASK loading\n", owner.read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
