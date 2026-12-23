#!/usr/bin/env python3
"""Structural tests that reject silent contract escape hatches."""

from pathlib import Path
import re
import unittest


ROOT = Path(__file__).resolve().parents[1]
REFERENCES = ROOT / "skills" / "agent-task" / "references"
KNOWN_HEADINGS = {
    "analysis-processing.md": {"Analysis Invocation", "Timing Analysis Configuration", "Timing Analysis"},
    "standalone-timing-analysis.md": {"Select and Validate", "Run and Verify"},
    "artifacts.md": {"Scope", "Destination and Naming", "Durable Index", "Retirement"},
    "workflow-artifact-naming.md": {
        "Identity and Names", "Repository Location Configuration", "Resolution Helper",
        "Authorized Handling and Verification",
    },
    "build-all.md": set(),
    "completion-report.md": {"Scope", "Configuration", "Report", "Validation and Delivery"},
    "shipping.md": {"Mandatory Frontend Quality Gate", "Headless Child Shipping Boundary"},
    "skill-invocation-records.md": {
        "Record and Schema", "Two Evidence Sources", "Name Independence",
        "Session With No Lifecycle Mode", "Precision of Extracted Evidence",
        "Coverage Boundaries", "Safety",
    },
    "initialization.md": {
        "Prerequisite Preflight", "Draft the Task",
        "Inputs", "Optional Intent Interview", "Resolve Identity", "Establish the Checkout",
        "Create the Task", "Re-initialize on Drift", "Verify",
    },
    "prerequisites.md": {
        "Inputs", "Materialize Configuration", "Validate Configuration",
        "Execute Configuration", "Authority and Remediation",
    },
    "open-edit-close-execute.md": {
        "Inputs", "Open and Start Checks", "Wait for the Barrier", "Execute the Saved Requirements", "Failure",
    },
    "planning.md": set(),
    "specification.md": set(),
    "visualization-gate.md": {"Specification", "Plan", "Verification"},
    "ticket-statuses.md": {
        "Materialize Configuration", "Validate Configuration", "Resolve Lifecycle",
        "Authority and Boundaries",
    },
    "timing-analysis.md": {
        "Resolve Configuration", "Validate Configuration", "Init Diagnostics", "Authorized Toggle",
    },
    "tickets.md": {
        "Preconditions", "Inventory", "Synchronization Preflight", "Synchronization",
        "Status Lifecycle", "Evidence Commits", "Batch Closure",
        "Shipping Feedback Comments", "Boundaries",
    },
    "parallel-ticket-orchestration.md": {
        "Scope", "Frontier Gate", "Worktree and Branch Isolation",
        "Headless Child Contract", "Parent Reconciliation", "Failure Propagation",
        "Delivery Evidence",
    },
    "turn-logging.md": {
        "Resolve and Initialize", "Turn Entry", "Headless Child Logging", "Agent Feedback", "Skill Invocations",
        "Safety and Trust", "Analytics Prelude", "Timing Analysis Configuration",
        "Timing Analysis", "Jira Projection",
        "Completion and Recovery",
    },
}


class ReferenceContractsTest(unittest.TestCase):
    def test_level_two_headings_are_a_closed_set(self) -> None:
        self.assertEqual(set(KNOWN_HEADINGS), {path.name for path in REFERENCES.glob("*.md")})
        for name, expected in KNOWN_HEADINGS.items():
            actual = {
                line.removeprefix("## ")
                for line in (REFERENCES / name).read_text(encoding="utf-8").splitlines()
                if line.startswith("## ")
            }
            with self.subTest(reference=name):
                self.assertEqual(expected, actual)

    def test_gate_bullets_have_no_escape_hatch_language(self) -> None:
        gate = re.compile(r"\b(done|review|preflight|authority)\b", re.IGNORECASE)
        escape = re.compile(r"\b(skip|except|unless)\b", re.IGNORECASE)
        for path in REFERENCES.glob("*.md"):
            bullets: list[tuple[int, str]] = []
            start = 0
            parts: list[str] = []
            for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
                if line.startswith("- "):
                    if parts:
                        bullets.append((start, " ".join(parts)))
                    start, parts = number, [line]
                elif parts and (line.startswith("  ") or not line):
                    parts.append(line.strip())
                elif parts:
                    bullets.append((start, " ".join(parts)))
                    start, parts = 0, []
            if parts:
                bullets.append((start, " ".join(parts)))
            for number, bullet in bullets:
                if gate.search(bullet):
                    with self.subTest(reference=path.name, line=number):
                        self.assertIsNone(escape.search(bullet), bullet)

    def test_deployment_authority_is_explicit_or_inherited_from_direct_build_all(self) -> None:
        build_all = " ".join((REFERENCES / "build-all.md").read_text(encoding="utf-8").split())
        shipping = " ".join((REFERENCES / "shipping.md").read_text(encoding="utf-8").split())
        self.assertIn("direct `build-all` invocation", build_all)
        self.assertIn("release and deployment authority", build_all)
        self.assertIn("Direct `ship` and direct `build-all` authority", shipping)
        self.assertIn("release and deployment", shipping)

    def test_specification_excludes_ticketing_preamble(self) -> None:
        flat = " ".join((REFERENCES / "specification.md").read_text(encoding="utf-8").split())
        self.assertIn("exclude the prose immediately below `## Ticketing`", flat)
        self.assertIn("`### Jira Project` through `### Release (Optional)`", flat)


if __name__ == "__main__":
    unittest.main()
