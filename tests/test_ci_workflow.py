#!/usr/bin/env python3
"""Contract for the repository's merge-blocking test workflow."""

from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[1]
WORKFLOW = ROOT / ".github" / "workflows" / "tests.yml"
RELEASE_WORKFLOW = ROOT / ".github" / "workflows" / "release.yml"
PULL_REQUEST_TEMPLATE = ROOT / ".github" / "pull_request_template.md"


class CiWorkflowTest(unittest.TestCase):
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

        self.assertIn("@openai/codex@0.153.4", text)
        self.assertIn("@anthropic-ai/claude-code@2.1.263", text)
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
        self.assertIn("@openai/codex@0.153.4", text)
        self.assertIn("@anthropic-ai/claude-code@2.1.263", text)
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


if __name__ == "__main__":
    unittest.main()
