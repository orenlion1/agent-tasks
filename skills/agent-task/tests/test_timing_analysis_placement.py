"""Regression evidence for the user-approved legacy timing report relocation."""

from hashlib import sha256
from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[3]
FIXTURES = Path(__file__).resolve().parents[3] / "tests/fixtures/synthetic"

LOG = FIXTURES / "legacy.txt"
HEADER = (
    b"# Agent Task Turn Log: sample\n"
    b"Schema: agent-task-turn-log/v1\n\n"
)


class TimingAnalysisPlacementTest(unittest.TestCase):
    def test_legacy_report_precedes_the_byte_preserved_raw_turn_log(self) -> None:
        content = LOG.read_bytes()
        self.assertTrue(content.startswith(HEADER + b"## Timing Analysis\n"))
        self.assertEqual(content.count(b"\n## Timing Analysis\n"), 1)
        raw_start = content.index(b"\n## Turn:") + 1
        report = content[len(HEADER):raw_start]
        raw = content[raw_start:]

        self.assertEqual(len(report), 71)
        self.assertEqual(
            sha256(report).hexdigest(),
            "79dd19dd395a75aeb254e186121beb6749ec5e6aff690cf4b938f9b5cd6f738c",
        )
        self.assertEqual(len(raw), 239)
        self.assertEqual(
            sha256(raw).hexdigest(),
            "0147784a02eb5e26809bfed7619c6b09d87b45fac4f6bef942a5455af3b050b8",
        )


if __name__ == "__main__":
    unittest.main()
