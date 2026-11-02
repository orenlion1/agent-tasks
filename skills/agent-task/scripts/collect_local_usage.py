#!/usr/bin/env python3
"""Collect private local usage as sanitized, task-bound metadata (Python 3.8+).

collect(manifest, codex_roots=(), claude_roots=(), task_evidence=None) is the
library entry point; claude_runtime_roots adds the Claude Code statusline
evidence the operator opted in to writing, which is the only local source of
that host's context capacity. A manifest uses agent-task-local-usage-bindings/v1,
task_artifact, window {from,to}, exact bindings {host,thread_id,turn_id,proof},
and independent snapshots {host,thread_id,at,require_exact?}. task_command
proofs name a 1-based source_line and optional canonical record sha256.
Raw snapshots never grant task admission. phase_windows require observed raw
log Mode boundaries with matching task, turn and invocation IDs.

Discovery reads first-line identities across dates, then only selected root
and descendant files. Symlinks are not followed. Defaults bound discovery to
10,000 files, each selected session's statusline evidence to the same count,
each source to 64 MiB, each usage/identity line and statusline payload to
2 MiB, and output to 50,000 responses. Oversized nonusage content is discarded in bounded
chunks. Truncated final JSON lines are unavailable; malformed complete
lines, conflicting identities and conflicting response usage fail closed.
No source paths, prompts, tool arguments or credentials are returned.
"""

import argparse
from datetime import datetime, timezone
import hashlib
import importlib.util
import json
import math
from pathlib import Path
import re
import sys


SCHEMA = "agent-task-local-usage/v1"
BINDING_SCHEMA = "agent-task-local-usage-bindings/v1"
FIELDS = ("input_tokens", "cached_input_tokens", "cache_write_input_tokens",
          "output_tokens", "reasoning_output_tokens", "total_tokens")
ADDITIVE = ("input_tokens", "output_tokens", "cached_input_tokens", "total_tokens")
HOSTS = ("codex", "claude-code")
MAX_FILES = 10000
MAX_SOURCE = 64 * 1024 * 1024
MAX_LINE = 2 * 1024 * 1024
MAX_ROWS = 50000
IDENTIFIER = re.compile(r"[A-Za-z0-9_.-]{1,128}\Z")
STATUSLINE_OBSERVED_AT = "agent_task_observed_at"
STATUSLINE_SOURCE_LINE = 1  # one payload per file, as the capture adapter requires


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def _helper(name):
    spec = importlib.util.spec_from_file_location("local_usage_" + name,
                                                Path(__file__).with_name(name + ".py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _task_artifact(artifact, task_identity):
    if task_identity is None:
        require(isinstance(artifact, str) and re.fullmatch(r"docs/tasks/TASK-[A-Za-z0-9_-]+\.md", artifact),
                "invalid_task_artifact")
        return artifact
    require(isinstance(task_identity, dict) and set(task_identity) == {"repository_root", "slug", "artifact"},
            "invalid_task_identity")
    try:
        resolved = _helper("resolve_artifact_names").resolve_artifact(
            task_identity["repository_root"], "TASK", slug=task_identity["slug"])
    except (OSError, ValueError, TypeError, AttributeError):
        raise ValueError("invalid_task_identity") from None
    require(artifact == task_identity["artifact"] == resolved["path"], "task_artifact_identity_mismatch")
    return artifact


def identifier(value):
    require(isinstance(value, str) and IDENTIFIER.fullmatch(value), "invalid_identity")
    return value


def instant(value):
    try:
        result = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except (AttributeError, TypeError, ValueError):
        raise ValueError("invalid_timestamp") from None
    require(result.utcoffset() is not None, "timestamp_timezone_required")
    return result.astimezone(timezone.utc)


def record_digest(record):
    return hashlib.sha256(json.dumps(record, sort_keys=True, separators=(",", ":"),
                                    ensure_ascii=True).encode()).hexdigest()


def count(value):
    if value is None:
        return None
    if isinstance(value, str) and re.fullmatch(r"[0-9]{1,20}", value):
        value = int(value)
    require(type(value) is int and value >= 0, "invalid_usage_count")
    return value


def usage(mapping):
    require(mapping is None or isinstance(mapping, dict), "invalid_usage_structure")
    result = {key: count((mapping or {}).get(key)) for key in FIELDS}
    if result["cached_input_tokens"] is not None and result["input_tokens"] is not None:
        require(result["cached_input_tokens"] <= result["input_tokens"], "invalid_cached_partition")
    if result["reasoning_output_tokens"] is not None and result["output_tokens"] is not None:
        require(result["reasoning_output_tokens"] <= result["output_tokens"], "invalid_reasoning_partition")
    if all(result[key] is not None for key in ("input_tokens", "output_tokens", "total_tokens")):
        require(result["input_tokens"] + result["output_tokens"] == result["total_tokens"],
                "invalid_usage_total")
    return result


def totals(rows):
    return {key: sum(row["usage"][key] for row in rows)
            if rows and all(row["usage"][key] is not None for row in rows) else None for key in FIELDS}


def _last_usage(info):
    try:
        return usage(info.get("last_token_usage"))
    except ValueError:
        # Compaction context notifications may carry a context total with zero
        # input/output; they are not a valid last-request usage population.
        return None


def context(info):
    info = info if isinstance(info, dict) else {}
    try:
        window = count(info.get("model_context_window"))
    except ValueError:
        window = None
    window = window if window and window > 0 else None
    observed_last = _last_usage(info)
    last_mapping = info.get("last_token_usage")
    last_mapping = last_mapping if isinstance(last_mapping, dict) else {}
    # Preserve directly observed capacity counters separately from valid
    # request usage. A compaction context total need not equal input+output.
    last = {}
    for key in ("input_tokens", "total_tokens"):
        try:
            last[key] = count(last_mapping.get(key))
        except ValueError:
            last[key] = None
    result = {"model_context_window": window, "last_input_tokens": last["input_tokens"],
              "last_total_tokens": last["total_tokens"]}
    for field, value in (("input_capacity_percent", last["input_tokens"]),
                         ("total_capacity_percent", last["total_tokens"])):
        try:
            percent = value * 100 / window if value is not None and window else None
        except OverflowError:
            percent = None
        result[field] = percent if percent is None or math.isfinite(percent) else None
    result["context_unavailable"] = {
        key: "missing_or_nonpositive_context_window" if key == "model_context_window"
        else "missing_valid_last_request_or_context_window"
        for key, value in result.items() if value is None}
    result["request_usage_valid"] = observed_last is not None and any(value is not None for value in observed_last.values())
    result["context_semantics"] = ("latest-request-usage" if result["request_usage_valid"]
                                   else "context-only-counter" if last_mapping else "unavailable")
    return result


def _parent(metadata):
    direct = metadata.get("parent_thread_id")
    nested = metadata.get("source", {})
    if isinstance(nested, dict):
        nested = nested.get("subagent", {})
        nested = nested.get("thread_spawn", {}) if isinstance(nested, dict) else {}
        nested = nested.get("parent_thread_id") if isinstance(nested, dict) else None
    else:
        nested = None
    require(not (direct and nested and direct != nested), "conflicting_parent_identity")
    return identifier(direct or nested) if direct or nested else None


def _index(roots, host, max_files):
    sources, metadata, seen = {}, {}, set()
    for root in roots:
        root = Path(root)
        require(root.is_dir() and not root.is_symlink(), "source_root_unavailable")
        # macOS /var and /tmp are OS aliases; inspect descendants under the
        # resolved root while still refusing transcript-directory symlinks.
        root = root.resolve()
        for path in sorted(root.rglob("*.jsonl")):
            if path.is_symlink() or any(part.is_symlink() for part in path.parents):
                continue
            resolved = path.resolve()
            if resolved in seen:
                continue
            seen.add(resolved)
            require(len(seen) <= max_files, "discovery_limit_exceeded")
            try:
                with path.open("rb") as stream:
                    first = stream.readline(MAX_LINE + 1)
                if len(first) > MAX_LINE:
                    continue
                record = json.loads(first)
            except (OSError, ValueError, UnicodeError):
                continue
            if not isinstance(record, dict):
                continue
            if host == "codex":
                if record.get("type") != "session_meta" or not isinstance(record.get("payload"), dict):
                    continue
                meta = record["payload"]
                thread = meta.get("id")
            else:
                meta = record
                thread = record.get("sessionId", record.get("session_id"))
            if not isinstance(thread, str) or not IDENTIFIER.fullmatch(thread):
                continue
            parent = _parent(meta) if host == "codex" else None
            child = host == "codex" and (parent is not None or meta.get("thread_source") == "subagent"
                                        or meta.get("source") == "subagent"
                                        or isinstance(meta.get("source"), dict) and "subagent" in meta["source"])
            if thread in metadata:
                require(metadata[thread]["parent"] == parent and metadata[thread]["is_child"] == child,
                        "conflicting_source_identity")
            metadata[thread] = {"parent": parent, "is_child": child}
            sources.setdefault(thread, []).append(path)
    return sources, metadata, len(seen)


def _object(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, "duplicate_source_key")
        result[key] = value
    return result


def _read(path):
    try:
        require(path.stat().st_size <= MAX_SOURCE, "source_size_limit_exceeded")
        with path.open("rb") as stream:
            number, bytes_read = 0, 0
            while True:
                raw = stream.readline(MAX_LINE + 1)
                if not raw:
                    break
                bytes_read += len(raw)
                require(bytes_read <= MAX_SOURCE, "source_size_limit_exceeded")
                number += 1
                oversized = len(raw) > MAX_LINE
                if len(raw) > MAX_LINE:
                    # Parse the bounded full record to inspect the true root
                    # discriminator; a type string inside content cannot admit
                    # an oversized identity or usage record.
                    chunks = [raw]
                    while raw and not raw.endswith(b"\n"):
                        raw = stream.readline(MAX_LINE + 1)
                        bytes_read += len(raw)
                        require(bytes_read <= MAX_SOURCE, "source_size_limit_exceeded")
                        chunks.append(raw)
                    raw = b"".join(chunks)
                try:
                    record = json.loads(raw, object_pairs_hook=_object)
                except (json.JSONDecodeError, UnicodeError):
                    if not raw.endswith(b"\n"):
                        return
                    raise ValueError("malformed_source") from None
                require(isinstance(record, dict), "malformed_source")
                if oversized:
                    require(record.get("type") in ("response_item", "world_state", "inter_agent_communication_metadata"),
                            "source_line_limit_exceeded")
                    at = record.get("timestamp")
                    if at is not None:
                        instant(at)
                    yield number, {"type": "unavailable_source_record", "reason": "oversized_content_record", "timestamp": at}
                    continue
                yield number, record
    except OSError:
        raise ValueError("source_unavailable") from None


def _codex(paths, thread):
    records, turns, native, snapshots, compactions, gaps = [], {}, [], [], set(), []
    for path in paths:
        active, previous_response, forked_from = None, None, None
        for number, record in _read(path):
            payload = record.get("payload")
            payload = payload if isinstance(payload, dict) else {}
            kind = record.get("type")
            if kind == "unavailable_source_record":
                gaps.append({"reason": record["reason"], "source_line": number, "observed_at": record.get("timestamp")})
            if kind == "session_meta":
                if number == 1:
                    require(payload.get("id") == thread, "conflicting_source_identity")
                    if (payload.get("forked_from_id") == _parent(payload)
                            and type(payload.get("subagent_history_start_ordinal")) is int):
                        forked_from = payload.get("forked_from_id")
                else:
                    require(payload.get("id") == thread or payload.get("id") == forked_from,
                            "conflicting_source_identity")
            if kind == "event_msg" and payload.get("type") == "task_started":
                active = identifier(payload.get("turn_id"))
                attribution = payload.get("turn_attribution", {})
                attribution = attribution if isinstance(attribution, dict) else {}
                boundary = {"root_turn": payload.get("root_turn_id", active),
                            "parent_turn": attribution.get("parent_turn_id", payload.get("parent_turn_id")),
                            "at": record.get("timestamp"), "line": number}
                if active in turns:
                    require(all(turns[active][key] == boundary[key] for key in ("root_turn", "parent_turn")),
                            "conflicting_turn_identity")
                else:
                    turns[active] = boundary
            elif kind == "turn_context":
                active = identifier(payload.get("turn_id"))
            records.append((number, record, active))
            if kind == "token_usage_record":
                if payload.get("thread_id") != thread:
                    continue
                entry = {"host": "codex", "thread_id": thread,
                         "session_id": identifier(payload.get("session_id")),
                         "turn_id": identifier(payload.get("turn_id")),
                         "root_turn_id": identifier(payload.get("root_turn_id")),
                         "response_id": identifier(payload.get("response_id")),
                         "observed_at": record.get("timestamp"), "usage": usage(payload.get("usage")),
                         "turn_cumulative_usage": usage(payload.get("turn_token_usage")) if payload.get("turn_token_usage") is not None else None,
                         "thread_cumulative_usage": usage(payload.get("thread_token_usage")) if payload.get("thread_token_usage") is not None else None,
                         "source_kind": "codex-native-response", "source_line": number,
                         "record_sha256": record_digest(record), "is_compaction": False,
                         "phase_id": None, "step_id": None, "started_at": payload.get("started_at"),
                         **context(None)}
                instant(entry["observed_at"])
                if entry["started_at"] is not None:
                    require(instant(entry["started_at"]) <= instant(entry["observed_at"]),
                            "invalid_response_boundary")
                native.append(entry)
                previous_response = entry
            elif kind == "compacted":
                response = payload.get("compaction_response_id")
                if isinstance(response, str):
                    compactions.add(response)
            elif kind == "event_msg" and payload.get("type") == "token_count":
                info = payload.get("info")
                if not isinstance(info, dict):
                    continue
                snapshot = {"turn_id": active, "at": record.get("timestamp"), "source_line": number,
                            "record_sha256": record_digest(record), "usage": usage(info.get("total_token_usage")),
                            "info": info}
                instant(snapshot["at"])
                snapshots.append(snapshot)
                if (previous_response and previous_response.get("usage_timestamp") is None
                        and previous_response["turn_id"] == active
                        and _last_usage(info) == previous_response["usage"]):
                    previous_response.update(context(info), usage_timestamp=snapshot["at"],
                                             context_source_line=number)
    for entry in native:
        entry["is_compaction"] = entry["response_id"] in compactions
    return {"records": records, "turns": turns, "native": native, "snapshots": snapshots, "gaps": gaps}


def _claude_usage(mapping):
    mapping = mapping if isinstance(mapping, dict) else {}
    parts = [count(mapping.get(key)) for key in
             ("input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens")]
    input_tokens = sum(parts) if all(value is not None for value in parts) else None
    output_tokens = count(mapping.get("output_tokens"))
    details = mapping.get("output_tokens_details", {})
    details = details if isinstance(details, dict) else {}
    return usage({"input_tokens": input_tokens, "cached_input_tokens": parts[2],
                  "cache_write_input_tokens": parts[1], "output_tokens": output_tokens,
                  "reasoning_output_tokens": count(details.get("thinking_tokens")),
                  "total_tokens": input_tokens + output_tokens
                  if input_tokens is not None and output_tokens is not None else None})


def _claude_tool_results(message):
    content = message.get("content") if isinstance(message, dict) else None
    return (isinstance(message, dict) and message.get("role") == "user"
            and isinstance(content, list) and bool(content)
            and all(isinstance(block, dict) and block.get("type") == "tool_result"
                    and isinstance(block.get("tool_use_id"), str)
                    and IDENTIFIER.fullmatch(block["tool_use_id"]) for block in content))


def _statusline_context(payload):
    """Read one captured statusline payload as a context observation."""
    window = payload.get("context_window")
    require(isinstance(window, dict), "invalid_statusline_context")
    observed = _claude_usage(window.get("current_usage"))
    require(any(value is not None for value in observed.values()), "invalid_statusline_context")
    # The host states the same request twice, as components and as totals.
    # Agreement is what proves both describe one request; a disagreement means
    # the payload cannot be read, never that one side may be preferred.
    for field, reported in (("input_tokens", window.get("total_input_tokens")),
                            ("output_tokens", window.get("total_output_tokens"))):
        if reported is not None:
            require(observed[field] == count(reported), "conflicting_statusline_usage")
    return {"model_context_window": window.get("context_window_size"),
            "last_token_usage": observed}


def _statusline_evidence(roots, thread, max_files):
    """Collect the opted-in statusline payloads this session's operator stored."""
    found = []
    for root in roots:
        root = Path(root)
        require(root.is_dir() and not root.is_symlink(), "source_root_unavailable")
        # An identity has already passed IDENTIFIER, which admits no separator,
        # so a session name can only ever address one child of this root.
        directory = root.resolve() / thread
        if not directory.is_dir() or directory.is_symlink():
            continue
        for path in sorted(directory.glob("*.json")):
            if path.is_symlink() or not path.is_file():
                continue
            require(len(found) < max_files, "discovery_limit_exceeded")
            try:
                require(path.stat().st_size <= MAX_LINE, "source_size_limit_exceeded")
                payload = json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=_object)
            except (OSError, UnicodeError, json.JSONDecodeError):
                payload = None
            found.append(payload if isinstance(payload, dict) else None)
    return found


def _statusline_turn(payload, thread, prompts):
    """Resolve the one bound turn a payload observes, or why it resolves to none."""
    if payload is None:
        return None, None, "statusline_evidence_unreadable"
    if payload.get("session_id") != thread:
        # Evidence names the session it came from; a file under another
        # session's directory is misplaced, not a second observation.
        return None, None, "statusline_evidence_identity_mismatch"
    try:
        instant(payload.get(STATUSLINE_OBSERVED_AT))
    except ValueError:
        # Evidence a writer stored before it recorded its own clock cannot be
        # placed in a workflow window, and is never dated from now instead.
        return None, None, "statusline_observation_time_unavailable"
    at = payload[STATUSLINE_OBSERVED_AT]
    prompt = payload.get("prompt_id")
    turns = prompts.get(prompt, ()) if isinstance(prompt, str) else ()
    if len(turns) != 1:
        return None, at, "statusline_turn_unresolved" if not turns else "statusline_turn_ambiguous"
    return next(iter(turns)), at, None


def _statusline_snapshots(evidence, thread, prompts):
    """Turn each payload into one observation, or name why it cannot be one."""
    snapshots, gaps = [], []
    for payload in evidence:
        turn, at, reason = _statusline_turn(payload, thread, prompts)
        if reason is not None:
            gaps.append({"reason": reason, "source_line": STATUSLINE_SOURCE_LINE, "observed_at": at})
            continue
        info = _statusline_context(payload)
        snapshots.append({"turn_id": turn, "at": at, "source_line": STATUSLINE_SOURCE_LINE,
                          "record_sha256": record_digest(payload),
                          "usage": usage(info["last_token_usage"]), "info": info})
    return snapshots, gaps


def _claude(paths, thread, evidence=()):
    records, nodes, native, prompts = [], {}, [], {}
    for path in paths:
        for number, record in _read(path):
            if record.get("sessionId", record.get("session_id")) != thread:
                continue
            role, uuid = record.get("type"), record.get("uuid")
            if not isinstance(uuid, str):
                continue
            parent = record.get("parentUuid")
            if role not in ("user", "assistant"):
                # Claude Code interposes context envelopes, such as attachment records, between a
                # human turn and the responses it produced. An envelope is never a turn and can
                # never prove a binding, but a lineage walk that stops at one never reaches the
                # turn, so link through it. An unusable identity is skipped rather than fatal:
                # the chain then breaks and the usage stays unattributed instead of discarded.
                if not IDENTIFIER.fullmatch(uuid) or not (parent is None or isinstance(parent, str)):
                    continue
                link = {"role": None, "parent": parent, "human_turn": False}
                require(uuid not in nodes or nodes[uuid] == link, "conflicting_message_identity")
                nodes[uuid] = link
                continue
            identifier(uuid)
            message = record.get("message", {})
            pure_tool_results = role == "user" and _claude_tool_results(message)
            # Claude transports tool results in user envelopes. Only a nonempty
            # list of identified tool-result blocks continues the existing turn;
            # text, mixed content and ambiguous envelopes remain user barriers.
            node = {"role": role, "parent": parent, "human_turn": role == "user" and not pure_tool_results}
            require(uuid not in nodes or nodes[uuid] == node, "conflicting_message_identity")
            nodes[uuid] = node
            records.append((number, record, uuid))
            if node["human_turn"]:
                # The host stamps every record of a turn with its prompt
                # identity; only the turn's own barrier can carry an observation.
                prompt = record.get("promptId")
                if isinstance(prompt, str) and IDENTIFIER.fullmatch(prompt):
                    prompts.setdefault(prompt, set()).add(uuid)
            if role != "assistant" or not isinstance(message, dict) or not isinstance(message.get("usage"), dict):
                continue
            response_id = message.get("id") or record.get("requestId")
            require(response_id is not None, "missing_response_identity")
            native.append({"host": "claude-code", "thread_id": thread, "session_id": thread,
                           "turn_id": None, "root_turn_id": None, "response_id": identifier(response_id),
                           "message_uuid": uuid, "observed_at": record.get("timestamp"),
                           "usage": _claude_usage(message["usage"]), "source_kind": "claude-assistant-usage",
                           "source_line": number, "record_sha256": record_digest(record),
                           "is_compaction": False, "phase_id": None, "step_id": None,
                           "started_at": None, **context(None)})
    for entry in native:
        node, seen = entry["message_uuid"], set()
        while node in nodes:
            require(node not in seen, "cyclic_message_lineage")
            seen.add(node)
            if nodes[node]["human_turn"]:
                entry["turn_id"] = entry["root_turn_id"] = node
                break
            node = nodes[node]["parent"]
        instant(entry["observed_at"])
    snapshots, gaps = _statusline_snapshots(evidence, thread, prompts)
    return {"records": records, "turns": {}, "native": native,
            "snapshots": snapshots, "gaps": gaps}


def _text(record, host):
    payload = record.get("payload", {}) if host == "codex" else record.get("message", {})
    require(isinstance(payload, dict) and payload.get("role") == "user", "invalid_task_proof")
    if host == "claude-code":
        require(not _claude_tool_results(payload), "tool_result_not_task_proof")
    content = payload.get("content")
    text_types = {"text", "input_text"} if host == "codex" else {"text"}
    text = content if isinstance(content, str) else "\n".join(
        part.get("text", "") for part in content or [] if isinstance(part, dict)
        and part.get("type") in text_types and isinstance(part.get("text"), str))
    require(not re.search(r"#\s*AGENTS\.md|<INSTRUCTIONS>|<environment_context>|<system>|<developer>",
                          text, re.I), "injected_policy_not_task_proof")
    return text


def _direct_task_command(text, task_artifact):
    """Recognize one direct instruction, never an artifact/mode mention in prose."""
    # Freeform requests need independent verified contribution evidence. Restrict this
    # proof kind to a whole single-line command and known affirmative delivery suffixes.
    command = (
        r"(?:(?:@Agent-Tasks|\$agent-tasks:agent-task|\$agent-task)[ \t]+)?"
        + re.escape(task_artifact)
        + r"[ \t]+(?:build-all|timing-analysis|init|spec|plan|ship)[ \t]*"
        + r"(?:;[ \t]*push and merge[ \t]*)?"
        + r"(?:;[ \t]*run release it skill[ \t]*)?"
    )
    return re.fullmatch(command, text) is not None


def _verify_binding(binding, data, task_artifact):
    proof = binding.get("proof", {})
    require(isinstance(proof, dict) and proof.get("kind") == "task_command", "unsupported_task_proof")
    line = proof.get("source_line")
    require(type(line) is int and line > 0, "invalid_task_proof")
    matches = []
    for number, record, active in data["records"]:
        if number != line or active != binding["turn_id"]:
            continue
        if proof.get("sha256") is not None and record_digest(record) != proof["sha256"]:
            continue
        text = _text(record, binding["host"])
        if _direct_task_command(text, task_artifact):
            matches.append(record_digest(record))
    require(len(set(matches)) == 1, "task_binding_not_proven")
    return {"kind": "task_command", "source_line": line, "record_sha256": matches[0]}


def _unique(rows):
    result = {}
    keys = ("host", "thread_id", "session_id", "turn_id", "root_turn_id", "response_id", "usage")
    for row in sorted(rows, key=lambda item: (instant(item["observed_at"]), item["source_line"])):
        key = (row["host"], row["thread_id"], row["response_id"])
        previous = result.get(key)
        if previous is not None:
            require(all(previous[field] == row[field] for field in keys), "conflicting_response_usage")
            require(row["host"] == "claude-code" or previous["observed_at"] == row["observed_at"],
                    "conflicting_response_timestamp")
            if row["host"] == "codex" and row["source_kind"] == "codex-native-response":
                require(all(previous.get(field) == row.get(field) for field in
                            ("turn_cumulative_usage", "thread_cumulative_usage")), "conflicting_native_counter")
            if previous.get("usage_timestamp") is None and row.get("usage_timestamp") is not None:
                result[key] = row
        else:
            result[key] = row
    return list(result.values())


def _counter_issues(rows):
    """Check observed counters without adding them to per-response usage."""
    previous, issues = {}, []
    for row in _unique(rows):
        for field in ("turn_cumulative_usage", "thread_cumulative_usage"):
            current = row.get(field)
            if current is None:
                continue
            key = (row["thread_id"], row["turn_id"] if field.startswith("turn_") else None, field)
            prior = previous.get(key)
            reset = prior is not None and any(current[key] is not None and prior[key] is not None
                                             and current[key] < prior[key] for key in FIELDS)
            gap = False
            for metric in FIELDS:
                value, increment = current[metric], row["usage"][metric]
                if value is None or increment is None:
                    continue
                require(value >= increment, "native_counter_smaller_than_response")
                if prior is not None and prior[metric] is not None:
                    delta = value - prior[metric]
                    if not reset:
                        require(delta >= increment, "native_counter_increment_conflict")
                        gap = gap or delta > increment
                elif value > increment:
                    gap = True
            if reset or gap:
                issues.append({"host": "codex", "thread_id": row["thread_id"], "turn_id": row["turn_id"],
                               "response_id": row["response_id"], "counter": field,
                               "reason": "native_counter_reset" if reset else "native_counter_observation_gap",
                               "observed_at": row["observed_at"]})
            previous[key] = current
    return issues


def _legacy(data, thread, admitted, exclusions):
    native_turns = {row["turn_id"] for row in data["native"]}
    seen, previous, result = set(), None, []
    for snapshot in sorted(data["snapshots"], key=lambda item: (instant(item["at"]), item["source_line"])):
        digest = snapshot["record_sha256"]
        if digest in seen:
            continue
        seen.add(digest)
        turn = snapshot["turn_id"]
        binding = admitted.get(("codex", thread, turn))
        if previous is not None and snapshot["usage"] == previous["usage"]:
            previous = snapshot
            continue
        if binding and turn not in native_turns:
            boundary = data["turns"].get(turn, {})
            same_scope = previous is not None and (previous["turn_id"] == turn or
                         previous["at"] == boundary.get("at"))
            complete = previous is not None and all(previous["usage"][key] is not None
                                                     and snapshot["usage"][key] is not None for key in FIELDS)
            delta = {key: snapshot["usage"][key] - previous["usage"][key] for key in FIELDS} if complete else None
            if not same_scope or delta is None:
                exclusions.append({"host": "codex", "thread_id": thread, "turn_id": turn,
                                   "reason": "legacy_baseline_unavailable"})
            elif any(value < 0 for value in delta.values()):
                exclusions.append({"host": "codex", "thread_id": thread, "turn_id": turn,
                                   "reason": "legacy_counter_reset"})
            else:
                result.append({"host": "codex", "thread_id": thread, "session_id": binding["root_thread"],
                               "turn_id": turn, "root_turn_id": binding["root_turn"],
                               "response_id": "legacy-" + digest[:32], "observed_at": snapshot["at"],
                               "usage": usage(delta), "source_kind": "codex-legacy-counter-delta",
                               "source_line": snapshot["source_line"], "record_sha256": digest,
                               "is_compaction": False, "phase_id": None, "step_id": None, "started_at": None,
                               "usage_timestamp": snapshot["at"], **context(snapshot["info"])})
        previous = snapshot
    return result


def _raw_snapshot(request, data, metadata):
    require(not metadata["is_child"], "raw_snapshot_requires_root_thread")
    cutoff = instant(request["at"])
    candidates = [row for row in data["snapshots"] if instant(row["at"]) <= cutoff]
    if request["host"] == "codex":
        require(candidates, "raw_snapshot_unavailable")
        chosen = max(candidates, key=lambda row: (instant(row["at"]), row["source_line"]))
        same_time = [row for row in candidates if instant(row["at"]) == instant(chosen["at"])]
        require(all(row["usage"] == chosen["usage"] and context(row["info"]) == context(chosen["info"])
                    for row in same_time), "conflicting_raw_snapshot")
        if request.get("require_exact"):
            require(instant(chosen["at"]) == cutoff, "exact_raw_snapshot_unavailable")
        return {"host": "codex", "conversation_id": request["thread_id"], **chosen["usage"],
                **context(chosen["info"]), "usage_timestamp": chosen["at"], "cutoff": request["at"],
                "source_kind": "codex-legacy-cumulative-snapshot", "source_line": chosen["source_line"],
                "record_sha256": chosen["record_sha256"], "population": "raw-root-snapshot"}
    rows = _unique([row for row in data["native"] if instant(row["observed_at"]) <= cutoff])
    require(rows, "raw_snapshot_unavailable")
    chosen = rows[-1]
    if request.get("require_exact"):
        require(instant(chosen["observed_at"]) == cutoff, "exact_raw_snapshot_unavailable")
    return {"host": "claude-code", "conversation_id": request["thread_id"], **totals(rows),
            **context(None), "usage_timestamp": chosen["observed_at"], "cutoff": request["at"],
            "source_kind": "claude-observed-assistant-aggregate", "source_line": chosen["source_line"],
            "record_sha256": chosen["record_sha256"], "population": "raw-root-snapshot"}


def _raw_log_lines(text):
    validator = _helper("validate_timing_analysis")
    visible, derived, in_turn = {}, False, False
    for number, line in enumerate(validator.visible_lines(text), 1):
        if line.strip() == "<!-- agent-task-timing-analysis:start -->":
            derived = True
        elif line.strip() == "<!-- agent-task-timing-analysis:end -->":
            derived = False
        elif not derived and line != validator.HIDDEN:
            if re.match(r"^#{1,2} ", line):
                in_turn = line.startswith("## Turn:")
            if in_turn and not line.startswith(">"):
                visible[number] = line
    return visible


def _phases(windows, task_evidence, task_artifact):
    if not windows:
        return []
    require(task_evidence is not None, "phase_evidence_required")
    try:
        path = Path(task_evidence)
        require(path.stat().st_size <= MAX_SOURCE, "phase_evidence_too_large")
        text = path.read_text(encoding="utf-8")
    except (OSError, UnicodeError):
        raise ValueError("phase_evidence_unavailable") from None
    visible = _raw_log_lines(text)
    slug = Path(task_artifact).stem[5:]
    result = []
    for window in windows:
        require(isinstance(window, dict), "invalid_phase_window")
        identifier(window.get("id"))
        identifier(window.get("turn_id"))
        proof = window.get("proof", {})
        require(isinstance(proof, dict), "invalid_phase_proof")
        blocks = []
        for field, allowed, timestamp in (("start_line", "started", window["from"]),
                                          ("end_line", "(?:ended|analysis cutoff)", window["to"])):
            number = proof.get(field)
            require(type(number) is int and number in visible, "invalid_phase_proof")
            match = re.fullmatch(r"### Mode " + allowed + r"\s*(?::|—)\s*(.+)", visible[number])
            require(match is not None and instant(match[1]) == instant(timestamp), "phase_boundary_mismatch")
            block = []
            for position in range(number + 1, max(visible, default=number) + 1):
                if position not in visible:
                    continue
                if visible[position].startswith(("### ", "## ")):
                    break
                block.append(visible[position])
            fields = {}
            for key, value in re.findall(r"^(?:-[ \t]+)?(Task slug|Turn ID|Invocation ID|Mode|Lifecycle mode): (.+)$",
                                         "\n".join(block), re.M):
                key = "Mode" if key == "Lifecycle mode" else key
                require(key not in fields, "duplicate_phase_identity")
                fields[key] = value
            require(fields.get("Task slug") == slug and fields.get("Turn ID") == window["turn_id"],
                    "phase_task_identity_mismatch")
            require(fields.get("Mode") == window["id"] and fields.get("Invocation ID"), "phase_mode_mismatch")
            blocks.append(fields)
        require(blocks[0]["Invocation ID"] == blocks[1]["Invocation ID"], "phase_invocation_mismatch")
        require(instant(window["from"]) < instant(window["to"]), "invalid_phase_window")
        result.append(window)
    for left, right in zip(sorted(result, key=lambda row: instant(row["from"])),
                           sorted(result, key=lambda row: instant(row["from"]))[1:]):
        require(instant(left["to"]) <= instant(right["from"]), "overlapping_phase_windows")
    return result


def collect(manifest, codex_roots=(), claude_roots=(), task_evidence=None,
            max_files=MAX_FILES, max_rows=MAX_ROWS, task_identity=None,
            claude_runtime_roots=()):
    require(isinstance(manifest, dict) and manifest.get("schema") == BINDING_SCHEMA, "invalid_manifest_schema")
    artifact = _task_artifact(manifest.get("task_artifact"), task_identity)
    window = manifest.get("window", {})
    start, end = instant(window.get("from")), instant(window.get("to"))
    require(start < end, "invalid_workflow_window")
    bindings, requests = manifest.get("bindings", []), manifest.get("snapshots", [])
    require(isinstance(bindings, list) and isinstance(requests, list), "invalid_manifest_population")
    require(type(max_files) is int and 0 < max_files <= MAX_FILES and
            type(max_rows) is int and 0 < max_rows <= MAX_ROWS, "invalid_discovery_limit")
    indexes, metas, source_count = {}, {}, 0
    for host, roots in (("codex", codex_roots), ("claude-code", claude_roots)):
        indexes[host], metas[host], n = _index(roots, host, max_files)
        source_count += n
        require(source_count <= max_files, "discovery_limit_exceeded")
    wanted = {host: set() for host in HOSTS}
    for item in bindings + requests:
        require(isinstance(item, dict) and item.get("host") in HOSTS, "unsupported_host")
        wanted[item["host"]].add(identifier(item.get("thread_id")))
        if item in bindings:
            identifier(item.get("turn_id"))
        else:
            instant(item.get("at"))
    task_threads = {item["thread_id"] for item in bindings if item["host"] == "codex"}
    changed = True
    while changed:
        changed = False
        for thread, meta in metas["codex"].items():
            if meta["parent"] in task_threads and thread not in task_threads:
                task_threads.add(thread)
                wanted["codex"].add(thread)
                changed = True
    parsed, exclusions = {}, []
    for host in HOSTS:
        for thread in sorted(wanted[host]):
            paths = indexes[host].get(thread)
            require(paths, "selected_source_unavailable")
            parsed[(host, thread)] = _codex(paths, thread) if host == "codex" else _claude(
                paths, thread, _statusline_evidence(claude_runtime_roots, thread, max_files))
    admitted = {}
    for binding in bindings:
        key = (binding["host"], binding["thread_id"], binding["turn_id"])
        require(key not in admitted, "duplicate_task_binding")
        require(not metas[binding["host"]][binding["thread_id"]]["is_child"],
                "root_binding_requires_root_thread")
        proof = _verify_binding(binding, parsed[key[:2]], artifact)
        admitted[key] = {"root_thread": binding["thread_id"], "root_turn": binding["turn_id"], "proof": proof}
    changed = True
    while changed:
        changed = False
        for (host, thread), data in parsed.items():
            parent = metas[host][thread]["parent"]
            if host != "codex" or parent is None:
                continue
            for turn, boundary in data["turns"].items():
                parent_binding = admitted.get((host, parent, boundary["parent_turn"]))
                key = (host, thread, turn)
                if key not in admitted and parent_binding and boundary["root_turn"] == parent_binding["root_turn"]:
                    admitted[key] = {"root_thread": parent_binding["root_thread"],
                                     "root_turn": parent_binding["root_turn"],
                                     "proof": {"kind": "parent_child", "parent_thread_id": parent,
                                               "parent_turn_id": boundary["parent_turn"],
                                               "source_line": boundary["line"]}}
                    changed = True
    rows, context_rows, counter_issues = [], [], []
    for (host, thread), data in parsed.items():
        if host == "codex":
            counter_issues.extend(_counter_issues(data["native"]))
        for snapshot in data["snapshots"]:
            turn = snapshot["turn_id"]
            binding = admitted.get((host, thread, turn))
            if binding and start <= instant(snapshot["at"]) <= end:
                context_rows.append({"host": host, "thread_id": thread, "turn_id": turn,
                                     "usage_timestamp": snapshot["at"], **context(snapshot["info"]),
                                     "source_line": snapshot["source_line"], "record_sha256": snapshot["record_sha256"],
                                     "population": "task-context-observation"})
        candidates = data["native"] + (_legacy(data, thread, admitted, exclusions) if host == "codex" else [])
        for row in candidates:
            binding = admitted.get((host, thread, row["turn_id"]))
            reason = None
            if not binding:
                reason = "task_turn_not_bound"
            elif row["session_id"] != binding["root_thread"] or row["root_turn_id"] != binding["root_turn"]:
                reason = "native_lineage_mismatch"
            elif not start <= instant(row["observed_at"]) <= end:
                reason = "outside_workflow_window"
            if reason:
                exclusions.append({"host": host, "thread_id": thread, "turn_id": row["turn_id"], "reason": reason})
            else:
                if row.get("usage_timestamp") is not None and not start <= instant(row["usage_timestamp"]) <= end:
                    row.update(context(None))
                    row.pop("usage_timestamp", None)
                    row.pop("context_source_line", None)
                    row["context_unavailable"] = {key: "context_observed_outside_workflow_window"
                                                  for key in row["context_unavailable"]}
                rows.append({**row, "attribution": binding["proof"],
                             "population": "task-child" if thread != binding["root_thread"] else "task-root"})
    rows = _unique(rows)
    for row in rows:
        row["usage_unavailable"] = {key: "field_absent_in_source" for key in FIELDS if row["usage"][key] is None}
    phases = _phases(manifest.get("phase_windows", []), task_evidence, artifact)
    for row in rows:
        for phase in phases:
            at = instant(row["observed_at"])
            if (row["started_at"] is not None and row["root_turn_id"] == phase["turn_id"]
                    and instant(phase["from"]) <= instant(row["started_at"])
                    and at <= instant(phase["to"])):
                row["phase_id"] = phase["id"]
    raw = [_raw_snapshot(item, parsed[(item["host"], item["thread_id"])],
                         metas[item["host"]][item["thread_id"]]) for item in requests]
    unique_exclusions = {json.dumps(item, sort_keys=True): item for item in exclusions}
    contexts = {item["record_sha256"]: item for item in context_rows}
    require(len(rows) + len(contexts) + len(raw) <= max_rows, "output_row_limit_exceeded")
    return {"schema": SCHEMA, "task_artifact": artifact,
            "window": {"from": window["from"], "to": window["to"]},
            "task_usage": {"responses": rows, "totals": totals(rows),
                           "context_snapshots": sorted(contexts.values(), key=lambda row: (instant(row["usage_timestamp"]), row["thread_id"])),
                           "root_totals": totals([row for row in rows if row["population"] == "task-root"]),
                           "child_totals": totals([row for row in rows if row["population"] == "task-child"]),
                           "by_phase": {phase["id"]: totals([row for row in rows if row["phase_id"] == phase["id"]])
                                        for phase in phases}},
            "raw_snapshots": raw, "exclusions": [unique_exclusions[key] for key in sorted(unique_exclusions)],
            "coverage": {"discovered_files": source_count, "selected_threads": len(parsed),
                         "admitted_turns": len(admitted),
                         "response_count": sum(row["source_kind"] != "codex-legacy-counter-delta" for row in rows),
                         "legacy_delta_count": sum(row["source_kind"] == "codex-legacy-counter-delta" for row in rows),
                         "usage_record_count": len(rows),
                         "source_hosts": sorted({row["host"] for row in rows}),
                         "counter_issues": [item for item in counter_issues if start <= instant(item["observed_at"]) <= end],
                         "source_gaps": [{"host": host, "thread_id": thread, **gap}
                                         for (host, thread), data in parsed.items() for gap in data["gaps"]
                                         if gap["observed_at"] is None or start <= instant(gap["observed_at"]) <= end],
                         "field_response_counts": {key: sum(row["usage"][key] is not None for row in rows)
                                                   for key in FIELDS},
                         "phase_attribution": "requires_observed_response_start_and_complete_leaf_window",
                         "step_attribution": "unavailable_without_direct_step_proof"}}


def compare_snapshots(actual_rows, reference_rows, threshold=10):
    require(type(threshold) in (int, float) and math.isfinite(threshold) and threshold > 0, "invalid_threshold")
    def population(rows):
        require(isinstance(rows, list) and rows, "missing_snapshot_population")
        result = {}
        for row in rows:
            require(isinstance(row, dict), "invalid_snapshot")
            key = identifier(row.get("conversation_id"))
            require(key not in result, "duplicate_snapshot_conversation")
            normalized = usage(row)
            require(all(normalized[field] is not None for field in ADDITIVE), "missing_snapshot_usage")
            instant(row.get("usage_timestamp"))
            result[key] = row
        return result
    actual, reference = population(actual_rows), population(reference_rows)
    require(set(actual) == set(reference), "snapshot_population_mismatch")
    contextual = ("model_context_window", "last_input_tokens", "last_total_tokens",
                  "input_capacity_percent", "total_capacity_percent")
    for key in actual:
        require(instant(actual[key]["usage_timestamp"]) == instant(reference[key]["usage_timestamp"]),
                "snapshot_timestamp_mismatch")
        reference_cutoff = reference[key].get("cutoff", reference[key].get("at", reference[key]["usage_timestamp"]))
        actual_cutoff = actual[key].get("cutoff", actual[key].get("at", actual[key]["usage_timestamp"]))
        require(instant(actual_cutoff) == instant(reference_cutoff), "snapshot_cutoff_mismatch")
        for row, tolerance in ((actual[key], 1e-9), (reference[key], 0.05 + 1e-9)):
            window = row.get("model_context_window")
            for percentage, tokens in (("input_capacity_percent", "last_input_tokens"),
                                       ("total_capacity_percent", "last_total_tokens")):
                if percentage not in row:
                    continue
                observed = row[percentage]
                if window is None or window <= 0 or row.get(tokens) is None:
                    require(observed is None, "percentage_without_context")
                else:
                    require(type(observed) in (int, float) and math.isfinite(observed)
                            and abs(observed - count(row[tokens]) * 100 / count(window)) <= tolerance,
                            "invalid_context_percentage")
        for field in contextual:
            if field not in reference[key]:
                continue
            expected, value = reference[key][field], actual[key].get(field)
            if field.endswith("_percent") and value is not None and expected is not None:
                require(abs(value - expected) <= 0.05 + 1e-9, "snapshot_context_mismatch")
            else:
                require(value == expected, "snapshot_context_mismatch")
    metrics = {}
    for field in ADDITIVE:
        observed = sum(count(row[field]) for row in actual.values())
        expected = sum(count(row[field]) for row in reference.values())
        require(expected > 0, "nonpositive_reference_sum")
        deviation = abs(observed - expected) / expected * 100
        metrics[field] = {"actual": observed, "reference": expected,
                          "deviation_percent": deviation, "passed": deviation < threshold}
    return {"metrics": metrics, "passed": all(item["passed"] for item in metrics.values())}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", required=True)
    parser.add_argument("--codex-root", action="append", default=[])
    parser.add_argument("--claude-root", action="append", default=[])
    parser.add_argument("--claude-runtime-root", action="append", default=[])
    parser.add_argument("--task-evidence")
    parser.add_argument("--max-files", type=int, default=MAX_FILES)
    parser.add_argument("--max-rows", type=int, default=MAX_ROWS)
    args = parser.parse_args(argv)
    try:
        path = Path(args.manifest)
        require(path.stat().st_size <= MAX_LINE, "manifest_size_limit_exceeded")
        manifest = json.loads(path.read_text(encoding="utf-8"))
        result = collect(manifest, args.codex_root, args.claude_root, args.task_evidence,
                         args.max_files, args.max_rows,
                         claude_runtime_roots=args.claude_runtime_root)
    except (OSError, UnicodeError, ValueError, TypeError, KeyError):
        # Exception text can contain a private path or source value.
        print("Local usage collection failed; invalid, unavailable or conflicting evidence.", file=sys.stderr)
        return 1
    print(json.dumps(result, sort_keys=True, separators=(",", ":"), allow_nan=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
