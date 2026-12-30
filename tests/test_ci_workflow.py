#!/usr/bin/env python3
"""Contract for the repository's merge-blocking test workflow."""

import json
from pathlib import Path
import re
import subprocess
import unittest


ROOT = Path(__file__).resolve().parents[1]
WORKFLOW = ROOT / ".github" / "workflows" / "tests.yml"
RELEASE_WORKFLOW = ROOT / ".github" / "workflows" / "release.yml"
PULL_REQUEST_TEMPLATE = ROOT / ".github" / "pull_request_template.md"


def minimum_job() -> str:
    text = WORKFLOW.read_text(encoding="utf-8")
    return text.split("\n  minimum:\n", 1)[1].split("\n  tests:\n", 1)[0]


def minimum_python() -> str:
    return re.search(r"python-version: *'([^']+)'", minimum_job()).group(1)


class CiWorkflowTest(unittest.TestCase):
    def assert_locked_tools(self, text: str) -> None:
        self.assertIn('npm ci --prefix "$RUNNER_TEMP/ci-tools"', text)
        self.assertNotIn("npx ", text)
        self.assertNotIn("npm install --global", text)

    def test_ci_tools_are_exactly_pinned_and_integrity_locked(self) -> None:
        tools = ROOT / ".github" / "ci-tools"
        manifest = json.loads((tools / "package.json").read_text(encoding="utf-8"))
        dependencies = manifest["dependencies"]
        packages = json.loads((tools / "package-lock.json").read_text(encoding="utf-8"))["packages"]
        self.assertEqual({"@anthropic-ai/claude-code", "@openai/codex", "skills", "tar"}, set(dependencies))
        # An exact override would stop Dependabot from updating tar, so it follows the dependency.
        self.assertEqual({"tar": "$tar"}, manifest["overrides"])
        self.assertEqual(dependencies, packages[""]["dependencies"])
        for name, version in dependencies.items():
            self.assertRegex(version, r"^\d+\.\d+\.\d+$")
            self.assertEqual(version, packages[f"node_modules/{name}"]["version"])
        for name, package in packages.items():
            if name:
                with self.subTest(package=name):
                    # Registry URLs are omitted: the integrity hash is what binds the contents.
                    self.assertNotIn("resolved", package)
                    self.assertRegex(package["integrity"], r"^sha512-")

    def test_quality_gate_covers_every_skill_without_secrets_or_model_runs(self) -> None:
        text = (ROOT / ".github/workflows/skill-quality-gate.yml").read_text(encoding="utf-8")
        self.assertIn("name: Skill Quality Gate", text)
        self.assertIn("scripts/run-skill-quality-gate.sh", text)
        self.assertIn("contents: read", text)
        self.assertNotIn("secrets.", text)
        self.assertNotIn("--execute-behavioral", text)

    def test_both_suites_run_for_pull_requests_and_main_pushes(self) -> None:
        text = WORKFLOW.read_text(encoding="utf-8")
        self.assertIn("pull_request:", text)
        self.assertIn("push:", text)
        self.assertIn("main", text)
        self.assertNotIn("paths:", text)
        self.assertNotIn("paths-ignore:", text)
        self.assertIn('python3 -m unittest discover -s tests -p "test_*.py"', text)
        self.assertIn(
            'python3 -m unittest discover -s skills/agent-task/tests -p "test_*.py"',
            text,
        )
        self.assertIn("node scripts/validate-versions.js", text)
        self.assertIn("node --test scripts/validate-versions-test.js", text)
        self.assertIn("node --test tests/test_opencode_plugin.mjs", text)
        self.assertIn("npm pack --dry-run", text)

    def test_pull_request_workflow_verifies_pristine_native_reinstalls(self) -> None:
        text = WORKFLOW.read_text(encoding="utf-8")
        flattened = " ".join(text.split())

        self.assert_locked_tools(text)
        self.assertIn("codex plugin add agent-tasks@agent-tasks", text)
        self.assertIn("codex plugin remove agent-tasks@agent-tasks", text)
        self.assertIn("claude plugin install agent-tasks@agent-tasks", text)
        self.assertIn("claude plugin uninstall agent-tasks@agent-tasks", text)
        self.assertGreaterEqual(flattened.count("stale-from-prior-install.txt"), 2)
        self.assertGreaterEqual(text.count("node scripts/verify-plugin-tree.js"), 4)

    def test_tag_workflow_validates_and_installs_the_exact_release(self) -> None:
        text = RELEASE_WORKFLOW.read_text(encoding="utf-8")
        flattened = " ".join(text.split())

        self.assertIn("tags:", text)
        self.assertIn('node scripts/validate-versions.js --tag "$GITHUB_REF_NAME"', text)
        self.assertIn('orenlion1/agent-tasks@${GITHUB_REF_NAME}', text)
        self.assertIn("--skill agent-task --global --agent codex --yes --copy", flattened)
        self.assertIn('$HOME/.agents/skills/agent-task/SKILL.md', text)
        self.assertIn("diff -r", text)
        self.assert_locked_tools(text)
        self.assertIn("codex plugin add agent-tasks@agent-tasks", text)
        self.assertIn("claude plugin install agent-tasks@agent-tasks", text)
        self.assertIn("node scripts/verify-plugin-tree.js", text)
        self.assertIn("node --test tests/test_opencode_plugin.mjs", text)
        self.assertIn("GITHUB_TOKEN: ${{ github.token }}", text)
        self.assertIn("credential.https://github.com.helper", text)
        ssh_rewrite = 'url."https://github.com/".insteadOf git@github.com:'
        self.assertIn(ssh_rewrite, text)
        self.assertLess(
            text.index(ssh_rewrite),
            text.index("claude plugin marketplace add"),
        )
        self.assertNotIn("x-access-token:${GITHUB_TOKEN}@github.com", text)

    def test_contract_edits_require_eval_evidence_or_a_reason(self) -> None:
        text = PULL_REQUEST_TEMPLATE.read_text(encoding="utf-8")
        self.assertIn("skills/agent-task/SKILL.md", text)
        self.assertIn("skills/agent-task/references/", text)
        self.assertIn("attached or linked", text)
        self.assertNotIn("docs/reviews/evals/", text)
        self.assertIn("reason", text.lower())

    def test_required_check_depends_on_every_test_job(self) -> None:
        text = WORKFLOW.read_text(encoding="utf-8")
        jobs = re.findall(r"^  ([\w-]+):$", text.split("\njobs:\n", 1)[1], re.M)
        needs = re.search(r"^    needs: \[(.+)\]$", text, re.M).group(1).split(", ")
        self.assertEqual(sorted(needs), sorted(set(jobs) - {"tests"}))
        self.assertIn("    name: Tests\n    if: always()\n", text)
        self.assertIn("= '" + " ".join(["success"] * len(needs)) + "'", text)

    def test_minimum_python_runs_both_suites(self) -> None:
        for command in ("-s tests", "-s skills/agent-task/tests"):
            self.assertIn(f'python3 -m unittest discover {command} -p "test_*.py"', minimum_job())

    def test_workflows_use_one_python_version_besides_the_minimum(self) -> None:
        versions = [
            version for workflow in (ROOT / ".github/workflows").glob("*.yml")
            for version in re.findall(r"python-version: *'([^']+)'", workflow.read_text(encoding="utf-8"))
        ]
        self.assertEqual(versions.count(minimum_python()), 1, versions)
        self.assertEqual(len(set(versions)), 2, versions)

    def test_every_stated_minimum_is_the_version_ci_runs(self) -> None:
        minimum = minimum_python()
        header = (ROOT / "skills/agent-task/SKILL.md").read_text(encoding="utf-8").split("\n---\n", 1)[0]
        self.assertIn(f'compatibility: "Requires Python {minimum}+"', header.splitlines())
        # Carried skills state their own minimum and are tested in their source catalogs.
        carried = {path for lock in (ROOT / "policy/skill-sync").glob("*.json")
                   for path in json.loads(lock.read_text(encoding="utf-8"))["files"]}
        paths = subprocess.check_output(
            ["git", "ls-files", "*.md", "*.py", "*.sh", ":!plugin", ":!tests", ":!skills/agent-task/tests"],
            cwd=ROOT, text=True).splitlines()
        stated = {path: found for path in paths if path not in carried
                  if (found := set(re.findall(r"Python (3\.\d+)\+", (ROOT / path).read_text(encoding="utf-8"))))}
        self.assertIn("SECURITY.md", stated)
        self.assertEqual({path: found for path, found in stated.items() if found != {minimum}}, {})


if __name__ == "__main__":
    unittest.main()
