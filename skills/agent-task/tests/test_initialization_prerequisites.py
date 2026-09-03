#!/usr/bin/env python3
"""Contract for concurrent drafting and fail-closed task initialization."""

from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[1]
INITIALIZATION = ROOT / "references" / "initialization.md"
README = ROOT.parent / "README.md"


def normalized(path: Path) -> str:
    return " ".join(path.read_text(encoding="utf-8").split())


class InitializationPrerequisitesTest(unittest.TestCase):
    def test_init_verifies_the_one_jira_surface_later_phases_use(self) -> None:
        initialization = INITIALIZATION.read_text(encoding="utf-8")
        prerequisites = initialization.index("## Atlassian Prerequisites")
        drafting = initialization.index("## Draft the Task")
        self.assertLess(drafting, prerequisites)

        flat = normalized(INITIALIZATION)
        self.assertIn("Verify the one Jira surface that every later phase will use", flat)
        self.assertIn("do not require a surface the host does not configure", flat)
        for required in (
            "getAccessibleAtlassianResources",
            "atlassianUserInfo",
            "acli jira auth status",
            "Record the chosen surface in the task's `Initialization Record`",
        ):
            with self.subTest(required=required):
                self.assertIn(required, flat)
        self.assertIn("require them only when the host or chosen surface depends on them", flat)
        self.assertIn("Rovo Dev is the preferred surface", flat)
        self.assertIn("When the host is Rovo Dev: its `atlassian-native` MCP entry", flat)
        self.assertLess(flat.index("1. When the host is Rovo Dev"), flat.index("2. On any other host"))
        self.assertLess(flat.index("2. On any other host"), flat.index("3. Otherwise: an authenticated `acli jira` client"))
        self.assertIn("`initialize` and `tools/list`", flat)
        self.assertNotIn("install TWG", flat)
        self.assertIn("Stop before resolving task identity when the chosen surface fails", flat)
        self.assertIn("never start an interactive login", flat.lower())

    def test_init_requires_the_agent_skills_platform_before_identity_resolution(self) -> None:
        initialization = INITIALIZATION.read_text(encoding="utf-8")
        platform = initialization.index("## Agent Skills Prerequisites")
        atlassian = initialization.index("## Atlassian Prerequisites")
        drafting = initialization.index("## Draft the Task")
        self.assertLess(drafting, platform)
        self.assertLess(platform, atlassian)

        flat = normalized(INITIALIZATION)
        self.assertIn("using-agent-skills", flat)
        self.assertIn("npx skills list --global --agent", flat)
        self.assertIn("Record the platform source and the version or revision", flat)
        self.assertIn("Do not invoke the router during `init`", flat)
        self.assertIn("Never vendor, copy, or inline a platform skill", flat)
        self.assertIn("excluded, not missing", flat)
        self.assertIn(
            "Stop before resolving task identity when the router is absent", flat
        )
        self.assertIn(
            "npx skills add addyosmani/agent-skills --global --agent <agent> --yes",
            flat,
        )
        self.assertIn("whole catalog", flat)

    def test_re_initialization_rewrites_only_the_drifted_record(self) -> None:
        initialization = INITIALIZATION.read_text(encoding="utf-8")
        self.assertLess(initialization.index("## Create the Task"), initialization.index("## Re-initialize on Drift"))
        self.assertLess(initialization.index("## Re-initialize on Drift"), initialization.index("## Verify"))
        flat = normalized(INITIALIZATION)
        self.assertIn("the only mismatch is the record's platform or Jira-surface value", flat)
        self.assertIn("Any other difference is a conflict: stop and report it", flat)
        self.assertIn("Re-run every Agent Skills and Atlassian preflight", flat)
        self.assertIn("Rewrite only the drifted `Initialization Record` values", flat)
        self.assertIn("Leave every other section byte-identical", flat)
        self.assertIn("Report each rewritten value as `old -> new`", flat)
        self.assertIn("nothing in this branch grants that phase any authority", flat)

    def test_verification_carries_no_operator_cloud_policy(self) -> None:
        verification = normalized(ROOT / "references" / "verification.md")
        for policy in ("OIDC", "AWS", "Region"):
            with self.subTest(policy=policy):
                self.assertNotIn(policy, verification)
        self.assertIn("Operator policy such as a cloud identity mechanism or a region allowlist belongs to the repository", verification)
        self.assertIn("`### Ticket Evidence` section", verification)

    def test_init_opens_the_editor_before_resolving_identity(self) -> None:
        initialization = INITIALIZATION.read_text(encoding="utf-8")
        flat = normalized(INITIALIZATION)
        drafting = initialization.index("## Draft the Task")
        inputs = initialization.index("## Inputs")
        identity = initialization.index("## Resolve Identity")

        self.assertLess(drafting, inputs)
        self.assertLess(inputs, identity)
        self.assertIn("Always open the draft or resumed task", flat)
        self.assertIn("If the editor finishes first, reread the saved file", flat)
        self.assertNotIn("do not open an editor", flat)
        self.assertNotIn("In a non-interactive session", flat)

    def test_editor_work_overlaps_preflight_and_all_work_is_joined(self) -> None:
        initialization = INITIALIZATION.read_text(encoding="utf-8")
        flat = normalized(INITIALIZATION)
        editor = initialization.index("Always open the draft or resumed task")
        platform = initialization.index("## Agent Skills Prerequisites")
        identity = initialization.index("## Resolve Identity")

        self.assertLess(editor, platform)
        self.assertLess(platform, identity)
        self.assertIn("run the Agent Skills and Atlassian preflights concurrently", flat)
        self.assertIn("do not synchronously wait for the editor before starting them", flat)
        self.assertIn("Wait for both the editor and every concurrent preflight to finish", flat)
        self.assertIn("before Resolve Identity", flat)
        self.assertIn("preserve the saved draft and stop before identity resolution", flat)
        self.assertIn("No task-owned background process may survive `init`", flat)

        if README.exists():
            readme = normalized(README)
            self.assertIn("immediately opens `docs/tasks/TASK.md`", readme)
            self.assertIn("runs the Agent Skills and Jira preflights concurrently", readme)
            self.assertIn("waits for both the editor and the checks", readme)

    def test_init_finishes_on_the_feature_branch_ready_for_spec(self) -> None:
        flat = normalized(INITIALIZATION)
        self.assertIn("Replace every remaining template placeholder", flat)
        self.assertIn("Confirm the task checkout is on the resolved feature branch", flat)
        self.assertIn("ready for `spec`", flat)
        self.assertIn("Use $agent-task in spec mode for <task-path>.", flat)

        if README.exists():
            readme = normalized(README)
            self.assertIn("immediately opens `docs/tasks/TASK.md`", readme)
            self.assertIn("establishes the feature checkout", readme)
            self.assertIn("replaces template placeholders", readme)

    def test_init_writes_the_initialization_record_from_read_backs(self) -> None:
        flat = normalized(INITIALIZATION)
        self.assertIn("Fill the template's `Initialization Record` from verified read-backs only", flat)
        self.assertIn("including `Pending init` values", flat)
        self.assertIn("The script only validates and prints; it never writes", flat)

    def test_skills_readme_documents_the_platform_dependency(self) -> None:
        if not README.exists():
            self.skipTest("repository-level skills/README.md is not installed with the skill")
        flat = normalized(README)
        self.assertIn("## Validate Agent Skills Dependencies", flat)
        self.assertIn("npx skills add addyosmani/agent-skills --global --agent", flat)
        self.assertIn("Install the whole catalog, not individual skills", flat)

    def test_readme_documents_the_same_dependency_check(self) -> None:
        if not README.exists():
            self.skipTest("repository-level skills/README.md is not installed with the skill")
        readme = README.read_text(encoding="utf-8")
        self.assertIn("## Validate Atlassian Dependencies", readme)
        self.assertIn("acli jira auth status", readme)
        self.assertIn("atlassian-native", readme)
        self.assertIn("one Jira surface", readme)
        self.assertIn("Rovo Dev is the preferred surface", normalized(README))

    def test_updates_existing_dependencies_but_prompts_for_setup(self) -> None:
        documents = (INITIALIZATION, README) if README.exists() else (INITIALIZATION,)
        for document in documents:
            flat = normalized(document)
            with self.subTest(document=document.name):
                self.assertIn("update an existing dependency", flat)
                self.assertIn("proceed with the update without another prompt", flat)
                self.assertIn("installation or configuration", flat)
                self.assertIn("prompt the user", flat)


if __name__ == "__main__":
    unittest.main()
