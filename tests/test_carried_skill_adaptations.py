"""Carried skills are tested in their source catalogs, so a local edit would be untested."""

import json
from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[1]


class CarriedSkillAdaptationsTest(unittest.TestCase):
    def test_no_carried_file_is_edited_locally(self):
        locks = sorted((ROOT / "policy/skill-sync").glob("*.json"))
        self.assertTrue(locks)
        for lock in locks:
            with self.subTest(lock=lock.name):
                self.assertEqual(json.loads(lock.read_text())["local_adaptations"], [],
                                 "Make the change upstream, or add a test here for the edited file")


if __name__ == "__main__":
    unittest.main()
