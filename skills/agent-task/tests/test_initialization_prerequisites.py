#!/usr/bin/env python3
"""Contract for concurrent drafting and fail-closed task initialization."""

from pathlib import Path
import re
import unittest


ROOT = Path(__file__).resolve().parents[1]
INITIALIZATION = ROOT / "references" / "initialization.md"
PREREQUISITES = ROOT / "references" / "prerequisites.md"
STOCK_PREREQUISITES = ROOT / "assets" / "prerequisites.md"
README = ROOT.parent / "README.md"


def normalized(path: Path) -> str:
    return " ".join(path.read_text(encoding="utf-8").split())


class InitializationPrerequisitesTest(unittest.TestCase):
    def test_new_task_interview_is_exact_case_insensitive_and_routed_before_identity(self) -> None:
        text = INITIALIZATION.read_text(encoding="utf-8")
        flat = normalized(INITIALIZATION)

        self.assertIn("## Optional Intent Interview", text)
        self.assertIn("Trim surrounding whitespace", flat)
        self.assertIn("compare the complete response case-insensitively", flat)
        for affirmative in ("`yes`", "`proceed`", "`interview me`"):
            with self.subTest(affirmative=affirmative):
                self.assertIn(affirmative, flat)
        self.assertIn("Do not use substring or fuzzy matching", flat)
        self.assertIn("invoke `using-agent-skills`", flat)
        self.assertIn("route to `interview-me`", flat)
        self.assertLess(
            text.index("Wait for both the editor and every concurrent preflight to finish"),
            text.index("## Optional Intent Interview"),
        )
        self.assertLess(
            text.index("## Optional Intent Interview"), text.index("## Resolve Identity")
        )

    def test_interview_merge_is_additive_atomic_and_excluded_from_reinitialization(self) -> None:
        text = INITIALIZATION.read_text(encoding="utf-8")
        flat = normalized(INITIALIZATION)

        for field in (
            "Outcome",
            "User",
            "Why now",
            "Success",
            "Constraint",
            "Out of scope",
        ):
            with self.subTest(field=field):
                self.assertIn(field, flat)
        self.assertIn("`### Confirmed Intent`", flat)
        self.assertIn("Preserve the original `## Problem` content byte-for-byte", flat)
        self.assertIn("new, non-duplicate acceptance-test checklist items", flat)
        self.assertIn("Never leave a partially merged interview result", flat)
        self.assertIn("stop before Resolve Identity", flat)
        self.assertIn("Every other value", flat)

        reinitialization = text.split("## Re-initialize on Drift", 1)[1].split(
            "## Verify", 1
        )[0]
        self.assertIn("Never evaluate or invoke the optional intent interview", reinitialization)
        self.assertIn("Problem or Acceptance Tests", reinitialization)

    def test_init_calls_generic_prerequisites_with_one_runtime_config(self) -> None:
        initialization = INITIALIZATION.read_text(encoding="utf-8")
        flat = normalized(INITIALIZATION)

        self.assertIn("## Prerequisite Preflight", initialization)
        self.assertIn("[prerequisites.md](prerequisites.md)", initialization)
        self.assertIn("`~/.config/agent-task/prerequisites.md`", flat)
        self.assertIn("[../assets/prerequisites.md](../assets/prerequisites.md)", flat)
        self.assertIn("**Ready anchor:** `editor-open`", flat)
        self.assertIn(
            "**Required outputs:** `platform-source`, `platform-version`, `ticket-surface`",
            flat,
        )
        self.assertNotIn(
            "**Required outputs:** `platform-source`, `platform-version`, `jira-surface`",
            flat,
        )
        self.assertIn("the only prerequisite source to execute", flat)
        self.assertNotIn("## Agent Skills Prerequisites", initialization)
        self.assertNotIn("## Atlassian Prerequisites", initialization)
        for embedded_detail in (
            "getAccessibleAtlassianResources",
            "atlassianUserInfo",
            "acli jira auth status",
            "npx skills list --global --agent",
        ):
            with self.subTest(embedded_detail=embedded_detail):
                self.assertNotIn(embedded_detail, flat)

    def test_init_verifies_the_one_jira_surface_later_phases_use(self) -> None:
        flat = normalized(STOCK_PREREQUISITES)
        self.assertIn("Verify the one Jira surface that every later phase will use", flat)
        self.assertIn("do not require a surface the host does not configure", flat)
        for required in (
            "getAccessibleAtlassianResources",
            "atlassianUserInfo",
            "acli jira auth status",
            "Record the chosen surface as `Ticket surface` in the task's `Initialization Record`",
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
        self.assertIn("never start an interactive login", normalized(PREREQUISITES).lower())

    def test_init_requires_the_agent_skills_platform_before_identity_resolution(self) -> None:
        initialization = INITIALIZATION.read_text(encoding="utf-8")
        prerequisite_preflight = initialization.index("## Prerequisite Preflight")
        drafting = initialization.index("## Draft the Task")
        inputs = initialization.index("## Inputs")
        self.assertLess(drafting, prerequisite_preflight)
        self.assertLess(prerequisite_preflight, inputs)

        stock = normalized(STOCK_PREREQUISITES)
        self.assertIn("using-agent-skills", stock)
        self.assertIn("npx skills list --global --agent", stock)
        self.assertIn("Record the platform source and the version or revision", stock)
        self.assertIn(
            "Do not invoke the router during prerequisite execution",
            normalized(INITIALIZATION),
        )
        self.assertIn("Never vendor, copy, or inline a platform skill", stock)
        self.assertIn("excluded, not missing", stock)
        self.assertIn(
            "Stop before resolving task identity when the router is absent", stock
        )
        self.assertIn(
            "npx skills add addyosmani/agent-skills --global --agent <agent> --yes",
            stock,
        )
        self.assertIn("whole catalog", stock)

    def test_stock_prerequisites_use_the_same_schema_as_customized_config(self) -> None:
        text = STOCK_PREREQUISITES.read_text(encoding="utf-8")
        flat = normalized(STOCK_PREREQUISITES)
        ids = re.findall(r"^## Prerequisite: `([a-z0-9-]+)`$", text, re.MULTILINE)

        self.assertEqual(len(ids), len(set(ids)))
        self.assertTrue(
            {"agent-skills-platform", "jira-surface"}.issubset(ids),
            ids,
        )
        self.assertGreaterEqual(text.count("- **After:** `editor-open`"), 2)
        self.assertIn("Schema: `agent-task-prerequisites/v2`", flat)
        self.assertNotIn("Layer:", text)
        self.assertNotIn("**Operation:**", text)

        blocks = re.split(r"^## Prerequisite: `([a-z0-9-]+)`$", text, flags=re.MULTILINE)[1:]
        blocks_by_id = dict(zip(blocks[0::2], blocks[1::2]))
        jira_surface = " ".join(blocks_by_id["jira-surface"].split())
        self.assertIn("- **Provides:** `ticket-surface`", jira_surface)
        self.assertNotIn("- **Provides:** `jira-surface`", jira_surface)
        for prerequisite_id, body in zip(blocks[0::2], blocks[1::2]):
            with self.subTest(prerequisite_id=prerequisite_id):
                self.assertIn("- **After:**", body)
                self.assertIn("- **Provides:**", body)
                self.assertIn("- **Applies when:**", body)

    def test_stock_prerequisites_require_codegraph_before_repository_inspection(self) -> None:
        text = STOCK_PREREQUISITES.read_text(encoding="utf-8")
        ids = re.findall(r"^## Prerequisite: `([a-z0-9-]+)`$", text, re.MULTILINE)
        parts = re.split(r"^## Prerequisite: `([a-z0-9-]+)`$", text, flags=re.MULTILINE)[1:]
        blocks = dict(zip(parts[0::2], parts[1::2]))
        codegraph = " ".join(blocks["codegraph"].split())
        providers = [
            provider.strip(" `")
            for values in re.findall(r"^- \*\*Provides:\*\* (.+)$", text, re.MULTILINE)
            for provider in values.split(",")
        ]

        self.assertEqual(1, ids.count("codegraph"))
        self.assertEqual(len(providers), len(set(providers)))
        for required in (
            "- **After:** `editor-open`",
            "- **Provides:** `codegraph-ready`",
            "- **Applies when:** Every host.",
            "Before inspecting a codebase or repository, run `codegraph init` at its root",
            "Resolve the repository root before running the command",
            "https://github.com/colbymchenry/codegraph",
            "released version at user scope",
            "verify the installed version",
            "rerun `codegraph init`",
            "report the exact blocker",
            "Never fall back to grep/find or direct reads",
            "`codegraph_explore` when available",
            '`codegraph explore "<question or symbols>"`',
            "current line-numbered source",
            "dynamic dispatch",
            "load deferred symbols by name",
            "Treat generated `.codegraph` data as task-created local state",
            "do not stage it unless the repository intentionally tracks it",
            "recoverably clean or locally exclude it",
        ):
            with self.subTest(required=required):
                self.assertIn(required, codegraph)

    def test_stock_prerequisites_prepare_playwright_for_frontend_changes(self) -> None:
        text = STOCK_PREREQUISITES.read_text(encoding="utf-8")
        ids = re.findall(r"^## Prerequisite: `([a-z0-9-]+)`$", text, re.MULTILINE)
        parts = re.split(
            r"^## Prerequisite: `([a-z0-9-]+)`$", text, flags=re.MULTILINE
        )[1:]
        blocks = dict(zip(parts[0::2], parts[1::2]))
        playwright = " ".join(blocks.get("playwright", "").split())

        self.assertEqual(1, ids.count("playwright"))
        for required in (
            "- **After:** `editor-open`",
            "- **Provides:** `playwright-ready`",
            "- **Applies when:** The task changes a browser frontend application or package.",
            "project's declared package manager",
            "declared Playwright test dependency",
            "declared browser projects",
            "operating-system dependencies",
            "`npx playwright --version`",
            "`npx playwright install --with-deps`",
            "`npx playwright install --list`",
            "https://playwright.dev/docs/intro",
            "https://playwright.dev/docs/browsers",
            "https://playwright.dev/docs/ci",
            "fail closed before implementation",
            "credentials, billing, `sudo`, or other system-wide authority",
        ):
            with self.subTest(required=required):
                self.assertIn(required, playwright)

        self.assertNotIn("playwright", normalized(PREREQUISITES).lower())
        readme = normalized(README).lower()
        self.assertIn("## validate playwright readiness", readme)
        self.assertIn("existing persistent prerequisite configurations", readme)
        self.assertIn("do not receive this stock block automatically", readme)

    def test_stock_prerequisites_require_live_chrome_devtools_mcp_readiness(self) -> None:
        text = STOCK_PREREQUISITES.read_text(encoding="utf-8")
        ids = re.findall(r"^## Prerequisite: `([a-z0-9-]+)`$", text, re.MULTILINE)
        parts = re.split(
            r"^## Prerequisite: `([a-z0-9-]+)`$", text, flags=re.MULTILINE
        )[1:]
        blocks = dict(zip(parts[0::2], parts[1::2]))
        chrome_devtools = " ".join(blocks.get("chrome-devtools-mcp", "").split())

        self.assertEqual(1, ids.count("chrome-devtools-mcp"))
        for required in (
            "- **After:** `editor-open`",
            "- **Provides:** `chrome-devtools-mcp-ready`",
            "- **Applies when:** The task requires live browser inspection or browser-based verification.",
            "https://github.com/ChromeDevTools/chrome-devtools-mcp",
            "Node.js LTS",
            "current published package engine range",
            "`node --version`",
            "`npm --version`",
            "Google Chrome or Chrome for Testing",
            "current stable version or newer",
            "`npx -y chrome-devtools-mcp@latest`",
            "`npm view chrome-devtools-mcp version`",
            "update an existing server through its documented npm source",
            "current host's enabled `chrome-devtools` MCP entry",
            "identify every missing requirement",
            "https://nodejs.org/en/download",
            "https://www.google.com/chrome/",
            "current host's exact setup command or configuration",
            "restart or refresh the host",
            "rerun this prerequisite",
            "`initialize` and `tools/list`",
            "`list_pages`, `take_snapshot`, `take_screenshot`, `list_console_messages`, `list_network_requests`, and `performance_start_trace`",
            "`list_pages`",
            "Configuration presence, process startup, and tool discovery are not live-browser evidence",
            "Join or terminate every process started by the preflight",
            "fail closed before the lifecycle continues",
            "credentials, billing, `sudo`, system-wide state, legal consent, or other external authority",
        ):
            with self.subTest(required=required):
                self.assertIn(required, chrome_devtools)

        self.assertNotIn("chrome-devtools-mcp", normalized(PREREQUISITES))

    def test_generic_execution_has_no_stock_prerequisite_special_cases(self) -> None:
        text = PREREQUISITES.read_text(encoding="utf-8")
        flat = normalized(PREREQUISITES)

        for special_case in (
            "agent-skills-platform",
            "jira-surface",
            "Jira",
            "Atlassian",
            "acli",
            "Layer:",
            "Operation",
            "bundled",
            "replace",
        ):
            with self.subTest(special_case=special_case):
                self.assertNotIn(special_case, text)
        self.assertIn("Treat every configured prerequisite block identically", flat)
        self.assertIn("never retain or infer stock provenance", flat)

    def test_missing_configuration_is_seeded_once_without_overwrite(self) -> None:
        flat = normalized(PREREQUISITES)

        self.assertIn("When no filesystem entry exists at `Configuration`", flat)
        self.assertIn("exclusive no-clobber create", flat)
        self.assertIn("copy `Stock` byte-for-byte", flat)
        self.assertIn("When any filesystem entry already exists at `Configuration`", flat)
        self.assertIn("never overwrite, merge, reset, or refresh it", flat)
        self.assertIn("Installation, update, and reinstall never write `Configuration`", flat)
        self.assertIn("execute only `Configuration`", flat)

    def test_generic_authority_invariants_apply_to_every_block(self) -> None:
        flat = normalized(PREREQUISITES)

        self.assertIn("update an existing dependency", flat)
        self.assertIn("proceed with the update without another prompt", flat)
        self.assertIn("installation or configuration", flat)
        self.assertIn("prompt the user", flat)
        self.assertIn("never start an interactive login", flat.lower())
        self.assertIn("cannot grant or widen authority", flat)

    def test_configuration_order_is_deterministic_without_layers(self) -> None:
        flat = normalized(PREREQUISITES)

        self.assertIn("configuration file order", flat)
        self.assertIn("run concurrently", flat)
        self.assertIn("depends on a non-applicable block", flat)

    def test_schema_rejects_ambiguous_composition(self) -> None:
        flat = normalized(PREREQUISITES)

        self.assertIn(
            "exactly one `After`, `Provides`, and `Applies when` field",
            flat,
        )
        self.assertIn("lowercase kebab-case", flat)
        self.assertIn("each provided value has exactly one provider", flat)
        self.assertIn("every required output has one applicable provider", flat.lower())
        self.assertIn(
            "No other top-level metadata or block metadata field is valid",
            flat,
        )
        self.assertIn("Fail closed before running any prerequisite", flat)
        self.assertIn("invalid identifier", flat)

    def test_re_initialization_rewrites_only_the_drifted_record(self) -> None:
        initialization = INITIALIZATION.read_text(encoding="utf-8")
        self.assertLess(initialization.index("## Create the Task"), initialization.index("## Re-initialize on Drift"))
        self.assertLess(initialization.index("## Re-initialize on Drift"), initialization.index("## Verify"))
        flat = normalized(INITIALIZATION)
        self.assertIn("the only mismatch is the record's platform or ticket-surface value", flat)
        self.assertIn(
            "replace only the legacy `Jira surface` field with `Ticket surface`",
            flat,
        )
        self.assertIn("Any other difference is a conflict: stop and report it", flat)
        self.assertIn("Re-run every configured prerequisite preflight", flat)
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

    def test_init_reuses_the_current_vscode_window_and_retains_generic_fallback(self) -> None:
        flat = normalized(INITIALIZATION)

        self.assertIn('`code --reuse-window --wait "<file>"`', flat)
        self.assertIn("exactly one `--reuse-window` and one `--wait`", flat)
        self.assertNotIn("`--new-window`", flat)
        self.assertIn("For every other configured editor", flat)
        self.assertIn("use the selected command as the waiting editor", flat)
        self.assertIn("`open -W -t` on macOS or the equivalent", flat)

    def test_editor_work_overlaps_preflight_and_all_work_is_joined(self) -> None:
        initialization = INITIALIZATION.read_text(encoding="utf-8")
        flat = normalized(INITIALIZATION)
        editor = initialization.index("Always open the draft or resumed task")
        prerequisite_preflight = initialization.index("## Prerequisite Preflight")
        identity = initialization.index("## Resolve Identity")

        self.assertLess(editor, prerequisite_preflight)
        self.assertLess(prerequisite_preflight, identity)
        self.assertIn("run eligible prerequisite blocks concurrently", flat)
        self.assertIn("do not synchronously wait for the editor before starting them", flat)
        self.assertIn("Wait for both the editor and every concurrent preflight to finish", flat)
        self.assertIn("before Resolve Identity", flat)
        self.assertIn("preserve the saved draft and stop before identity resolution", flat)
        self.assertIn("No task-owned background process may survive `init`", flat)

        if README.exists():
            readme = normalized(README)
            self.assertIn("immediately opens `docs/tasks/TASK.md`", readme)
            self.assertIn("runs the configured Agent Skills and Jira preflights concurrently", readme)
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

    def test_skills_readme_documents_prerequisite_configuration_and_persistence(self) -> None:
        if not README.exists():
            self.skipTest("repository-level skills/README.md is not installed with the skill")
        text = normalized(README)
        self.assertIn("`~/.config/agent-task/prerequisites.md`", text)
        self.assertIn("stock configuration", text)
        self.assertIn("stable prerequisite ID", text)
        self.assertIn("survives a reinstall", text)
        self.assertIn("never overwritten", text)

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
        documents = (PREREQUISITES, README) if README.exists() else (PREREQUISITES,)
        for document in documents:
            flat = normalized(document)
            with self.subTest(document=document.name):
                self.assertIn("update an existing dependency", flat)
                self.assertIn("proceed with the update without another prompt", flat)
                self.assertIn("installation or configuration", flat)
                self.assertIn("prompt the user", flat)


if __name__ == "__main__":
    unittest.main()
