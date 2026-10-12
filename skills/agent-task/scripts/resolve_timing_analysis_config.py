#!/usr/bin/env python3
"""Resolve local timing view policy; write only through explicit, narrow modes."""

import argparse
import json
import os
from pathlib import Path
import re
import stat
import sys
import tempfile


DEFAULT_CONFIG = Path.home() / ".config/agent-task/timing-analysis.md"
DEFAULT_ASSET = Path(__file__).resolve().parents[1] / "assets/timing-analysis.md"
MAX_CONFIG_BYTES = 64 * 1024
VIEW_FIELDS = {
    "gantt": "End-to-end Gantt timeline",
    "sequence": "Evidence-driven sequence",
    "copilot_latency": "Copilot Request-to-Review Latency",
    "review_feedback": "Review Feedback Loop",
    "timing_totals": "Timing Totals",
    "per_mode_usage": "Per-Mode Model Usage",
    "invocation_charts": "Skill Invocation Charts",
    **{f"R{number}": f"R{number}" for number in range(1, 11)},
}
VIEW_DEFAULTS = {key: key in {"gantt", "sequence"} for key in VIEW_FIELDS}
FIELD_KEYS = {title + " Enabled": key for key, title in VIEW_FIELDS.items()}
FIELD = re.compile(r"- \*\*([^*]+):\*\* `(true|false)`")


def _ordinary_parents(path):
    for parent in reversed(Path(path).parents):
        try:
            entry = parent.lstat()
        except FileNotFoundError:
            continue
        if not stat.S_ISDIR(entry.st_mode):
            raise ValueError(f"Configuration parent must be a directory, not a symlink: {parent}")


def _regular_entry(path):
    _ordinary_parents(path)
    entry = path.lstat()
    if not stat.S_ISREG(entry.st_mode):
        raise ValueError(f"Configuration must be a regular file, not a symlink: {path}")
    if entry.st_size > MAX_CONFIG_BYTES:
        raise ValueError("Configuration exceeds 64 KiB")
    return entry


def read_regular(path):
    """Read an ordinary file without following a replaced final symlink."""
    entry = _regular_entry(path)
    flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0)
    try:
        descriptor = os.open(path, flags)
    except FileNotFoundError as error:
        raise ValueError(f"Configuration changed during read: {path}") from error
    with os.fdopen(descriptor, "rb") as source:
        opened = os.fstat(source.fileno())
        if (not stat.S_ISREG(opened.st_mode)
                or (opened.st_dev, opened.st_ino) != (entry.st_dev, entry.st_ino)):
            raise ValueError(f"Configuration changed during read: {path}")
        if opened.st_size > MAX_CONFIG_BYTES:
            raise ValueError("Configuration exceeds 64 KiB")
        contents = source.read(MAX_CONFIG_BYTES + 1)
    if len(contents) > MAX_CONFIG_BYTES:
        raise ValueError("Configuration exceeds 64 KiB")
    _ordinary_parents(path)
    return contents


def parse(source):
    """Validate the entire v1 file, including inert legacy dependency metadata."""
    if len(source) > MAX_CONFIG_BYTES:
        raise ValueError("Configuration exceeds 64 KiB")
    try:
        text = source.decode("utf-8")
    except UnicodeDecodeError as error:
        raise ValueError("Configuration is not valid UTF-8") from error
    lines = [line for line in re.split(r"\r\n?|\n", text) if line.strip()]
    prefix = ["# Timing Analysis", "Schema: `agent-task-timing-analysis/v1`"]
    if len(lines) < 3 or lines[:2] != prefix:
        raise ValueError("Configuration requires the exact Timing Analysis title and v1 schema")
    values = {}
    for line in lines[2:]:
        field = FIELD.fullmatch(line)
        if field is None:
            raise ValueError("Configuration requires visible fields with lowercase inline-code booleans")
        name, value = field.groups()
        if name not in {"Enabled", "AgentO11y Enabled"} and name not in FIELD_KEYS:
            raise ValueError("Unknown configuration field")
        if name in values:
            raise ValueError("Duplicate configuration field")
        values[name] = value == "true"
    if next(iter(values)) != "Enabled":
        raise ValueError("Configuration requires exactly one Enabled field before optional fields")
    configured = {FIELD_KEYS[name]: value for name, value in values.items() if name in FIELD_KEYS}
    views = {**VIEW_DEFAULTS, **configured}
    enabled = values["Enabled"]
    effective = {key: enabled and value for key, value in views.items()}
    return {
        "enabled": enabled,
        "legacy_agento11y_enabled": values.get("AgentO11y Enabled"),
        "configured_views": configured,
        "views": views,
        "effective_views": effective,
        "collect_usage": any(effective.values()),
        "usage_source": "local",
        "telemetry_required": False,
    }


def _result(source, config, *, origin, materialized):
    return {**parse(source), "path": str(config), "source": origin,
            "materialized": materialized}


def _stock_bytes(stock):
    source = read_regular(Path(stock))
    policy = parse(source)
    if (not policy["enabled"] or policy["configured_views"] != VIEW_DEFAULTS):
        raise ValueError("Packaged stock must explicitly enable only Gantt and sequence views")
    return source


def resolve(config=DEFAULT_CONFIG, stock=DEFAULT_ASSET, *, materialize=False):
    """Resolve read-only by default; exclusively copy complete stock when requested."""
    config = Path(config).expanduser().absolute()
    try:
        source = read_regular(config)
    except FileNotFoundError:
        pass
    else:
        return _result(source, config, origin="persistent", materialized=False)

    source = _stock_bytes(stock)
    if not materialize:
        return _result(source, config, origin="stock", materialized=False)
    config.parent.mkdir(parents=True, exist_ok=True)
    _ordinary_parents(config)
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_NOFOLLOW", 0)
    try:
        descriptor = os.open(config, flags, 0o600)
    except FileExistsError:
        return _result(read_regular(config), config, origin="persistent", materialized=False)
    with os.fdopen(descriptor, "wb") as target:
        target.write(source)
    current = read_regular(config)
    if current != source:
        raise ValueError(f"Configuration read-back differs from validated stock: {config}")
    return _result(current, config, origin="persistent", materialized=True)


def _entry_identity(entry):
    return (entry.st_dev, entry.st_ino, entry.st_mode, entry.st_size, entry.st_mtime_ns)


def _unchanged(config, original, entry):
    if read_regular(config) != original or _entry_identity(_regular_entry(config)) != _entry_identity(entry):
        raise ValueError(f"Configuration changed before selected-view update: {config}")


def _selected_candidate(original, policy):
    """Preserve all unrelated bytes, including disabled retained views and line endings."""
    text = original.decode("utf-8")
    for key, value in policy["configured_views"].items():
        if key not in {"gantt", "sequence"} and value:
            title = VIEW_FIELDS[key]
            text = text.replace(f"- **{title} Enabled:** `true`",
                                f"- **{title} Enabled:** `false`")
    missing = [key for key in VIEW_FIELDS if key not in policy["configured_views"]]
    if missing:
        newline = next((match.group() for match in re.finditer(r"\r\n|\r|\n", text)), "\n")
        if not text.endswith(("\r", "\n")):
            text += newline
        text += "".join(f"- **{VIEW_FIELDS[key]} Enabled:** `{str(VIEW_DEFAULTS[key]).lower()}`{newline}"
                        for key in missing)
    candidate = text.encode("utf-8")
    parse(candidate)
    return candidate


def apply_two_view_selection(config=DEFAULT_CONFIG, stock=DEFAULT_ASSET):
    """Apply only the authorized view selection, preserving master and legacy fields."""
    config = Path(config).expanduser().absolute()
    materialized = False
    try:
        entry = _regular_entry(config)
    except FileNotFoundError:
        materialized = resolve(config, stock, materialize=True)["materialized"]
        entry = _regular_entry(config)
    original = read_regular(config)
    policy = parse(original)
    candidate = _selected_candidate(original, policy)
    if candidate == original:
        _unchanged(config, original, entry)
        return {**_result(original, config, origin="persistent", materialized=materialized),
                "updated": False}

    _ordinary_parents(config)
    descriptor, temporary = tempfile.mkstemp(prefix=".timing-analysis-", dir=config.parent)
    try:
        with os.fdopen(descriptor, "wb") as target:
            os.fchmod(target.fileno(), stat.S_IMODE(entry.st_mode))
            target.write(candidate)
        _unchanged(config, original, entry)
        os.replace(temporary, config)
        current = read_regular(config)
        if current != candidate:
            raise ValueError(f"Selected-view update read-back differs: {config}")
    finally:
        if os.path.lexists(temporary):
            os.unlink(temporary)
    return {**_result(current, config, origin="persistent", materialized=materialized),
            "updated": True}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG)
    writes = parser.add_mutually_exclusive_group()
    writes.add_argument("--materialize", action="store_true",
                        help="Exclusively create stock only if the persistent file is absent")
    writes.add_argument("--apply-two-view-selection", action="store_true",
                        help="Authorized edit: retain explicit Gantt/sequence disables and disable other views")
    args = parser.parse_args(argv)
    try:
        if args.apply_two_view_selection:
            result = apply_two_view_selection(args.config)
        else:
            result = resolve(args.config, materialize=args.materialize)
    except (OSError, ValueError) as error:
        print(f"Timing Analysis configuration invalid at {args.config}: {error}", file=sys.stderr)
        return 1
    print(json.dumps(result))
    return 0


if __name__ == "__main__":
    sys.exit(main())
