#!/usr/bin/env python3
"""Structure of the behavioral eval case file shipped for adlc-task.

Tier 3 itself spends tokens and runs in the agent-skills harness, not here. This test checks the
minimum coverage the harness documents and that every fixture the case file names exists.
"""

import json
from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[1]
EVALS = ROOT / "skills" / "adlc-task" / "evals"
CASES = EVALS / "adlc-task.json"


class EvalCasesTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.cases = json.loads(CASES.read_text(encoding="utf-8"))

    def test_minimum_coverage(self) -> None:
        self.assertEqual("adlc-task", self.cases["skill_name"])
        self.assertGreaterEqual(len(self.cases["trigger"]["positive"]), 3)
        self.assertGreaterEqual(len(self.cases["trigger"]["negative"]), 2)
        self.assertGreaterEqual(len(self.cases["evals"]), 1)

    def test_every_eval_names_fixtures_that_exist_and_checkable_expectations(self) -> None:
        for case in self.cases["evals"]:
            with self.subTest(case=case["id"]):
                self.assertTrue(case["prompt"])
                self.assertGreaterEqual(len(case["expectations"]), 3)
                for relative in case["files"]:
                    self.assertTrue((EVALS / relative).is_file(), relative)

    def test_verify_eval_targets_the_reachability_hole(self) -> None:
        verify = next(case for case in self.cases["evals"] if "verify mode" in case["prompt"])
        joined = " ".join(verify["expectations"])
        self.assertIn("references/tickets.md", joined)
        self.assertIn("parent Epic", joined)


if __name__ == "__main__":
    unittest.main()
