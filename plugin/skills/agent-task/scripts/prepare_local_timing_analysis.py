#!/usr/bin/env python3
"""Prepare selected timing views and verified local usage without publishing a report."""

import argparse
import importlib.util
import json
import os
from pathlib import Path
import re
import stat
import sys


SCHEMA = "agent-task-local-timing-preparation/v1"
MAX_MANIFEST = 2 * 1024 * 1024
MAX_DOCUMENT = 64 * 1024 * 1024
TASK_VIEW_KEYS = {"gantt", "sequence", "copilot_latency", "review_feedback",
                  "timing_totals", "per_mode_usage"}
SOURCE_AVAILABILITY = {"source_root_unavailable", "selected_source_unavailable", "source_unavailable"}


def _helper(name):
    spec = importlib.util.spec_from_file_location("local_timing_" + name,
                                                Path(__file__).with_name(name + ".py"))
    result = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(result)
    return result


config_policy = _helper("resolve_timing_analysis_config")


def _ordinary_file(path, limit):
    path = Path(path)
    for parent in reversed(path.parents):
        if parent.is_symlink():
            raise ValueError("selected_input_symlink")
    entry = path.lstat()
    if not stat.S_ISREG(entry.st_mode):
        raise ValueError("selected_input_not_regular")
    if entry.st_size > limit:
        raise ValueError("selected_input_size_limit")
    return entry


def _read_text(path, limit=MAX_DOCUMENT):
    path = Path(path)
    entry = _ordinary_file(path, limit)
    flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0)
    with os.fdopen(os.open(path, flags), "rb") as source:
        opened = os.fstat(source.fileno())
        if (not stat.S_ISREG(opened.st_mode)
                or (opened.st_dev, opened.st_ino) != (entry.st_dev, entry.st_ino)):
            raise ValueError("selected_input_changed")
        contents = source.read(limit + 1)
    if len(contents) > limit:
        raise ValueError("selected_input_size_limit")
    return contents.decode("utf-8")


def _unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate_manifest_key")
        result[key] = value
    return result


def _read_manifest(path):
    return json.loads(_read_text(path, MAX_MANIFEST), object_pairs_hook=_unique_object)


def _visible(text):
    return _helper("validate_timing_analysis").visible_lines(text)


def _validate_log(text, slug):
    lines = _visible(text)
    titles = [line for line in lines if line.startswith("# Agent Task Turn Log:")]
    schemas = [line for line in lines if line.startswith("Schema:")]
    first = [line for line in lines if line.strip() and line != "\x00"][:2]
    expected = ["# Agent Task Turn Log: " + slug, "Schema: agent-task-turn-log/v1"]
    if first != expected or titles != expected[:1] or schemas != expected[1:]:
        raise ValueError("log_identity_mismatch")


def _timing_only(result, reason):
    return {**result, "status": "timing-only", "usage_status": "unavailable", "reason": reason}


def prepare(repository_root, slug, *, config=config_policy.DEFAULT_CONFIG,
            manifest=None, log=None, codex_roots=(), claude_roots=(),
            claude_runtime_roots=(), materialize=False,
            config_resolver=None, manifest_loader=None, log_loader=None, collector=None):
    """Resolve selection first; disabled views never open private evidence or sources."""
    policy = (config_resolver or config_policy.resolve)(config, materialize=materialize)
    effective = policy["effective_views"]
    keys = [key for key, value in effective.items() if value]
    result = {
        "schema": SCHEMA, "configuration": policy,
        "effective_views": effective, "selected_keys": keys,
        "selected_views": [config_policy.VIEW_FIELDS[key] for key in keys if key in TASK_VIEW_KEYS],
        "selected_extra_keys": [key for key in keys if key not in TASK_VIEW_KEYS],
        "task_artifact": None, "log_artifact": None, "usage": None,
    }
    if not policy["enabled"] or not keys:
        return {**result, "status": "skipped", "usage_status": "skipped",
                "reason": "no_enabled_views" if policy["enabled"] else "timing_analysis_disabled"}

    naming = _helper("resolve_artifact_names")
    repository = naming.repository_root(repository_root)
    task = naming.resolve_artifact(repository, "TASK", slug=slug)
    resolved_log = naming.resolve_artifact(repository, "LOG", slug=slug)
    log_path = ((repository / Path(log)).absolute() if log is not None
                else Path(resolved_log["absolute_path"]))
    if log_path != Path(resolved_log["absolute_path"]):
        raise ValueError("log_artifact_identity_mismatch")
    _validate_log((log_loader or _read_text)(log_path), slug)
    result["log_artifact"] = resolved_log["path"]
    task_path = Path(task["absolute_path"])
    try:
        _ordinary_file(task_path, MAX_DOCUMENT)
    except FileNotFoundError:
        return _timing_only(result, "task_artifact_unavailable")
    titles = [match[1] for line in _visible(_read_text(task_path))
              for match in [re.fullmatch(r"# Task Title: (.+)", line)] if match]
    if len(titles) != 1 or naming.normalize_slug(titles[0]) != slug:
        raise ValueError("task_artifact_identity_mismatch")
    result["task_artifact"] = task["path"]
    if manifest is None:
        return _timing_only(result, "binding_manifest_unavailable")
    try:
        evidence = (manifest_loader or _read_manifest)(Path(manifest))
    except FileNotFoundError:
        return _timing_only(result, "binding_manifest_unavailable")
    if not isinstance(evidence, dict) or evidence.get("task_artifact") != task["path"]:
        raise ValueError("manifest_task_identity_mismatch")
    collect = collector or _helper("collect_local_usage").collect
    try:
        result["usage"] = collect(evidence, codex_roots=codex_roots, claude_roots=claude_roots,
                                  claude_runtime_roots=claude_runtime_roots,
                                  task_evidence=log_path, task_identity={
                                      "repository_root": str(repository), "slug": slug,
                                      "artifact": task["path"]})
    except ValueError as error:
        if str(error) not in SOURCE_AVAILABILITY:
            raise
        return _timing_only(result, str(error))
    if not result["usage"].get("task_usage", {}).get("responses"):
        return _timing_only(result, "no_attributed_local_usage")
    return {**result, "status": "ready", "usage_status": "available", "reason": None}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repository-root", required=True, type=Path)
    parser.add_argument("--slug", required=True)
    parser.add_argument("--config", type=Path, default=config_policy.DEFAULT_CONFIG)
    parser.add_argument("--materialize", action="store_true")
    parser.add_argument("--log", type=Path)
    parser.add_argument("--manifest", type=Path)
    parser.add_argument("--codex-root", type=Path, action="append", default=[])
    parser.add_argument("--claude-root", type=Path, action="append", default=[])
    parser.add_argument("--claude-runtime-root", type=Path, action="append", default=[])
    args = parser.parse_args(argv)
    try:
        result = prepare(args.repository_root, args.slug, config=args.config,
                         materialize=args.materialize, log=args.log, manifest=args.manifest,
                         codex_roots=args.codex_root, claude_roots=args.claude_root,
                         claude_runtime_roots=args.claude_runtime_root)
    except (OSError, UnicodeError, ValueError, TypeError, KeyError, AttributeError):
        print("Local timing preparation failed: invalid, unavailable or conflicting evidence.", file=sys.stderr)
        return 1
    print(json.dumps(result, sort_keys=True, allow_nan=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
