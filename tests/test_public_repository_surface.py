#!/usr/bin/env python3
"""Contracts for the repository surface that can safely become public."""

from pathlib import Path
import re
import unittest
from urllib.parse import unquote


ROOT = Path(__file__).resolve().parents[1]
REMOVED_ROOTS = (
    "examples",
    "docs/conflicts",
    "docs/enhancements",
    "docs/inputs",
    "docs/reviews",
)
LOCAL_LINK = re.compile(r"\[[^\]]+\]\((?!https?://|mailto:|#)([^)]+)\)")


class PublicRepositorySurfaceTest(unittest.TestCase):
    def test_internal_history_roots_are_absent(self) -> None:
        for relative in REMOVED_ROOTS:
            with self.subTest(relative=relative):
                self.assertFalse((ROOT / relative).exists())

    def test_retained_markdown_links_resolve(self) -> None:
        for document in ROOT.rglob("*.md"):
            if ".git" in document.parts or ".codegraph" in document.parts:
                continue
            relative = document.relative_to(ROOT)
            if relative.parts[0] == "logs" or relative.parts[:2] in {
                ("docs", "tasks"),
                ("docs", "specs"),
                ("docs", "plans"),
            }:
                continue
            for raw_target in LOCAL_LINK.findall(document.read_text(encoding="utf-8")):
                target = raw_target.split("#", 1)[0].split("?", 1)[0].strip("<>")
                if not target or "{" in target:
                    continue
                resolved = (document.parent / unquote(target)).resolve()
                with self.subTest(document=relative, target=target):
                    self.assertTrue(resolved.exists(), f"broken local link: {target}")


if __name__ == "__main__":
    unittest.main()
