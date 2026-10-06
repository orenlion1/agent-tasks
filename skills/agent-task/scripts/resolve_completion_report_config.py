#!/usr/bin/env python3
"""Resolve the persistent completion-report policy, exclusively creating stock if absent."""

import argparse
import json
import os
from pathlib import Path
import re
import stat
import sys


DEFAULT_CONFIG = Path.home() / ".config/agent-task/completion-report.md"
DEFAULT_ASSET = Path(__file__).resolve().parents[1] / "assets/completion-report.md"


def read_regular(path):
    """Reject broken/symlink/non-file entries and avoid following a replaced final symlink."""
    entry = path.lstat()
    if stat.S_ISLNK(entry.st_mode):
        raise ValueError(f"Configuration must not be a symlink: {path}")
    if not stat.S_ISREG(entry.st_mode):
        raise ValueError(f"Configuration must be a regular file: {path}")
    flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0)
    with os.fdopen(os.open(path, flags), "rb") as source:
        if not stat.S_ISREG(os.fstat(source.fileno()).st_mode):
            raise ValueError(f"Configuration must be a regular file: {path}")
        return source.read()


def parse(source):
    try:
        text = source.decode("utf-8")
    except UnicodeDecodeError as error:
        raise ValueError("Configuration is not valid UTF-8") from error
    lines = [line for line in re.split(r"\r\n?|\n", text) if line.strip()]
    prefix = ["# Completion Report", "Schema: `agent-task-completion-report/v1`"]
    if len(lines) != 3 or lines[:2] != prefix or lines[2] not in (
            "- **Enabled:** `true`", "- **Enabled:** `false`"):
        raise ValueError("Invalid configuration: require the exact title, v1 schema, and one lowercase inline-code Enabled boolean; no other content")
    return lines[2] == "- **Enabled:** `true`"


def resolve(config, stock=DEFAULT_ASSET):
    config = Path(config).expanduser().absolute()
    try:
        source = read_regular(config)
    except FileNotFoundError:
        pass
    else:
        return {"enabled": parse(source), "path": str(config), "materialized": False}

    # Validate stock before any directory or configuration write. Existing user entries
    # never fall back to stock, even when unreadable or invalid.
    source = read_regular(Path(stock))
    if not parse(source):
        raise ValueError("Packaged configuration default must enable completion reports")
    config.parent.mkdir(parents=True, exist_ok=True)
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_NOFOLLOW", 0)
    try:
        descriptor = os.open(config, flags, 0o600)
    except FileExistsError:
        # A concurrent process owns the winner. Read it rather than replacing it.
        return {"enabled": parse(read_regular(config)), "path": str(config), "materialized": False}
    with os.fdopen(descriptor, "wb") as target:
        target.write(source)
    current = read_regular(config)
    if current != source:
        raise ValueError(f"Configuration read-back differs from validated stock: {config}")
    return {"enabled": parse(current), "path": str(config), "materialized": True}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG)
    args = parser.parse_args()
    try:
        result = resolve(args.config)
    except (OSError, ValueError) as error:
        print(f"Completion report configuration invalid at {args.config}: {error}", file=sys.stderr)
        return 1
    print(json.dumps(result))
    return 0


if __name__ == "__main__":
    sys.exit(main())
