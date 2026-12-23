"""Regression evidence for the user-approved legacy timing report relocation."""

from hashlib import sha256
from pathlib import Path
import sys
import unittest


ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tests"))
from historical_logs import historical_file
sys.path.pop(0)

LOG = historical_file("logs/LOG-agento11y-loose-coupling.md")
HEADER = (
    b"# Agent Task Turn Log: agento11y-loose-coupling\n"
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

        self.assertEqual(len(report), 9197)
        self.assertEqual(
            sha256(report).hexdigest(),
            "aff036b132bf872298480e134c7c3c763db88f0faeaaa83036b5b808346b94e6",
        )
        self.assertEqual(len(raw), 24665)
        self.assertEqual(
            sha256(raw).hexdigest(),
            "986ee7bcf96416455e4ef6cafc7417a0da9cdd381a83fb9e2d7b850721172a25",
        )


if __name__ == "__main__":
    unittest.main()
