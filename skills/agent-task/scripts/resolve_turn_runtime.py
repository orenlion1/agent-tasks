#!/usr/bin/env python3
r"""Capture allowlisted originating-turn metadata; project only saved snapshots.

Originating-turn capture procedure
---------------------------------
Capture before filling local Model/control fields. Capture is independent of
AgentO11y and telemetry. Do not read settings or infer values from a model name,
schema example, parent agent, unrelated session, or today's defaults. Observed
turn values already incorporate overrides. Native levels are not a conversion
algorithm: never calculate budget_tokens from an effort label or map Claude
effort into Codex reasoning effort.

1. Identify the exact originating host session and turn. Keep the host turn ID
   distinct from the Agent Tasks log's generated turn ID. Missing identity means
   unavailable evidence: record that reason directly, without inventing IDs.
   CODEX_THREAD_ID can locate the exact session JSONL under the active Codex
   home. Verify session_meta.id and the originating turn_context.turn_id; an
   observed Codex hook turn_id can supply it. Otherwise identify the originating
   invocation's observed boundary. Never pick the latest unrelated turn or guess
   from branch/cwd. The resolver selects exact identity, not a latest record.

2. Choose an existing local runtime evidence file and its adapter:
   codex-session (default for codex): session JSONL; reads turn_context.model and
   effort for the exact session and turn. Conflicting observations are unavailable.
   claude-statusline (default for claude-code): received statusline JSON; requires
   session_id and prompt_id, reading model.id, effort.level and thinking.enabled.
   Pass prompt_id as --turn-id. Missing prompt_id on older hosts or before first
   input never authorizes joining another prompt. Model scope is session: a
   per-request fallback can serve another model. This is not serving-model proof.
   claude-hook: received tool-context PreToolUse/PostToolUse/Stop/SubagentStop
   JSON with session_id, prompt_id and effort.level; model remains unavailable.
   Subagent hooks with agent_id are rejected: shared parent session/prompt IDs
   cannot prove child identity. Never copy parent controls into child records.
   claude-request: an observer envelope containing session_id, prompt_id, and
   request with observed model, thinking and output_config fields. This is an
   explicit adapter envelope, not a native hook schema. Supply only an actual
   observed originating request, never manufacture it from desired configuration.
   Preserve output_config.effort and manual thinking.budget_tokens as separate
   native controls. Opus 4.5 supports both together: retain both in the snapshot;
   manual-mode log/Jira rendering omits Effort under the existing display schema.
   Explicit zero remains zero. A fixture is not live
   request evidence. Model scope is request, rather than a response model claim.
   For requests with messages, supply their ordered role/output_config metadata
   and the empty content of effort-only system messages in the observer INPUT
   envelope for inspection; ordinary message bodies may be omitted. Only derived
   native controls enter snapshots, never messages or their content. A system
   output_config.effort activates at the next user
   message, persists, and supersedes top-level effort. A later pending change
   does not alter the current user turn. Malformed message controls make effort
   unavailable, never a fallback to stale top-level values. No message bodies
   enter snapshots or rendering. Model/beta compatibility is not inferred.

3. Choose a new sanitized supporting artifact, such as
   logs/RUNTIME-{slug}-{host-turn-id}.json. Capture creates it exclusively with
   private permissions; index it only after successful write. Only allowlisted
   metadata, provenance and fixed unavailable reasons may enter the repository.
   Never store raw transcripts, hook/statusline bodies, prompts, tool inputs,
   credentials or local source paths. Do not install hooks or change host settings
   as part of capture. Nonregular, missing or invalid evidence yields unavailable.

4. Render local log and Jira from the same saved snapshot with the same host,
   session and turn IDs; --host is required for capture and render. The Python
   load_snapshot API also requires the expected host. Formats log and jira emit
   identical metadata. Preserve
   field-specific unavailable reasons when other fields are observed. Missing
   evidence must not block the rest of logging; invalid saved captures or identity
   mismatches exit 2 and must not be projected. A retry or resume reads the existing
   verified snapshot; rendering never consults runtime evidence or current settings.

Set AGENT_TASK_SKILL_ROOT to the installed agent-task directory. HOST_SESSION_ID
and HOST_TURN_ID must come from observed metadata; for Claude, HOST_TURN_ID is its
prompt_id. CODING_HOST is codex or claude-code. Source variables name existing
local evidence files; RUNTIME_SNAPSHOT names the new sanitized artifact. Choose
the applicable capture command, then render both consumers:

  python3 "$AGENT_TASK_SKILL_ROOT/scripts/resolve_turn_runtime.py" capture \
    --host codex --session-id "$HOST_SESSION_ID" --turn-id "$HOST_TURN_ID" \
    --source "$CODEX_SESSION_FILE" --snapshot "$RUNTIME_SNAPSHOT"

  python3 "$AGENT_TASK_SKILL_ROOT/scripts/resolve_turn_runtime.py" capture \
    --host claude-code --source-kind claude-statusline \
    --session-id "$HOST_SESSION_ID" --turn-id "$HOST_TURN_ID" \
    --source "$CLAUDE_RUNTIME_INPUT" --snapshot "$RUNTIME_SNAPSHOT"

  python3 "$AGENT_TASK_SKILL_ROOT/scripts/resolve_turn_runtime.py" render \
    --snapshot "$RUNTIME_SNAPSHOT" --host "$CODING_HOST" \
    --session-id "$HOST_SESSION_ID" --turn-id "$HOST_TURN_ID" --format log

  python3 "$AGENT_TASK_SKILL_ROOT/scripts/resolve_turn_runtime.py" render \
    --snapshot "$RUNTIME_SNAPSHOT" --host "$CODING_HOST" \
    --session-id "$HOST_SESSION_ID" --turn-id "$HOST_TURN_ID" --format jira

Never backfill historical turns from today's settings. Corrections require
original-turn evidence and new append-only events/comments with provenance;
never rewrite earlier events, posted comments or the frozen snapshot. A later
runtime change is a new observation, not a mutation of the original capture.

Runtime contracts:
  https://learn.chatgpt.com/docs/app-server
  https://learn.chatgpt.com/docs/hooks
  https://code.claude.com/docs/en/statusline#available-data
  https://code.claude.com/docs/en/hooks#common-input-fields
  https://code.claude.com/docs/en/model-config
  https://platform.claude.com/docs/en/build-with-claude/effort#effort-with-thinking
  https://platform.claude.com/docs/en/build-with-claude/effort#per-message-effort-beta
"""

import argparse
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
import stat
import sys
import tempfile


SCHEMA = "agent-task-runtime/v1"
UNAVAILABLE = "unavailable"
KINDS = {"codex": {"codex-session"}, "claude-code": {"claude-statusline", "claude-hook", "claude-request"}}
EFFORTS = {"none", "minimal", "low", "medium", "high", "xhigh", "max", "ultra"}
CLAUDE_EFFORTS = {"low", "medium", "high", "xhigh", "max"}
SAFE_VALUE = re.compile(r"[A-Za-z0-9][A-Za-z0-9._:/@+-]{0,199}\Z")
SAFE_ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,199}\Z")
REASONS = {"missing_metadata", "invalid_metadata", "conflicting_metadata", "identity_mismatch",
           "missing_identity", "ambiguous_identity", "turn_not_found", "source_unavailable",
           "malformed_source", "source_too_large", "not_applicable"}
NATIVE_FIELDS = {"effort", "thinking_type", "thinking_enabled", "budget_tokens"}
MAX_SOURCE = 64 * 1024 * 1024
MAX_LINE = 2 * 1024 * 1024


class MetadataError(ValueError):
    """A fixed, non-sensitive reason safe for the command line."""


def identifier(value):
    return isinstance(value, str) and SAFE_ID.fullmatch(value) is not None


def model_value(value):
    return isinstance(value, str) and value != UNAVAILABLE and SAFE_VALUE.fullmatch(value) is not None


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise MetadataError("malformed_source")
        result[key] = value
    return result


def decode(text):
    try:
        return json.loads(text, object_pairs_hook=unique_object,
                          parse_constant=lambda value: (_ for _ in ()).throw(ValueError()))
    except (ValueError, RecursionError) as error:
        raise MetadataError("malformed_source") from error


def source_rows(source, jsonl):
    if source is None:
        raise MetadataError("source_unavailable")
    try:
        source = Path(source)
        if not stat.S_ISREG(source.stat().st_mode):
            raise MetadataError("source_unavailable")
        with source.open("r", encoding="utf-8") as stream:
            if not jsonl:
                text = stream.read(MAX_LINE + 1)
                if len(text) > MAX_LINE:
                    raise MetadataError("source_too_large")
                return [(1, decode(text))]
            rows, total = [], 0
            while True:
                line = stream.readline(MAX_LINE + 1)
                if not line:
                    return rows
                total += len(line)
                if len(line) > MAX_LINE or total > MAX_SOURCE:
                    raise MetadataError("source_too_large")
                row = decode(line)
                # Discard all content except runtime identity and turn context.
                if isinstance(row, dict) and row.get("type") in ("session_meta", "turn_context"):
                    rows.append((len(rows) + 1, row))
                else:
                    rows.append((len(rows) + 1, None))
    except MetadataError:
        raise
    except (OSError, ValueError, TypeError) as error:
        raise MetadataError("source_unavailable") from error


def unavailable(result, reason):
    result["unavailable"].update(model=reason, reasoning_effort=reason)
    if result["host"] == "claude-code":
        result["unavailable"]["reasoning_effort"] = "not_applicable"
        result["unavailable"]["effort"] = reason
    return result


def observe(result, field, values, valid, native=False):
    if any(value != values[0] or type(value) is not type(values[0]) for value in values[1:]):
        result["unavailable"][field] = "conflicting_metadata"
    elif values[0] is None:
        result["unavailable"][field] = "missing_metadata"
    elif not valid(values[0]):
        result["unavailable"][field] = "invalid_metadata"
    else:
        (result["native_reasoning"] if native else result)[field] = values[0]


def native_valid(field, value):
    if field == "effort":
        return isinstance(value, str) and value in CLAUDE_EFFORTS
    if field == "thinking_type":
        return isinstance(value, str) and value in {"adaptive", "enabled", "disabled"}
    if field == "thinking_enabled":
        return type(value) is bool
    return type(value) is int and 0 <= value <= 2**53 - 1


def request_effort(request):
    """Resolve observed controls through the latest user boundary, ignoring text."""
    config = request.get("output_config", {})
    if not isinstance(config, dict):
        raise MetadataError("invalid_metadata")
    active = config.get("effort")
    if "effort" in config and not native_valid("effort", active):
        raise MetadataError("invalid_metadata")
    messages = request.get("messages", [])
    if not isinstance(messages, list):
        raise MetadataError("invalid_metadata")
    pending = None
    for message in messages:
        if not isinstance(message, dict) or message.get("role") not in ("system", "user", "assistant"):
            raise MetadataError("invalid_metadata")
        if "output_config" in message:
            control = message["output_config"]
            if (message["role"] != "system" or message.get("content") not in ("", [])
                    or not isinstance(control, dict) or not native_valid("effort", control.get("effort"))):
                raise MetadataError("invalid_metadata")
            pending = control["effort"]
        if message["role"] == "user" and pending is not None:
            active, pending = pending, None
    return active


def resolve_claude(result, row):
    if not isinstance(row, dict):
        return unavailable(result, "malformed_source")
    if "agent_id" in row:
        return unavailable(result, "identity_mismatch")
    if row.get("session_id") is None or row.get("prompt_id") is None:
        return unavailable(result, "missing_identity")
    if row["session_id"] != result["session_id"] or row["prompt_id"] != result["turn_id"]:
        return unavailable(result, "identity_mismatch")
    kind = result["provenance"]["source_kind"]
    result["unavailable"]["reasoning_effort"] = "not_applicable"
    result["provenance"]["source_line"] = 1
    if kind == "claude-hook":
        if row.get("hook_event_name") not in ("PreToolUse", "PostToolUse", "Stop", "SubagentStop"):
            return unavailable(result, "invalid_metadata")
        result["unavailable"]["model"] = "missing_metadata"
        evidence = row
    elif kind == "claude-request":
        evidence = row.get("request")
        if not isinstance(evidence, dict):
            return unavailable(result, "malformed_source")
        result["provenance"]["model_scope"] = "request"
        observe(result, "model", [evidence.get("model")], model_value)
    else:
        evidence = row
        result["provenance"]["model_scope"] = "session"
        model = row.get("model")
        observe(result, "model", [model.get("id") if isinstance(model, dict) else model], model_value if isinstance(model, dict) else lambda _: False)
    if kind == "claude-request":
        try:
            value = request_effort(evidence)
        except MetadataError as error:
            result["unavailable"]["effort"] = str(error)
        else:
            observe(result, "effort", [value], lambda item: native_valid("effort", item), native=True)
    else:
        effort = evidence.get("effort")
        value = effort.get("level") if isinstance(effort, dict) else effort
        observe(result, "effort", [value], lambda item: isinstance(effort, dict) and native_valid("effort", item), native=True)
    thinking = evidence.get("thinking")
    if thinking is not None:
        if not isinstance(thinking, dict):
            result["unavailable"]["thinking_type" if kind == "claude-request" else "thinking_enabled"] = "invalid_metadata"
        else:
            names = {"type": "thinking_type", "budget_tokens": "budget_tokens"} if kind == "claude-request" else {"enabled": "thinking_enabled"}
            for key, field in names.items():
                if key in thinking:
                    valid = lambda item, name=field: native_valid(name, item)
                    if field == "budget_tokens" and thinking.get("type") != "enabled":
                        valid = lambda _: False
                    observe(result, field, [thinking[key]], valid, native=True)
    return result


def resolve(host, session_id, turn_id, source, source_kind=None):
    if not isinstance(host, str) or host not in KINDS or not identifier(session_id) or not identifier(turn_id):
        raise MetadataError("invalid_arguments")
    if source_kind is None:
        source_kind = "codex-session" if host == "codex" else "claude-statusline"
    if not isinstance(source_kind, str) or source_kind not in KINDS[host]:
        raise MetadataError("invalid_arguments")
    result = {"schema": SCHEMA, "host": host, "session_id": session_id, "turn_id": turn_id,
              "captured_at": datetime.now(timezone.utc).isoformat(), "model": UNAVAILABLE,
              "reasoning_effort": UNAVAILABLE, "native_reasoning": {}, "unavailable": {},
              "provenance": {"source_kind": source_kind, "source_line": None, "model_scope": UNAVAILABLE}}
    try:
        rows = source_rows(source, host == "codex")
    except MetadataError as error:
        return unavailable(result, str(error))
    if host != "codex":
        return resolve_claude(result, rows[0][1])
    sessions = [row.get("payload") for _, row in rows if row and row.get("type") == "session_meta"]
    if len(sessions) != 1:
        return unavailable(result, "ambiguous_identity" if sessions else "missing_identity")
    if isinstance(sessions[0], dict) and sessions[0].get("id") is None:
        return unavailable(result, "missing_identity")
    if not isinstance(sessions[0], dict) or sessions[0].get("id") != session_id:
        return unavailable(result, "identity_mismatch")
    contexts = [(number, row.get("payload")) for number, row in rows if row and row.get("type") == "turn_context"]
    if any(not isinstance(item, dict) for _, item in contexts):
        return unavailable(result, "malformed_source")
    matches = [(number, item) for number, item in contexts if item.get("turn_id") == turn_id]
    if not matches:
        return unavailable(result, "turn_not_found")
    result["provenance"].update(source_line=matches[0][0], model_scope="turn")
    observe(result, "model", [item.get("model") for _, item in matches], model_value)
    observe(result, "reasoning_effort", [item.get("effort") for _, item in matches],
            lambda value: isinstance(value, str) and value in EFFORTS)
    return result


def validate_snapshot(snapshot):
    fields = {"schema", "host", "session_id", "turn_id", "captured_at", "model", "reasoning_effort",
              "native_reasoning", "unavailable", "provenance"}
    if not isinstance(snapshot, dict) or set(snapshot) != fields or snapshot["schema"] != SCHEMA:
        raise MetadataError("invalid_snapshot")
    if not isinstance(snapshot["host"], str) or snapshot["host"] not in KINDS or not identifier(snapshot["session_id"]) or not identifier(snapshot["turn_id"]):
        raise MetadataError("invalid_snapshot")
    try:
        timestamp = datetime.fromisoformat(snapshot["captured_at"])
        if timestamp.utcoffset() is None:
            raise ValueError()
    except (TypeError, ValueError):
        raise MetadataError("invalid_snapshot") from None
    if snapshot["model"] != UNAVAILABLE and not model_value(snapshot["model"]):
        raise MetadataError("invalid_snapshot")
    if not isinstance(snapshot["reasoning_effort"], str) or snapshot["reasoning_effort"] not in EFFORTS | {UNAVAILABLE}:
        raise MetadataError("invalid_snapshot")
    native, reasons, provenance = (snapshot[key] for key in ("native_reasoning", "unavailable", "provenance"))
    if not isinstance(native, dict) or set(native) - NATIVE_FIELDS:
        raise MetadataError("invalid_snapshot")
    if any(not native_valid(field, value) for field, value in native.items()):
        raise MetadataError("invalid_snapshot")
    if snapshot["host"] == "codex" and native:
        raise MetadataError("invalid_snapshot")
    if snapshot["host"] == "claude-code" and snapshot["reasoning_effort"] != UNAVAILABLE:
        raise MetadataError("invalid_snapshot")
    if not isinstance(reasons, dict) or set(reasons) - (NATIVE_FIELDS | {"model", "reasoning_effort"}):
        raise MetadataError("invalid_snapshot")
    if any(not isinstance(value, str) or value not in REASONS for value in reasons.values()):
        raise MetadataError("invalid_snapshot")
    for field in ("model", "reasoning_effort"):
        if (snapshot[field] == UNAVAILABLE) != (field in reasons):
            raise MetadataError("invalid_snapshot")
    if any(field in reasons for field in native):
        raise MetadataError("invalid_snapshot")
    if snapshot["host"] == "claude-code" and "effort" not in native and "effort" not in reasons:
        raise MetadataError("invalid_snapshot")
    if not isinstance(provenance, dict) or set(provenance) != {"source_kind", "source_line", "model_scope"}:
        raise MetadataError("invalid_snapshot")
    if not isinstance(provenance["source_kind"], str) or provenance["source_kind"] not in KINDS[snapshot["host"]]:
        raise MetadataError("invalid_snapshot")
    if not isinstance(provenance["model_scope"], str) or provenance["model_scope"] not in {"turn", "session", "request", UNAVAILABLE}:
        raise MetadataError("invalid_snapshot")
    kind = provenance["source_kind"]
    scope = {"codex-session": "turn", "claude-statusline": "session",
             "claude-request": "request", "claude-hook": UNAVAILABLE}[kind]
    if provenance["model_scope"] not in {scope, UNAVAILABLE}:
        raise MetadataError("invalid_snapshot")
    if snapshot["model"] != UNAVAILABLE and (scope == UNAVAILABLE or provenance["model_scope"] != scope):
        raise MetadataError("invalid_snapshot")
    if kind == "claude-request":
        if "thinking_enabled" in native:
            raise MetadataError("invalid_snapshot")
        if "budget_tokens" in native and native.get("thinking_type") != "enabled":
            raise MetadataError("invalid_snapshot")
    elif set(native) - {"effort", "thinking_enabled"}:
        raise MetadataError("invalid_snapshot")
    line = provenance["source_line"]
    if line is not None and (type(line) is not int or line < 1):
        raise MetadataError("invalid_snapshot")
    if line is None and (snapshot["model"] != UNAVAILABLE or snapshot["reasoning_effort"] != UNAVAILABLE or native):
        raise MetadataError("invalid_snapshot")
    return snapshot


def save_snapshot(snapshot, path):
    validate_snapshot(snapshot)
    content = json.dumps(snapshot, sort_keys=True, indent=2) + "\n"
    try:
        path = Path(path)
        fd, temporary = tempfile.mkstemp(prefix=".runtime-metadata-", suffix=".tmp", dir=path.parent)
        try:
            try:
                stream = os.fdopen(fd, "w", encoding="utf-8")
            except BaseException:
                os.close(fd)
                raise
            with stream:
                stream.write(content)
                stream.flush()
                os.fsync(stream.fileno())
            # A same-directory hard link publishes only the complete file and
            # fails atomically if another writer already claimed the target.
            os.link(temporary, path)
        finally:
            os.unlink(temporary)
    except MetadataError:
        raise
    except (OSError, ValueError, TypeError) as error:
        raise MetadataError("snapshot_write_failed") from error


def load_snapshot(path, session_id, turn_id, host):
    if not isinstance(host, str) or host not in KINDS:
        raise MetadataError("invalid_arguments")
    try:
        path = Path(path)
        if not stat.S_ISREG(path.stat().st_mode):
            raise MetadataError("snapshot_read_failed")
        with path.open("r", encoding="utf-8") as stream:
            text = stream.read(65537)
        if len(text) > 65536:
            raise MetadataError("invalid_snapshot")
        snapshot = validate_snapshot(decode(text))
    except MetadataError:
        raise
    except (OSError, ValueError, TypeError) as error:
        raise MetadataError("snapshot_read_failed") from error
    if snapshot["session_id"] != session_id or snapshot["turn_id"] != turn_id or snapshot["host"] != host:
        raise MetadataError("snapshot_identity_mismatch")
    return snapshot


def render(snapshot, output_format="log"):
    validate_snapshot(snapshot)
    if output_format == "json":
        return json.dumps(snapshot, sort_keys=True, indent=2) + "\n"
    if output_format not in {"log", "jira"}:
        raise MetadataError("invalid_arguments")
    lines = [f'Model: {snapshot["model"]}', f'Reasoning Effort: {snapshot["reasoning_effort"]}']
    native = snapshot["native_reasoning"]
    if snapshot["host"] == "claude-code":
        if native.get("thinking_type") != "enabled":
            lines.append(f'Effort: {native.get("effort", UNAVAILABLE)}')
        for field, label in (("thinking_type", "Thinking Type"), ("thinking_enabled", "Thinking Enabled"), ("budget_tokens", "budget_tokens")):
            if field in native:
                lines.append(f"{label}: {json.dumps(native[field]) if type(native[field]) is bool else native[field]}")
    provenance = snapshot["provenance"]
    lines.append(f'Runtime Metadata: {provenance["source_kind"]}; session_id={snapshot["session_id"]}; '
                 f'turn_id={snapshot["turn_id"]}; model_scope={provenance["model_scope"]}; '
                 f'source_line={provenance["source_line"] or UNAVAILABLE}')
    if snapshot["unavailable"]:
        lines.append("Runtime Unavailable: " + "; ".join(f"{key}={value}" for key, value in sorted(snapshot["unavailable"].items())))
    return "\n".join(lines) + "\n"


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    modes = parser.add_subparsers(dest="command", required=True)
    for name in ("capture", "render"):
        command = modes.add_parser(name)
        command.add_argument("--session-id", required=True)
        command.add_argument("--turn-id", required=True, help="Codex turn_id or Claude prompt_id")
        command.add_argument("--snapshot", type=Path, required=True)
        command.add_argument("--host", choices=sorted(KINDS), required=True)
        if name == "capture":
            command.add_argument("--source", type=Path, required=True)
            command.add_argument("--source-kind", choices=sorted(set.union(*KINDS.values())))
        else:
            command.add_argument("--format", choices=("log", "jira", "json"), default="log")
    args = parser.parse_args(argv)
    try:
        if args.command == "capture":
            snapshot = resolve(args.host, args.session_id, args.turn_id, args.source, args.source_kind)
            save_snapshot(snapshot, args.snapshot)
            sys.stdout.write(render(snapshot, "json"))
        else:
            snapshot = load_snapshot(args.snapshot, args.session_id, args.turn_id, args.host)
            sys.stdout.write(render(snapshot, args.format))
        return 0
    except MetadataError as error:
        print(f"runtime_metadata_error: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
