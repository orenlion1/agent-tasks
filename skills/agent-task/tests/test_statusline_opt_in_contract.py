#!/usr/bin/env python3
"""Contract for the documented statusline opt-in and its usage-binding derivation."""

from pathlib import Path
import re
import unittest


ROOT = Path(__file__).resolve().parents[3]
SKILL_ROOT = ROOT / "skills" / "agent-task"
TURN_LOGGING = SKILL_ROOT / "references" / "turn-logging.md"
RECORDS = SKILL_ROOT / "references" / "skill-invocation-records.md"
README = ROOT / "README.md"
SYNC = ROOT / "scripts" / "sync-plugin-dist.js"
WRITER = "statusline_runtime_evidence.py"
DISTRIBUTED = ROOT / "plugin" / "skills" / "agent-task" / "references" / "turn-logging.md"


def flat(path):
    return " ".join(path.read_text(encoding="utf-8").split())


class StatuslineOptInContractTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.turn_logging = flat(TURN_LOGGING)
        cls.records = flat(RECORDS)
        cls.readme = flat(README)

    def section(self):
        text = flat(TURN_LOGGING)
        return text.split("Originating-Turn Capture", 1)[1].split("## Headless Child Logging", 1)[0]

    def test_capture_names_the_packaged_writer_and_its_evidence_path(self):
        section = self.section()
        self.assertIn(WRITER, section)
        self.assertIn("runtime/{session_id}/{prompt_id}.json", section)

    def test_capture_gives_the_one_line_opt_in(self):
        section = self.section()
        self.assertIn("statusLine", section)
        self.assertRegex(section, r'"type":\s*"command"')

    def test_capture_states_that_the_plugin_never_writes_host_settings(self):
        self.assertRegex(self.section(), r"(?i)never writes?\b[^.]{0,40}\bsetting")

    def test_capture_records_the_plugin_upgrade_cost(self):
        self.assertRegex(self.section(), r"(?i)upgrade")

    def test_capture_gives_the_usage_binding_derivation_with_its_caveat(self):
        section = self.section()
        self.assertIn("transcript_path", section)
        self.assertIn("agent-task-local-usage-bindings/v1", section)
        self.assertRegex(section, r"(?i)may have no transcript|not guaranteed to exist")

    def test_capture_states_that_evidence_is_never_pruned_for_the_operator(self):
        self.assertRegex(self.section(), r"(?i)retention|prune|delete")

    def test_the_hook_fallback_is_documented_as_model_less(self):
        section = self.section()
        self.assertIn("claude-hook", section)
        self.assertRegex(section, r"(?i)no model|without a model|model .{0,20}unavailable")

    def test_capture_warns_that_the_first_renders_produce_no_evidence(self):
        """An operator who enables this must not read an empty tree as a failure."""
        self.assertRegex(self.section(), r"(?i)first user input|before the first")

    def test_the_records_reference_cross_links_the_opt_in(self):
        self.assertIn(WRITER, self.records)

    def test_the_readme_tells_an_operator_the_capture_is_opt_in(self):
        self.assertIn("statusLine", self.readme)
        self.assertRegex(self.readme, re.compile(r"opt[- ]in", re.I))

    def test_the_distribution_ships_the_updated_reference(self):
        self.assertIn(f"skills/agent-task/scripts/{WRITER}", SYNC.read_text(encoding="utf-8"))
        self.assertTrue(DISTRIBUTED.is_file(), DISTRIBUTED)
        self.assertEqual(TURN_LOGGING.read_bytes(), DISTRIBUTED.read_bytes())

    def test_no_claim_that_capture_became_automatic(self):
        for overclaim in ("capture now runs automatically",
                          "model and effort are always available",
                          "no configuration is required"):
            with self.subTest(overclaim=overclaim):
                self.assertNotIn(overclaim, self.turn_logging.lower())
                self.assertNotIn(overclaim, self.readme.lower())


if __name__ == "__main__":
    unittest.main()
