#!/usr/bin/env python3
"""Prepare synchronized agent-tasks canonical version files for a release."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import re
import sys


STABLE_SEMVER = re.compile(r"^(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)$")
DIRECT_MANIFESTS = (
    "plugin.json",
    "package.json",
    ".codex-plugin/plugin.json",
    ".claude-plugin/plugin.json",
    "plugin/.codex-plugin/plugin.json",
    "plugin/.claude-plugin/plugin.json",
)
MARKETPLACE_MANIFESTS = (
    ".claude-plugin/marketplace.json",
    ".agents/plugins/marketplace.json",
)
SKILL_PATHS = (
    "skills/agent-task/SKILL.md",
    "plugin/skills/agent-task/SKILL.md",
    "skills/workflow-artifact-naming/SKILL.md",
    "plugin/skills/workflow-artifact-naming/SKILL.md",
    "skills/open-edit-close-execute/SKILL.md",
    "plugin/skills/open-edit-close-execute/SKILL.md",
    "skills/external-docs/SKILL.md",
    "plugin/skills/external-docs/SKILL.md",
)


class VersionError(RuntimeError):
    """Raised when release version state is unsafe to mutate."""


def parse_version(value: str, label: str) -> tuple[int, int, int]:
    match = STABLE_SEMVER.fullmatch(value)
    if not match:
        raise VersionError(f"{label} must be a stable semantic version; found {value!r}")
    return tuple(int(part) for part in match.groups())


def next_version(current: tuple[int, int, int], bump: str) -> tuple[int, int, int]:
    major, minor, patch = current
    if bump == "major":
        return major + 1, 0, 0
    if bump == "minor":
        return major, minor + 1, 0
    return major, minor, patch + 1


def dotted(version: tuple[int, int, int]) -> str:
    return ".".join(str(part) for part in version)


def read_manifest_version(root: Path, relative: str, marketplace: bool) -> str:
    try:
        data = json.loads((root / relative).read_text(encoding="utf-8"))
        if marketplace:
            return data["plugins"][0]["version"]
        return data["version"]
    except (OSError, json.JSONDecodeError, KeyError, IndexError, TypeError) as error:
        raise VersionError(f"cannot read version from {relative}: {error}") from error


def prepare_updates(root: Path, current: str, target: str) -> dict[Path, str]:
    updates: dict[Path, str] = {root / "VERSION": f"{target}\n"}

    for relative in DIRECT_MANIFESTS + MARKETPLACE_MANIFESTS:
        path = root / relative
        text = path.read_text(encoding="utf-8")
        needle = f'"version": "{current}"'
        if text.count(needle) != 1:
            raise VersionError(
                f"cannot safely update {relative}: expected exactly one {needle}"
            )
        updates[path] = text.replace(needle, f'"version": "{target}"', 1)

    version_line = re.compile(
        rf'(?m)^(\s+version:\s*["\']?){re.escape(current)}(["\']?\s*)$'
    )
    for relative in SKILL_PATHS:
        skill = root / relative
        skill_text = skill.read_text(encoding="utf-8")
        updated_skill, count = version_line.subn(rf"\g<1>{target}\g<2>", skill_text)
        if count != 1:
            raise VersionError(
                f"cannot safely update {relative}: expected one metadata version {current}"
            )
        updates[skill] = updated_skill
    return updates


def validate_current_state(root: Path, current: str) -> None:
    observed = {
        relative: read_manifest_version(
            root, relative, relative in MARKETPLACE_MANIFESTS
        )
        for relative in DIRECT_MANIFESTS + MARKETPLACE_MANIFESTS
    }

    for relative in SKILL_PATHS:
        skill_text = (root / relative).read_text(encoding="utf-8")
        match = re.search(
            r'(?m)^\s+version:\s*["\']?([^"\'#\s]+)["\']?\s*$', skill_text
        )
        observed[relative] = match.group(1) if match else "<missing>"
    drift = {path: value for path, value in observed.items() if value != current}
    if drift:
        details = ", ".join(f"{path}={value}" for path, value in drift.items())
        raise VersionError(f"version drift detected against VERSION={current}: {details}")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Update every canonical agent-tasks version source together."
    )
    parser.add_argument(
        "--root",
        type=Path,
        default=Path(__file__).resolve().parents[4],
        help=argparse.SUPPRESS,
    )
    choice = parser.add_mutually_exclusive_group()
    choice.add_argument("--version", help="explicit target stable semantic version")
    choice.add_argument(
        "--bump", choices=("patch", "minor", "major"), default="patch"
    )
    parser.add_argument(
        "--check", action="store_true", help="validate and print the bump without writing"
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    root = args.root.resolve()
    current = (root / "VERSION").read_text(encoding="utf-8").strip()
    current_tuple = parse_version(current, "VERSION")
    validate_current_state(root, current)

    if args.version:
        target_tuple = parse_version(args.version, "--version")
    else:
        target_tuple = next_version(current_tuple, args.bump)
    if target_tuple <= current_tuple:
        raise VersionError(
            f"target version {dotted(target_tuple)} must be greater than {current}"
        )
    target = dotted(target_tuple)
    updates = prepare_updates(root, current, target)

    if args.check:
        print(f"Validated version bump {current} -> {target}; no files changed.")
        return 0

    for path, content in updates.items():
        path.write_text(content, encoding="utf-8")
    print(f"Updated canonical version sources: {current} -> {target}")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (OSError, VersionError) as error:
        print(error, file=sys.stderr)
        raise SystemExit(1) from error
