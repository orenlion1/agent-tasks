#!/usr/bin/env python3
"""Archive the Claude Code statusline payload as originating-turn evidence.

Why this exists
---------------
Agent Tasks records the model and effort a lifecycle turn actually ran under
through Originating-Turn Capture. On Codex that evidence is already in the
session rollout. On Claude Code the host hands the same facts to the status
line and nowhere else, and the capture procedure may not install a hook or read
host settings to manufacture evidence. So the plugin ships this writer and the
operator decides whether to enable it.

What it does
------------
Read one statusline payload on stdin, store it byte-for-byte at

    ${CLAUDE_CONFIG_DIR:-~/.claude}/runtime/{session_id}/{prompt_id}.json

and print a short status line on stdout. `resolve_turn_runtime.py capture
--source-kind claude-statusline` then reads that file directly: it parses the
source with a single load and pins `source_line` to 1, so exactly one JSON
object per file is required, which is why the path is keyed by session and
prompt rather than appended to a log.

The first write for a turn wins. A status line re-runs on every host event, so
the file is created exclusively and later invocations for the same turn leave
it untouched. That keeps the evidence pinned to the turn's first observation
instead of drifting with a mid-turn control change.

Enabling it
-----------
Add one entry to Claude Code settings, pointing at this file's installed path:

    {"statusLine": {"type": "command", "command": "python3 <path to this file>"}}

The plugin never writes that setting. The installed path carries the plugin
version, so a plugin upgrade means re-pointing that single line.

Boundaries
----------
Stdin is untrusted. Identity values are accepted only as single safe path
segments, so nothing is ever written outside the configured root, and no
payload value reaches a shell. Evidence stays under the Claude configuration
directory with private permissions and never enters a repository; the snapshot
`capture` writes there keeps only its own allowlisted fields. Nothing is
echoed but a short derived status line.

Every failure path is a silent skip with exit status 0. A status line must
never fail the session it decorates, and absent evidence is already a case
capture handles by recording `unavailable`.
"""

import argparse
import json
import os
from pathlib import Path
import sys


RUNTIME_DIRECTORY = "runtime"
MAXIMUM_PAYLOAD_BYTES = 1 << 20
SAFE_SEGMENT = set("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789._-")
RESERVED_SEGMENTS = {"", ".", ".."}
DIRECTORY_MODE = 0o700
FILE_MODE = 0o600
FALLBACK_STATUS = "agent-tasks"


def configuration_root():
    value = os.environ.get("CLAUDE_CONFIG_DIR")
    return Path(value) if value else Path.home() / ".claude"


def safe_segment(value):
    """Accept an identity only as one path segment that cannot escape the root."""
    if not isinstance(value, str) or value in RESERVED_SEGMENTS:
        return None
    if set(value) - SAFE_SEGMENT:
        return None
    return value


def store(text, payload, root):
    """Write the payload verbatim, exactly once per session and prompt."""
    session = safe_segment(payload.get("session_id"))
    prompt = safe_segment(payload.get("prompt_id"))
    if session is None or prompt is None:
        return None
    # mkdir applies its mode only to the final component, so create each level
    # explicitly; an existing directory is left as the operator set it.
    runtime = root / RUNTIME_DIRECTORY
    runtime.mkdir(parents=True, exist_ok=True, mode=DIRECTORY_MODE)
    directory = runtime / session
    directory.mkdir(exist_ok=True, mode=DIRECTORY_MODE)
    destination = directory / f"{prompt}.json"
    try:
        handle = os.open(destination, os.O_WRONLY | os.O_CREAT | os.O_EXCL, FILE_MODE)
    except FileExistsError:
        return destination
    except OSError:
        return None
    with os.fdopen(handle, "w", encoding="utf-8") as stream:
        stream.write(text)
    return destination


def status(payload):
    """A short derived line; never the payload, never an identity."""
    if not isinstance(payload, dict):
        return FALLBACK_STATUS
    model = payload.get("model")
    name = model.get("display_name") if isinstance(model, dict) else None
    workspace = payload.get("workspace")
    directory = workspace.get("current_dir") if isinstance(workspace, dict) else None
    window = payload.get("context_window")
    used = window.get("used_percentage") if isinstance(window, dict) else None
    parts = [part for part in (
        name if isinstance(name, str) else None,
        Path(directory).name if isinstance(directory, str) and directory else None,
        f"{used:.0f}% context" if isinstance(used, (int, float)) else None,
    ) if part]
    return " · ".join(parts) if parts else FALLBACK_STATUS


def read_payload(stream):
    text = stream.read(MAXIMUM_PAYLOAD_BYTES + 1)
    if not text or len(text.encode("utf-8", "replace")) > MAXIMUM_PAYLOAD_BYTES:
        return None, None
    try:
        payload = json.loads(text)
    except (ValueError, RecursionError):
        return None, None
    return (text, payload) if isinstance(payload, dict) else (None, None)


def main(argv=None):
    argparse.ArgumentParser(
        prog="statusline_runtime_evidence.py", description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter).parse_args(argv)
    payload = None
    try:
        text, payload = read_payload(sys.stdin)
        if text is not None:
            store(text, payload, configuration_root())
    except Exception:  # a status line never fails the session it decorates
        pass  # a storage failure must not cost the operator their status line
    print(status(payload))
    return 0


if __name__ == "__main__":
    sys.exit(main())
