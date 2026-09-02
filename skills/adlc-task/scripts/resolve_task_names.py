#!/usr/bin/env python3
"""Resolve independent filesystem-safe names for an ADLC task."""

import argparse
import json
from pathlib import Path
import re
from typing import Sequence


def normalize(value: str) -> str:
    """Return the ADLC lowercase ASCII slug for a metadata value."""
    return re.sub(r"[^a-z0-9]+", "-", value.lower()).strip("-")


def _require_slug(label: str, value: str) -> str:
    slug = normalize(value)
    if not slug:
        raise ValueError(f"{label} normalizes to an empty value")
    return slug


def _require_repository(repository: str) -> str:
    value = repository.strip()
    if not value or value in {".", ".."} or Path(value).name != value:
        raise ValueError("repository must be a non-empty basename")
    if re.fullmatch(r"[A-Za-z0-9._-]+", value) is None:
        raise ValueError("repository basename must be filesystem-safe")
    return value


def resolve_names(*, title: str, epic: str, repository: str) -> dict[str, str]:
    """Resolve task resources without conflating the title and Epic identities."""
    slug = _require_slug("title", title)
    epic_or_ticket_id = _require_slug("epic", epic)
    repository_name = _require_repository(repository)
    return {
        "branch": f"feature/{epic_or_ticket_id}",
        "epic_or_ticket_id": epic_or_ticket_id,
        "slug": slug,
        "task": f"docs/tasks/TASK-{slug}.md",
        "worktree": f"../{repository_name}-{epic_or_ticket_id}",
    }


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Validate and resolve ADLC task, branch, and worktree names."
    )
    parser.add_argument("--title", required=True, help="Completed task title")
    parser.add_argument("--epic", required=True, help="Epic name or ticket ID")
    parser.add_argument(
        "--repository", required=True, help="Verified repository-root basename"
    )
    parser.add_argument(
        "--check",
        action="store_true",
        help="Validate and print the resolution without modifying anything",
    )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        resolved = resolve_names(
            title=args.title, epic=args.epic, repository=args.repository
        )
    except ValueError as error:
        parser.error(str(error))
    print(json.dumps(resolved, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
