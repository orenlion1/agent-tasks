#!/usr/bin/env python3
"""Contract for the repository's MIT license declaration."""

import json
from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[1]

EXPECTED_LICENSE = """MIT License

Copyright (c) 2026 Oren Lion

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
"""


class MitLicenseTest(unittest.TestCase):
    def test_root_license_matches_the_standard_mit_text(self) -> None:
        self.assertEqual(
            EXPECTED_LICENSE,
            (ROOT / "LICENSE").read_text(encoding="utf-8"),
        )

    def test_package_declares_the_mit_spdx_identifier(self) -> None:
        package = json.loads((ROOT / "package.json").read_text(encoding="utf-8"))
        self.assertEqual("MIT", package.get("license"))

    def test_native_plugin_distribution_includes_the_license(self) -> None:
        self.assertEqual(
            (ROOT / "LICENSE").read_bytes(),
            (ROOT / "plugin" / "LICENSE").read_bytes(),
        )

    def test_readme_links_to_the_license(self) -> None:
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        self.assertIn("## License", readme)
        self.assertIn("[MIT License](LICENSE)", readme)


if __name__ == "__main__":
    unittest.main()
