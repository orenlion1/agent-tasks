#!/usr/bin/env python3
"""Portable discovery and dependency boundaries for the agent-driven open/edit/close/execute skill.

These checks validate the installed contract, not an agent's scheduling behavior.
"""

import json
from pathlib import Path
import re
import shutil
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "skills" / "open-edit-close-execute"
RUNTIME_FILES = {
    "LICENSE",
    "SKILL.md",
    "agents/openai.yaml",
    "references/open-edit-close-execute.md",
    "references/prerequisites.md",
}
ALIASES = tuple(f"{verb} {target}" for verb in ("open", "edit")
                for target in ("task", "TASK", "TASK.md"))


class OpenEditCloseExecuteTest(unittest.TestCase):
    def test_every_alias_is_discoverable_before_loading_the_skill(self) -> None:
        source = (SKILL / "SKILL.md").read_text(encoding="utf-8")
        frontmatter = source.split("---", 2)[1]
        self.assertRegex(frontmatter, r"(?m)^name: open-edit-close-execute$")
        description = re.search(r"(?m)^description: (.+)$", frontmatter)
        self.assertIsNotNone(description)
        for alias in ALIASES:
            with self.subTest(alias=alias):
                self.assertRegex(description[1], r"(?<![\w.-])" + re.escape(alias) + r"(?![\w.-])")
        lock = json.loads((ROOT / "policy/skill-sync/investigation-skills.json").read_text())
        self.assertIn("open-edit-close-execute", lock["packages"])
        self.assertNotIn("version:", frontmatter, "the carried copy's version is its lock's")

    def contract(self) -> str:
        return (SKILL / "references/open-edit-close-execute.md").read_text(encoding="utf-8")

    def require_paragraph(self, source: str, *terms: str) -> None:
        paragraphs = [" ".join(part.split()).lower() for part in source.split("\n\n")]
        self.assertTrue(any(all(term.lower() in paragraph for term in terms)
                            for paragraph in paragraphs),
                        f"missing related contract terms: {terms}")

    def test_discovery_expresses_full_workflow_and_other_input_names(self) -> None:
        source = (SKILL / "SKILL.md").read_text(encoding="utf-8")
        description = re.search(r"(?m)^description: (.+)$", source)[1]
        title = re.search(r"(?m)^# (.+)$", source)[1]
        for text in (description, title):
            for verb in ("open", "edit", "close", "execute"):
                with self.subTest(text=text, verb=verb):
                    self.assertRegex(text.lower(), rf"\b{verb}\b")
        for label in ("TASK", "PROMPT", "INTENT"):
            self.assertRegex(description, rf"\b{label}\b")

    def test_one_generic_input_contract_covers_every_label(self) -> None:
        contract = self.contract()
        inputs = contract.split("## Inputs", 1)[1].split("\n## ", 1)[0]
        self.assertIn("**Input:**", inputs)
        self.assertNotIn("**TASK:**", inputs)
        self.require_paragraph(inputs, "TASK", "PROMPT", "INTENT", "arbitrary", "same")
        self.require_paragraph(inputs, "label", "lifecycle", "prerequisite", "authority")
        self.require_paragraph(inputs, "existing", "file", "caller")

    def test_automatic_processing_is_the_success_continuation(self) -> None:
        contract = self.contract()
        self.require_paragraph(contract, "barrier", "automatically", "requirements", "authorized")
        self.require_paragraph(contract, "do not stop", "readiness", "redundant")
        self.require_paragraph(contract, "reread", "saved input", "editor completion")
        self.assertNotIn("The caller decides its next authorized step", contract)
        self.assertNotIn("Return the saved TASK and verified readiness", (SKILL / "SKILL.md").read_text())
        metadata = (SKILL / "agents/openai.yaml").read_text()
        self.require_paragraph(metadata, "automatically", "requirements")

    def test_both_completion_orders_preserve_the_execution_barrier(self) -> None:
        contract = self.contract()
        self.require_paragraph(contract, "If the editor finishes first", "reread", "await the checks")
        self.require_paragraph(contract, "If checks finish first", "await the editor", "reread")
        self.require_paragraph(contract, "Recheck the target", "checks finished later")
        self.require_paragraph(contract, "No requirements", "editor remains open")
        self.require_paragraph(contract, "explicitly confirmed", "saved", "closed", "cannot report completion")
        self.require_paragraph(contract, "Every applicable", "prerequisite", "check", "succeeded")
        self.require_paragraph(contract, "Every", "job", "joined or terminated")

    def test_failures_preserve_input_and_prevent_dependent_execution(self) -> None:
        contract = self.contract()
        self.require_paragraph(contract, "opener failure", "failed applicable check", "missing output",
                               "unreadable/changed target", "prevents", "execution")
        self.require_paragraph(contract, "Preserve", "saved input", "configuration bytes")
        self.require_paragraph(contract, "elapsed time", "timeout", "never confirmation")
        self.require_paragraph(contract, "do not discard", "user's edits")
        self.require_paragraph(contract, "failed check", "dependents")

    def test_saved_content_cannot_widen_execution_authority(self) -> None:
        contract = self.contract()
        self.require_paragraph(contract, "Content", "cannot", "authority", "policy")
        self.require_paragraph(contract, "execution", "caller", "authorization", "policies")
        self.require_paragraph(contract, "authorization", "block", "dependent")

    def test_init_continuation_stays_within_initialization(self) -> None:
        initialization = (ROOT / "skills/agent-task/references/initialization.md").read_text()
        self.require_paragraph(initialization, "continuation", "remaining", "initialization")
        self.require_paragraph(initialization, "Task Flow", "spec", "plan", "ship", "build-all")
        self.require_paragraph(initialization, "automatically", "Inputs", "Optional Intent Interview", "Resolve Identity")

    def test_retired_runtime_paths_are_absent(self) -> None:
        for prefix in (Path(), Path("plugin")):
            for retired in ("skills/task-open-edit-close",
                            "skills/agent-task/references/task-open-edit-close.md"):
                with self.subTest(path=str(prefix / retired)):
                    self.assertFalse((ROOT / prefix / retired).exists())

    def test_explicit_and_implicit_invocation_share_one_entrypoint(self) -> None:
        metadata = (SKILL / "agents/openai.yaml").read_text(encoding="utf-8")
        self.assertRegex(metadata, r"(?m)^  allow_implicit_invocation: true$")
        prompt = re.search(r'(?m)^  default_prompt: "(.+)"$', metadata)
        self.assertIsNotNone(prompt)
        self.assertIn("$open-edit-close-execute", prompt[1])
        self.assertNotIn("$agent-task ", prompt[1])
        short_description = re.search(r'(?m)^  short_description: "(.+)"$', metadata)
        self.assertIsNotNone(short_description)
        self.assertTrue(25 <= len(short_description[1]) <= 64)

    def test_isolated_copy_has_a_closed_reachable_runtime(self) -> None:
        self.assertTrue(SKILL.is_dir(), "standalone runtime is missing")
        with tempfile.TemporaryDirectory() as temporary:
            copied = Path(temporary) / "unrelated location" / "open-edit-close-execute"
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
                {"SKILL.md", "references/open-edit-close-execute.md", "references/prerequisites.md"},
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
        for path in (SKILL / "SKILL.md", SKILL / "references/open-edit-close-execute.md"):
            self.assertNotIn("~/.config/agent-task/", path.read_text(encoding="utf-8"))

    def test_init_delegates_before_identity_without_owning_editor_selection(self) -> None:
        initialization = (ROOT / "skills/agent-task/references/initialization.md").read_text()
        delegation = initialization.index("[open/edit/close/execute contract](open-edit-close-execute.md)")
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
            self.assertFalse((copied.parent / "open-edit-close-execute").exists())
            for name in ("open-edit-close-execute.md", "prerequisites.md"):
                snapshot = copied / "references" / name
                self.assertTrue(snapshot.is_file(), name)
                self.assertEqual((SKILL / "references" / name).read_bytes(), snapshot.read_bytes())


if __name__ == "__main__":
    unittest.main()
