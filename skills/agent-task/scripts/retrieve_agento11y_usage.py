#!/usr/bin/env python3
"""Retrieve a scoped AgentO11y conversation as safe generation usage metadata.

The effective user tag comes from the active host's AgentO11y configuration.
Prompts, outputs, tools, raw errors, and the user tag are never printed.
"""

import argparse
from datetime import datetime, timezone
import json
import re
import subprocess
import sys
import time
from uuid import UUID


MAX_RETRIES = 5
PAGE_SIZE = 50
TRANSIENT = re.compile(
    r"\b(?:429|5[0-9]{2}|timeout|timed out|connection reset|"
    r"connection refused|temporarily unavailable|unexpected eof)\b",
    re.IGNORECASE,
)
SAFE_TAG = re.compile(r"[A-Za-z0-9_.@-]+\Z")
USAGE_FIELDS = (
    "input_tokens",
    "cache_read_input_tokens",
    "output_tokens",
    "reasoning_tokens",
    "total_tokens",
)


class RetrievalError(Exception):
    """A sanitized failure suitable for reporting without raw CLI output."""


def run_json_with_retry(command, *, source="gcx", retry_if=None,
                        runner=subprocess.run, sleeper=time.sleep):
    """Run one read-only data request with five retries for transient failures."""
    for attempt in range(MAX_RETRIES + 1):
        try:
            result = runner(command, capture_output=True, text=True, timeout=30)
        except subprocess.TimeoutExpired:
            transient = True
            result = None
        except OSError as error:
            transient = isinstance(error, (ConnectionError, TimeoutError))
            result = None
        else:
            transient = result.returncode != 0 and bool(
                TRANSIENT.search(result.stderr or "")
            )
            if result.returncode == 0:
                if result.stderr.strip():
                    # A search page can contain a pagination warning on stderr.
                    raise RetrievalError(f"{source} returned a warning; query completeness is unknown")
                try:
                    data = json.loads(result.stdout)
                except json.JSONDecodeError as error:
                    raise RetrievalError(f"{source} returned invalid JSON") from error
                if retry_if is None or not retry_if(data):
                    return data
                transient = True
        if not transient:
            raise RetrievalError(f"{source} query rejected or unavailable; no broader query attempted")
        if attempt == MAX_RETRIES:
            raise RetrievalError(f"{source} data unavailable after six attempts (five retries)")
        sleeper(min(2**attempt / 2, 8))
    raise AssertionError("unreachable")


def effective_user_tag(*, runner=subprocess.run, sleeper=time.sleep):
    doctor = run_json_with_retry(
        ["agento11y", "doctor", "--json"], source="AgentO11y",
        runner=runner, sleeper=sleeper,
    )
    config = doctor.get("config") if isinstance(doctor, dict) else None
    tags = config.get("tags") if isinstance(config, dict) else None
    tag = tags.get("user") if isinstance(tags, dict) else None
    if not isinstance(tag, str) or not SAFE_TAG.fullmatch(tag):
        raise RetrievalError("effective user tag is absent or unsafe for an exact filter")
    return tag


def active_context(*, runner=subprocess.run):
    try:
        result = runner(
            ["gcx", "config", "current-context"],
            capture_output=True, text=True, timeout=30,
        )
    except (OSError, subprocess.TimeoutExpired) as error:
        raise RetrievalError("active gcx context is unavailable") from error
    context = result.stdout.strip()
    if result.returncode or not context or "\n" in context:
        raise RetrievalError("active gcx context is unavailable")
    return context


def rfc3339(value):
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as error:
        raise RetrievalError("query bounds must be RFC3339 timestamps") from error
    if parsed.tzinfo is None:
        raise RetrievalError("query bounds must include a time zone")
    return parsed


def safe_generation(generation, expected_user, expected_cwd):
    if not isinstance(generation, dict):
        raise RetrievalError("generation structure is invalid")
    tags = generation.get("tags")
    if not isinstance(tags, dict) or tags.get("user") != expected_user:
        raise RetrievalError("retrieved generation violates the exact user scope")
    if expected_cwd is not None and tags.get("cwd") != expected_cwd:
        raise RetrievalError("retrieved generation does not match the expected worktree")
    usage = generation.get("usage")
    if not isinstance(usage, dict):
        usage = {}
    safe_usage = {}
    for name in USAGE_FIELDS:
        value = usage.get(name)
        if isinstance(value, str) and re.fullmatch(r"[0-9]+", value):
            value = int(value)
        if value is not None and (type(value) is not int or value < 0):
            raise RetrievalError("generation usage has an invalid metric")
        safe_usage[name] = value
    if (safe_usage["input_tokens"] is not None
            and safe_usage["cache_read_input_tokens"] is not None
            and safe_usage["cache_read_input_tokens"] > safe_usage["input_tokens"]):
        raise RetrievalError("generation input usage has inconsistent partitions")
    if (safe_usage["output_tokens"] is not None
            and safe_usage["reasoning_tokens"] is not None
            and safe_usage["reasoning_tokens"] > safe_usage["output_tokens"]):
        raise RetrievalError("generation output usage has inconsistent partitions")
    if all(safe_usage[name] is not None for name in
           ("input_tokens", "output_tokens", "total_tokens")):
        if (safe_usage["input_tokens"] + safe_usage["output_tokens"]
                != safe_usage["total_tokens"]):
            raise RetrievalError("generation total usage does not reconcile")
    model = generation.get("model")
    model = model if isinstance(model, dict) else {}
    return {
        "generation_id": generation.get("generation_id"),
        "started_at": generation.get("started_at"),
        "completed_at": generation.get("completed_at"),
        "provider": model.get("provider"),
        "model": model.get("name"),
        "usage": safe_usage,
    }


def retrieve(start, end, conversation_id, *, expected_cwd=None, context=None,
             runner=subprocess.run, sleeper=time.sleep):
    if rfc3339(start) >= rfc3339(end):
        raise RetrievalError("query start must precede query end")
    try:
        UUID(conversation_id)
    except ValueError as error:
        raise RetrievalError("conversation ID must be a UUID from the selected log") from error
    if context is not None and (
        not isinstance(context, str) or not context.strip() or context.splitlines() != [context]
    ):
        raise RetrievalError("context must be a nonempty single line")
    user_tag = effective_user_tag(runner=runner, sleeper=sleeper)
    if context is None:
        context = active_context(runner=runner)
    search = [
        "gcx", "agento11y", "conversations", "search", "--context", context,
        "--filters", "span.agento11y.tag.user = " + json.dumps(user_tag),
        "--from", start, "--to", end, "--page-size", str(PAGE_SIZE), "-o", "json",
    ]
    rows = run_json_with_retry(
        search,
        retry_if=lambda data: isinstance(data, list) and len(data) < PAGE_SIZE
        and all(isinstance(row, dict) for row in data)
        and not any(row.get("conversation_id") == conversation_id for row in data),
        runner=runner, sleeper=sleeper,
    )
    if not isinstance(rows, list) or len(rows) >= PAGE_SIZE:
        raise RetrievalError("scoped search is incomplete; narrow the time range")
    ids = [row.get("conversation_id") for row in rows if isinstance(row, dict)]
    if len(ids) != len(rows) or len(set(ids)) != len(ids):
        raise RetrievalError("scoped search returned invalid or duplicate conversation IDs")
    if conversation_id not in ids:
        raise RetrievalError("selected conversation was absent from the scoped search")
    detail = run_json_with_retry(
        ["gcx", "agento11y", "conversations", "get", conversation_id,
         "--context", context, "-o", "json"],
        runner=runner, sleeper=sleeper,
    )
    if not isinstance(detail, dict) or detail.get("conversation_id") != conversation_id:
        raise RetrievalError("conversation detail identity does not match the scoped search")
    generations = detail.get("generations")
    if not isinstance(generations, list) or detail.get("generation_count") != len(generations):
        raise RetrievalError("conversation generation detail is incomplete")
    safe = [safe_generation(item, user_tag, expected_cwd) for item in generations]
    gen_ids = [item["generation_id"] for item in safe]
    if any(not isinstance(item, str) or not item for item in gen_ids) or len(set(gen_ids)) != len(gen_ids):
        raise RetrievalError("generation IDs are absent or duplicated")
    return {
        "source": "gcx agento11y", "context": context,
        "retrieved_at": datetime.now(timezone.utc).isoformat(),
        "query_from": start, "query_to": end,
        "conversation_id": conversation_id,
        "scoped_conversation_count": len(rows),
        "generation_count": len(safe),
        "user_scope_verified": True,
        "cwd_scope_verified": expected_cwd is not None,
        "generations": safe,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--from", dest="start", required=True)
    parser.add_argument("--to", dest="end", required=True)
    parser.add_argument("--conversation-id", required=True)
    parser.add_argument("--expected-cwd")
    parser.add_argument("--context", help="verified export context; defaults to the active gcx context")
    args = parser.parse_args()
    try:
        result = retrieve(args.start, args.end, args.conversation_id,
                          expected_cwd=args.expected_cwd, context=args.context)
    except RetrievalError as error:
        print(f"AgentO11y retrieval unavailable: {error}", file=sys.stderr)
        return 1
    print(json.dumps(result, sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
