"""Keep exact file checks for the two local provenance adaptations."""

import hashlib
import json
from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[1]
REVIEWED = {
    "skills/token-usage/references/accounting-evidence.md":
        "a47678d754b77b9f9a6d856ba0bb7c9b6450a79d7484f027ddc84bbf7b1f50f6",
    "skills/token-usage/scripts/collect_token_usage.py":
        "3e5819a75c8d1814352ebcd650f50c728a672e57b6ff20d07a7d98847c36034e",
}


class ProvenanceTest(unittest.TestCase):
    def test_adaptations_retain_reviewed_bytes_and_upstream_modes(self):
        lock = json.loads((ROOT / "policy/skill-sync/workflow-skills.json").read_text())
        declared = {item["path"] for item in lock["local_adaptations"]}
        for name, expected in REVIEWED.items():
            with self.subTest(name=name):
                self.assertIn(name, declared)
                source = ROOT / name
                self.assertEqual(expected, hashlib.sha256(source.read_bytes()).hexdigest())
                mode = 0o755 if source.stat().st_mode & 0o111 else 0o644
                self.assertEqual(lock["files"][name]["mode"], mode)
