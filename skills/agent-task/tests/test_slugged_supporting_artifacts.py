#!/usr/bin/env python3
"""Contract for task-addressable supporting artifacts before registry support exists."""

from pathlib import Path
import unittest


SKILL_ROOT = Path(__file__).resolve().parents[1]
SKILL = SKILL_ROOT / "SKILL.md"
ARTIFACTS = SKILL_ROOT / "references" / "artifacts.md"
SHIPPING = SKILL_ROOT / "references" / "shipping.md"
NAMING = SKILL_ROOT.parent / "workflow-artifact-naming" / "references" / "workflow-artifact-naming.md"
TASK_TEMPLATE = SKILL_ROOT / "assets" / "TASK.md"


def normalized(path: Path) -> str:
    return " ".join(path.read_text(encoding="utf-8").split())


class SluggedSupportingArtifactsTest(unittest.TestCase):
    def test_shared_contract_routes_to_the_artifact_reference(self) -> None:
        skill = normalized(SKILL)
        self.assertIn("[references/artifacts.md](references/artifacts.md)", skill)
        self.assertIn("temporary artifact-naming workaround", skill)

    def test_each_supporting_artifact_contains_the_task_slug(self) -> None:
        artifacts = normalized(ARTIFACTS)
        self.assertIn("[workflow-artifact-naming.md](workflow-artifact-naming.md)", artifacts)
        artifacts += " " + normalized(NAMING)
        self.assertIn("every routed supporting artifact", artifacts)
        self.assertIn("{TYPE}-{slug}.{ext}", artifacts)
        self.assertIn("`docs/decisions/ADR-scheduled-maintenance.md`", artifacts)
        self.assertIn("{TYPE}-{slug}-{suffix}.{ext}", artifacts)
        self.assertIn("Create only missing parents", artifacts)
        self.assertIn("source files and test files", artifacts)

    def test_outputs_are_recorded_before_publication(self) -> None:
        shipping = normalized(SHIPPING)
        task_template = normalized(TASK_TEMPLATE)
        self.assertIn("slugged supporting-artifact path", shipping)
        self.assertIn("before its pull request is opened", shipping)
        self.assertIn("## Supporting Artifacts", task_template)
        self.assertIn("repository-relative paths", task_template)

    def test_workaround_has_an_explicit_retirement_condition(self) -> None:
        artifacts = normalized(ARTIFACTS)
        self.assertIn("structured work-item artifact registry", artifacts)
        self.assertIn("retire this workaround", artifacts)


if __name__ == "__main__":
    unittest.main()
