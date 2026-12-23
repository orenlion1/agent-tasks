#!/usr/bin/env bash
set -euo pipefail

for dependency in python3 git; do
  command -v "$dependency" >/dev/null || {
    echo "Missing dependency: $dependency" >&2
    exit 1
  }
done

python3 - "$@" <<'PY'
import argparse
from datetime import datetime
import json
import math
import os
import pathlib
import re
import subprocess
import sys
from urllib.parse import urlsplit
import uuid

parser = argparse.ArgumentParser(
    prog="worktree-conversations.sh",
    description="Display local root-conversation token usage for the current Git worktree/repo/branch.",
)
parser.add_argument("folder", nargs="?", default=os.getcwd())
parser.add_argument("session_date", nargs="?", default=datetime.now().strftime("%Y/%m/%d"),
                    help="local session-start directory date, YYYY/MM/DD (default: today)")
parser.add_argument("-o", "--output", choices=("table", "jsonl"), default="table")
args = parser.parse_args()
root = pathlib.Path(os.environ.get("CODEX_HOME", str(pathlib.Path.home() / ".codex"))) / "sessions" / args.session_date
folder = pathlib.Path(args.folder).resolve()

if not root.is_dir():
    sys.exit(f"Session directory does not exist: {root}")


def git(cwd, *arguments):
    result = subprocess.run(
        ["git", "-C", str(cwd), *arguments],
        capture_output=True, text=True, timeout=10,
    )
    if result.returncode:
        raise ValueError(f"git {' '.join(arguments)} failed")
    return result.stdout.strip()


def repository_identity(value):
    if not isinstance(value, str) or not value:
        raise ValueError("repository URL is missing")
    if "://" in value:
        parsed = urlsplit(value)
        host, name = parsed.hostname, parsed.path
    else:
        parsed = re.fullmatch(r"(?:[^@/]+@)?([^:/]+):(.+)", value)
        if not parsed:
            raise ValueError("repository URL must identify a remote host and path")
        host, name = parsed.groups()
    name = name.strip("/").removesuffix(".git")
    if not host or not name:
        raise ValueError("repository identity is missing")
    return host.lower(), name


try:
    worktree = pathlib.Path(git(folder, "rev-parse", "--show-toplevel")).resolve()
    branch = git(worktree, "symbolic-ref", "--quiet", "--short", "HEAD")
    repository = repository_identity(git(worktree, "remote", "get-url", "origin"))
except (ValueError, OSError, subprocess.TimeoutExpired) as error:
    sys.exit(f"Cannot resolve current Git folder/repo/branch: {error}")

print(f"Scope: {worktree} | {repository[1]} | {branch}", file=sys.stderr)
folder_matches = {}


def same_worktree(value):
    if not isinstance(value, str) or not pathlib.Path(value).is_absolute():
        return False
    try:
        cwd = pathlib.Path(value).resolve()
        if cwd != worktree and worktree not in cwd.parents:
            return False
        if cwd not in folder_matches:
            resolved_root = pathlib.Path(git(cwd, "rev-parse", "--show-toplevel")).resolve()
            folder_matches[cwd] = resolved_root == worktree
        return folder_matches[cwd]
    except (ValueError, OSError, subprocess.TimeoutExpired):
        return False


def token_value(mapping, key):
    value = mapping.get(key) if isinstance(mapping, dict) else None
    if isinstance(value, str) and re.fullmatch(r"[0-9]+", value):
        try:
            value = int(value)
        except ValueError:
            return None
    return value if type(value) is int and value >= 0 else None


def capacity_percent(tokens, window):
    if tokens is None or window is None or window <= 0:
        return None
    try:
        percent = tokens / window * 100
    except OverflowError:
        return None
    return percent if math.isfinite(percent) else None


def usage_row(path, conversation_id):
    info, timestamp = {}, None
    with path.open(encoding="utf-8") as stream:
        next(stream, None)
        for line in stream:
            try:
                record = json.loads(line)
            except ValueError:
                # An active transcript can end with a partially written line.
                continue
            if not isinstance(record, dict) or record.get("type") != "event_msg":
                continue
            payload = record.get("payload")
            if not isinstance(payload, dict) or payload.get("type") != "token_count":
                continue
            snapshot = payload.get("info")
            if isinstance(snapshot, dict):
                # These are cumulative snapshots; use one record, never sum them.
                info = snapshot
                timestamp = record.get("timestamp")
    totals = info.get("total_token_usage")
    last = info.get("last_token_usage")
    window = token_value(info, "model_context_window")
    last_input = token_value(last, "input_tokens")
    last_total = token_value(last, "total_tokens")
    return {
        "conversation_id": conversation_id,
        "input_tokens": token_value(totals, "input_tokens"),
        "output_tokens": token_value(totals, "output_tokens"),
        "cached_input_tokens": token_value(totals, "cached_input_tokens"),
        "total_tokens": token_value(totals, "total_tokens"),
        "model_context_window": window,
        "last_input_tokens": last_input,
        "last_total_tokens": last_total,
        "input_capacity_percent": capacity_percent(last_input, window),
        "total_capacity_percent": capacity_percent(last_total, window),
        "usage_timestamp": timestamp if isinstance(timestamp, str) else None,
        "local_path": str(path.resolve()),
    }


def print_table(rows):
    columns = [
        ("Conversation", "conversation_id"),
        ("Input", "input_tokens"),
        ("Output", "output_tokens"),
        ("Cached", "cached_input_tokens"),
        ("Total", "total_tokens"),
        ("Context window", "model_context_window"),
        ("Last input", "last_input_tokens"),
        ("Last total", "last_total_tokens"),
        ("Input %", "input_capacity_percent"),
        ("Capacity used %", "total_capacity_percent"),
    ]
    cells = []
    for row in rows:
        formatted = []
        for _, key in columns:
            value = row[key]
            if value is None:
                value = "unavailable"
            elif key.endswith("_percent"):
                value = f"{value:.1f}%"
            elif type(value) is int:
                value = f"{value:,}"
            formatted.append(value)
        cells.append(formatted)
    widths = [max(len(header), *(len(row[index]) for row in cells))
              for index, (header, _) in enumerate(columns)]
    print("  ".join(header.ljust(width) for (header, _), width in zip(columns, widths)))
    for row in cells:
        print("  ".join(value.ljust(width) if index == 0 else value.rjust(width)
                        for index, (value, width) in enumerate(zip(row, widths))))


rows = []
seen = set()
status = 0
for path in sorted(root.glob("*.jsonl")):
    try:
        with path.open(encoding="utf-8") as stream:
            first_line = stream.readline()
        record = json.loads(first_line)
        if not isinstance(record, dict):
            raise ValueError("record must be an object")
        if record.get("type") != "session_meta":
            continue
        metadata = record.get("payload")
        if not isinstance(metadata, dict):
            raise ValueError("metadata must be an object")
        if not same_worktree(metadata.get("cwd")):
            continue
        recorded_git = metadata.get("git")
        if not isinstance(recorded_git, dict):
            raise ValueError("Git metadata is missing")
        if recorded_git.get("branch") != branch:
            continue
        if repository_identity(recorded_git.get("repository_url")) != repository:
            continue
        source = metadata.get("source")
        if (metadata.get("thread_source") == "subagent" or source == "subagent"
                or isinstance(source, dict) and "subagent" in source):
            continue
        thread_id = metadata.get("id")
        session_id = metadata.get("session_id", metadata.get("id"))
        if not isinstance(thread_id, str) or not isinstance(session_id, str):
            raise ValueError("session ID must be a string")
        conversation_id = str(uuid.UUID(session_id))
        if str(uuid.UUID(thread_id)) != conversation_id:
            continue
    except (OSError, UnicodeError) as error:
        print(f"Cannot read local transcript {path}: {error}", file=sys.stderr)
        status = 1
        continue
    except (ValueError, KeyError, TypeError):
        print(f"Skipping invalid metadata: {path}", file=sys.stderr)
        continue
    if conversation_id not in seen:
        seen.add(conversation_id)
        try:
            rows.append(usage_row(path, conversation_id))
        except (OSError, UnicodeError) as error:
            print(f"Cannot read local usage {path}: {error}", file=sys.stderr)
            status = 1

if not rows:
    print("No matching local conversations.", file=sys.stderr)
elif args.output == "jsonl":
    for row in rows:
        print(json.dumps(row, ensure_ascii=False, separators=(",", ":"), allow_nan=False))
else:
    print_table(rows)

sys.exit(status)
PY
