#!/usr/bin/env python3
"""Portable discovery and dependency boundaries for the agent-driven TASK editor skill.

These checks validate the installed contract, not an agent's scheduling behavior.
"""

import json
from pathlib import Path
import re
import shutil
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "skills" / "task-open-edit-close"
RUNTIME_FILES = {
    "SKILL.md",
    "agents/openai.yaml",
    "references/task-open-edit-close.md",
    "references/prerequisites.md",
}
ALIASES = tuple(f"{verb} {target}" for verb in ("open", "edit")
                for target in ("task", "TASK", "TASK.md"))


class TaskOpenEditCloseTest(unittest.TestCase):
    def test_every_alias_is_discoverable_before_loading_the_skill(self) -> None:
        source = (SKILL / "SKILL.md").read_text(encoding="utf-8")
        frontmatter = source.split("---", 2)[1]
        self.assertRegex(frontmatter, r"(?m)^name: task-open-edit-close$")
        description = re.search(r"(?m)^description: (.+)$", frontmatter)
        self.assertIsNotNone(description)
        for alias in ALIASES:
            with self.subTest(alias=alias):
                self.assertRegex(description[1], r"(?<![\w.-])" + re.escape(alias) + r"(?![\w.-])")
        version = json.loads((ROOT / "package.json").read_text())["version"]
        self.assertIn(f'version: "{version}"', frontmatter)

    def test_explicit_and_implicit_invocation_share_one_entrypoint(self) -> None:
        metadata = (SKILL / "agents/openai.yaml").read_text(encoding="utf-8")
        self.assertRegex(metadata, r"(?m)^  allow_implicit_invocation: true$")
        prompt = re.search(r'(?m)^  default_prompt: "(.+)"$', metadata)
        self.assertIsNotNone(prompt)
        self.assertIn("$task-open-edit-close", prompt[1])
        self.assertNotIn("$agent-task ", prompt[1])
        short_description = re.search(r'(?m)^  short_description: "(.+)"$', metadata)
        self.assertIsNotNone(short_description)
        self.assertTrue(25 <= len(short_description[1]) <= 64)

    def test_isolated_copy_has_a_closed_reachable_runtime(self) -> None:
        self.assertTrue(SKILL.is_dir(), "standalone runtime is missing")
        with tempfile.TemporaryDirectory() as temporary:
            copied = Path(temporary) / "unrelated location" / "task-open-edit-close"
            shutil.copytree(SKILL, copied)
            copied = copied.resolve()
            actual = {str(path.relative_to(copied)) for path in copied.rglob("*")
                      if path.is_file()}
            self.assertEqual(RUNTIME_FILES, actual)
            reached = set()
            pending = [copied / "SKILL.md"]
            while pending:
                current = pending.pop()
                if current in reached:
                    continue
                reached.add(current)
                self.assertFalse(current.is_symlink())
                for target in re.findall(r"\[[^\]]*\]\(([^)]+)\)", current.read_text()):
                    self.assertNotIn("://", target, "runtime needs an external reference")
                    linked = (current.parent / target.split("#", 1)[0]).resolve()
                    self.assertTrue(linked.is_relative_to(copied.resolve()), target)
                    self.assertTrue(linked.is_file(), target)
                    if linked.suffix == ".md":
                        pending.append(linked)
            self.assertEqual(
                {"SKILL.md", "references/task-open-edit-close.md", "references/prerequisites.md"},
                {str(path.relative_to(copied)) for path in reached},
            )

    def test_generic_prerequisites_retain_the_existing_v2_procedure(self) -> None:
        canonical = (SKILL / "references/prerequisites.md").read_text(encoding="utf-8")
        existing = (ROOT / "skills/agent-task/references/prerequisites.md").read_text(encoding="utf-8")
        # The extraction may generalize its introduction, but not silently migrate configuration.
        self.assertEqual(existing.split("## Inputs", 1)[1], canonical.split("## Inputs", 1)[1])
        self.assertEqual({"agent-task-prerequisites/v2"}, set(re.findall(
            r"agent-task-prerequisites/v\d+", canonical)))
        # No bundled stock/configuration can pull init's Jira/platform checks into standalone use.
        self.assertFalse((SKILL / "assets").exists())
        for path in (SKILL / "SKILL.md", SKILL / "references/task-open-edit-close.md"):
            self.assertNotIn("~/.config/agent-task/", path.read_text(encoding="utf-8"))

    def test_init_delegates_before_identity_without_owning_editor_selection(self) -> None:
        initialization = (ROOT / "skills/agent-task/references/initialization.md").read_text()
        delegation = initialization.index("[TASK editor contract](task-open-edit-close.md)")
        self.assertLess(delegation, initialization.index("## Optional Intent Interview"))
        self.assertLess(delegation, initialization.index("## Resolve Identity"))
        draft = initialization.split("## Prerequisite Preflight", 1)[0]
        for editor_detail in ("`VISUAL`", "`EDITOR`", "`open -W -t`", "exactly one `--wait`"):
            self.assertNotIn(editor_detail, draft)
        for caller_value in (
            "`~/.config/agent-task/prerequisites.md`",
            "[../assets/prerequisites.md](../assets/prerequisites.md)",
            "**Ready anchor:** `editor-open`",
            "**Required outputs:** `platform-source`, `platform-version`, `ticket-surface`",
            "[timing-analysis.md](timing-analysis.md)",
        ):
            self.assertIn(caller_value, initialization)

    def test_copied_lifecycle_resolves_both_canonical_contract_snapshots(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            copied = Path(temporary) / "agent-task"
            shutil.copytree(ROOT / "skills/agent-task", copied)
            self.assertFalse((copied.parent / "task-open-edit-close").exists())
            for name in ("task-open-edit-close.md", "prerequisites.md"):
                snapshot = copied / "references" / name
                self.assertTrue(snapshot.is_file(), name)
                self.assertEqual((SKILL / "references" / name).read_bytes(), snapshot.read_bytes())


if __name__ == "__main__":
    unittest.main()
