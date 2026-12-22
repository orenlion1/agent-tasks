"""Guard both lifecycle entry points and the shared diagram review contract."""

from pathlib import Path
import unittest


REFS = Path(__file__).resolve().parents[1] / "references"
GATE = "visualization-gate.md"


def read(name):
    return " ".join((REFS / name).read_text(encoding="utf-8").split())


class VisualizationGateTest(unittest.TestCase):
    def test_each_phase_requires_the_same_gate_before_accepting_or_reusing_work(self):
        for phase in ("specification.md", "planning.md"):
            with self.subTest(phase=phase):
                text = read(phase)
                self.assertEqual(text.count(f"]({GATE})"), 1)
                self.assertIn("before completion or reuse", text)
        plan = read("planning.md")
        self.assertLess(plan.index(GATE), plan.index("Only synchronize"))
        self.assertIn("before any Jira write", plan)
        self.assertIn(GATE, read("build-all.md"))

    def test_conditional_scope_and_distinct_outcomes(self):
        gate = read(GATE)
        for condition in ("multiple systems", "state transitions", "failure recovery",
                          "complex dependencies", "no trigger"):
            with self.subTest(condition=condition):
                self.assertIn(condition, gate)
        spec, rest = gate.split("## Plan")
        plan = rest.split("## Verification")[0]
        for term in ("happy path", "failure", "recovery", "observable evidence"):
            self.assertIn(term, spec)
        for term in ("Ticket IDs", "prerequisite", "integration", "verification"):
            self.assertIn(term, plan)

    def test_evidence_and_failure_handling(self):
        gate = read(GATE)
        for term in ("unresolved", "render", "visually inspect", "clipped",
                     "SHA-256", "relative links", "turn log", "stale", "stop", "artifacts.md"):
            with self.subTest(term=term):
                self.assertIn(term, gate)
