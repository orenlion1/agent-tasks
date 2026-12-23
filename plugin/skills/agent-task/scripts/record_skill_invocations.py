#!/usr/bin/env python3
"""Record skill invocations as structured events, and recover them from Codex rollouts.

Structured skill-invocation records
-----------------------------------
One JSONL file holds one event per line under schema
`agent-task-skill-invocations/v1`. The file is append-only: an event is never
rewritten, reordered, or removed, and `sequence` is the execution order.

Two sources feed the same schema, and each states what it guarantees:

append   A lifecycle turn mirrors every skill invocation it records in its
         Markdown turn log: the root invocation, router calls, the skills a
         router selected, and any later sub-invocation, each with its invoking
         parent and its observed outcome. Guarantee `lifecycle-turn`. This
         source covers the whole invocation tree for a skill from any catalog,
         but only while a lifecycle mode governs the turn.

extract  Any Codex session, read back from the rollout the harness already
         writes. The rollout carries no skill-invocation event type, so this
         source reconstructs invocations from deterministic evidence: a command
         that reads a file named SKILL.md. Guarantee `first-file-read`.

Coverage boundaries, stated rather than minimised
-------------------------------------------------
- Lifecycle-turn scope. `append` produces nothing in a session that no
  lifecycle mode governs; use `extract` for those sessions.
- Repeat application. `extract` emits at most one event per distinct skill file
  per session. Applying a skill already in context may leave no second read, so
  repeat applications are undercounted.
- Context-inlined skills. A catalog injected with its instructions inlined can
  be applied with no file read at all, leaving no extractable evidence.
- Announcement undercount. The commentary announcement is not used as evidence
  here: a session need announce only its first skill application.
- Child-agent scope. A skill applied inside a spawned child agent appears only
  where that child's own rollout evidence exists.
- Complete coverage is not achievable from outside the harness. "Every
  invocation, everywhere, every time" needs Codex to emit a skill event type.
- Over-reporting is possible in the other direction: a command can name a
  SKILL.md path without applying it, as a session that authors or diffs skills
  does. Every extracted event therefore carries `evidence.read_kind`. A
  `content-read` occurrence reads the file whole and is recorded `applied`; a
  path-only `path-reference` occurrence is recorded `unavailable`, because the
  evidence does not establish that the skill was applied. The classification is
  a documented heuristic over observed command text, not a harness signal.

Name independence
-----------------
Nothing here enumerates skill names. `extract` reads the rollout's own injected
catalog for its skill-roots alias table and its entries, and otherwise matches
the generic SKILL.md filename, so plugin, user, repository, and memory-folder
skills are all covered, including names this helper has never seen.

Safety
------
Events carry no absolute local path, prompt, tool argument, transcript, or
credential. A resolved skill path is recorded relative to its root, with the
root itself redacted and classified by kind.

Ordering
--------
`recorded_at` must not decrease within one source. Across sources it may:
`extract` reports the rollout's own observed timestamps, and a session can
precede the turn that records it.

Usage
-----
  record_skill_invocations.py append --record RECORD --task-slug SLUG \
    --turn-id TURN --invocation-id ID [--parent-invocation-id PARENT] \
    --skill NAME --parent NAME [--mode MODE] [--outcome OUTCOME] \
    [--coding-host HOST] [--timestamp ISO8601]

  record_skill_invocations.py extract --session ROLLOUT [--record RECORD] \
    [--task-slug SLUG]

  record_skill_invocations.py validate --record RECORD

`append` and `extract` exit 2 on a malformed record, an identity mismatch, a
decreasing timestamp within a source, or an unreadable session. `validate`
exits 2 and names the offending field. Neither command modifies a record it
has rejected.
"""

import argparse
import collections
from datetime import datetime
import json
from pathlib import Path
import re
import sys


SCHEMA = "agent-task-skill-invocations/v1"
SKILL_FILENAME = "SKILL.md"
EVENT = "skill-invocation"
SOURCE_TURN = "turn-boundary"
SOURCE_ROLLOUT = "rollout-extract"
GUARANTEES = {SOURCE_TURN: "lifecycle-turn", SOURCE_ROLLOUT: "first-file-read"}
TURN_GAPS = ("non-lifecycle-session",)
ROLLOUT_GAPS = ("repeat-application", "context-inlined-skill", "announcement-undercount",
                "child-agent-scope")
OUTCOMES = ("applied", "rejected", "unavailable", "failed")
HOSTS = ("codex", "claude-code", "unavailable")
REDACTED_ROOT = "[REDACTED: local skill root path]"
UNAVAILABLE = "unavailable"
CALL_TYPES = ("custom_tool_call", "function_call", "local_shell_call", "exec_command")
CONTENT_READ = "content-read"
PATH_REFERENCE = "path-reference"
# Reader verbs, not skill names: a command segment carrying one of these reads the
# named file whole, which is what applying a file-backed skill requires.
READER_TOKENS = ("cat", "sed", "head", "tail", "bat", "less", "more", "nl", "read_text",
                 "readfile", "read_file", "open")
WORD = re.compile(r"[A-Za-z_][\w]*")
CATALOG_MARKER = "<skills_instructions>"
REQUIRED_KEYS = ("schema", "sequence", "event", "source", "coding_host", "recorded_at",
                 "task_slug", "turn_id", "invocation_id", "parent_invocation_id", "skill",
                 "parent", "mode", "outcome", "evidence", "coverage")

SKILL_PATH = re.compile(
    r"(?<![\w.$~-])((?:/|~/|\$\{?[A-Za-z_]\w*\}?/)?(?:[\w.$+@:-]+/)+" + SKILL_FILENAME + r")")
ROOT_LINE = re.compile(r"^-\s+`([^`]+)`\s*=\s*`([^`]+)`\s*$")
ENTRY_LINE = re.compile(r"^-\s+(\S+?):\s.*\(file:\s*([^)]+)\)\s*$")
ROOT_KINDS = (
    ("/plugins/cache/", "plugin-cache"),
    ("/memories/skills/", "memory-folder"),
    ("/.agents/skills", "user-skills"),
    ("/.codex/skills", "user-skills"),
    ("/.claude/skills", "user-skills"),
)


Occurrence = collections.namedtuple("Occurrence", "ordinal index timestamp raw read_kind")
Located = collections.namedtuple("Located", "absolute root alias relative")


class RecordError(Exception):
    """A record, session, or identity problem that must stop before any write."""


def parse_timestamp(value, label):
    """Return the moment, or None when the record honestly says `unavailable`."""
    if not isinstance(value, str) or not value:
        raise RecordError(f"{label} must be a non-empty ISO 8601 string")
    if value == UNAVAILABLE:
        return None
    text = value[:-1] + "+00:00" if value.endswith("Z") else value
    try:
        moment = datetime.fromisoformat(text)
    except ValueError as error:
        raise RecordError(f"{label} is not an ISO 8601 timestamp: {value}") from error
    if moment.utcoffset() is None:
        raise RecordError(f"{label} must carry an explicit UTC offset: {value}")
    return moment


def latest_moment(events, source, candidate):
    """Return the later of `candidate` and the newest observed moment for `source`."""
    observed = [moment for moment in
                (parse_timestamp(event["recorded_at"], "recorded_at")
                 for event in events if event["source"] == source)
                if moment is not None]
    return max([candidate, *observed]) if observed else candidate


def read_record(path):
    """Return the existing events, or an empty list when the record is absent."""
    if not path.exists():
        return []
    if not path.is_file():
        raise RecordError(f"record is not a regular file: {path}")
    events = []
    for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        try:
            event = json.loads(line)
        except json.JSONDecodeError as error:
            raise RecordError(f"record line {number} is not JSON") from error
        if not isinstance(event, dict):
            raise RecordError(f"record line {number} is not a JSON object")
        events.append(event)
    return events


def check_record(events):
    """Validate schema, ordering, and identity consistency; raise on the first problem."""
    latest = {}
    slugs = set()
    for position, event in enumerate(events, 1):
        if event.get("schema") != SCHEMA:
            raise RecordError(f"event {position} has schema {event.get('schema')!r}, "
                              f"expected {SCHEMA!r}")
        missing = [key for key in REQUIRED_KEYS if key not in event]
        if missing:
            raise RecordError(f"event {position} is missing {', '.join(missing)}")
        if event["sequence"] != position:
            raise RecordError(f"event {position} has sequence {event['sequence']!r}; "
                              "sequence must ascend contiguously from 1")
        if event["event"] != EVENT:
            raise RecordError(f"event {position} has event {event['event']!r}")
        source = event["source"]
        if source not in GUARANTEES:
            raise RecordError(f"event {position} has source {source!r}")
        if event["outcome"] not in OUTCOMES:
            raise RecordError(f"event {position} has outcome {event['outcome']!r}")
        coverage = event.get("coverage")
        if not isinstance(coverage, dict) or coverage.get("guarantee") != GUARANTEES[source]:
            raise RecordError(f"event {position} has a coverage guarantee that does not "
                              f"match source {source!r}")
        moment = parse_timestamp(event["recorded_at"], f"event {position} recorded_at")
        previous = latest.get(source)
        if moment is not None:
            if previous is not None and moment < previous:
                raise RecordError(f"event {position} recorded_at goes backwards within "
                                  f"source {source!r}")
            latest[source] = moment
        if event["task_slug"] is not None:
            slugs.add(event["task_slug"])
    if len(slugs) > 1:
        raise RecordError(f"record mixes task_slug values: {', '.join(sorted(slugs))}")
    return events


def write_events(path, events):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as stream:
        for event in events:
            stream.write(json.dumps(event, sort_keys=True) + "\n")


def build_event(sequence, source, recorded_at, *, host, slug, turn, invocation,
                parent_invocation, skill, parent, mode, outcome, evidence, gaps):
    return {
        "schema": SCHEMA,
        "sequence": sequence,
        "event": EVENT,
        "source": source,
        "coding_host": host,
        "recorded_at": recorded_at,
        "task_slug": slug,
        "turn_id": turn,
        "invocation_id": invocation,
        "parent_invocation_id": parent_invocation,
        "skill": skill,
        "parent": parent,
        "mode": mode,
        "outcome": outcome,
        "evidence": evidence,
        "coverage": {"guarantee": GUARANTEES[source], "gaps": list(gaps)},
    }


def append(arguments):
    path = Path(arguments.record)
    existing = check_record(read_record(path))
    for key, supplied in (("task_slug", arguments.task_slug), ("turn_id", arguments.turn_id)):
        recorded = {event[key] for event in existing if event[key] is not None}
        if recorded and supplied not in recorded:
            raise RecordError(f"{key} {supplied!r} does not match the record's "
                              f"{', '.join(sorted(repr(value) for value in recorded))}")
    recorded_at = arguments.timestamp or datetime.now().astimezone().isoformat(timespec="seconds")
    moment = parse_timestamp(recorded_at, "recorded_at")
    if moment is None:
        raise RecordError("recorded_at must be an observed timestamp for a recorded invocation")
    if latest_moment(existing, SOURCE_TURN, moment) is not moment:
        raise RecordError("recorded_at goes backwards: the record already holds a later "
                          f"{SOURCE_TURN} event")
    event = build_event(
        len(existing) + 1, SOURCE_TURN, recorded_at,
        host=arguments.coding_host, slug=arguments.task_slug, turn=arguments.turn_id,
        invocation=arguments.invocation_id, parent_invocation=arguments.parent_invocation_id,
        skill=arguments.skill, parent=arguments.parent, mode=arguments.mode,
        outcome=arguments.outcome, evidence={"kind": "turn-boundary-record"}, gaps=TURN_GAPS)
    write_events(path, [event])
    print(json.dumps(event, sort_keys=True))
    return 0


def collect_strings(value, found):
    if isinstance(value, str):
        found.append(value)
    elif isinstance(value, dict):
        for item in value.values():
            collect_strings(item, found)
    elif isinstance(value, list):
        for item in value:
            collect_strings(item, found)


def read_session(path):
    if not path.is_file():
        raise RecordError(f"session rollout is not a readable file: {path}")
    rows = []
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        if not line.strip():
            continue
        try:
            row = json.loads(line)
        except json.JSONDecodeError:
            continue
        if isinstance(row, dict):
            rows.append(row)
    return rows


def parse_catalog(rows):
    """Return the rollout's own (roots, entry-path -> skill name) catalog."""
    roots, entries = {}, {}
    for row in rows:
        found = []
        collect_strings(row.get("payload"), found)
        for text in found:
            if CATALOG_MARKER not in text:
                continue
            for line in text.splitlines():
                stripped = line.strip()
                root = ROOT_LINE.match(stripped)
                if root:
                    roots[root.group(1)] = root.group(2).rstrip("/")
                    continue
                entry = ENTRY_LINE.match(stripped)
                if entry:
                    entries[entry.group(1)] = entry.group(2).strip()
    catalog = {}
    for name, short in entries.items():
        absolute = expand(short, roots)
        if absolute:
            catalog[absolute] = name
    return roots, catalog


def expand(short, roots):
    alias, separator, rest = short.partition("/")
    if separator and alias in roots:
        return roots[alias] + "/" + rest
    return short if short.startswith("/") else None


def classify_root(text):
    for marker, kind in ROOT_KINDS:
        if marker in text:
            return kind
    return "other"


def locate(raw, roots):
    """Resolve an observed SKILL.md path against the rollout's own roots table."""
    alias, separator, rest = raw.partition("/")
    if separator and alias in roots:
        return Located(roots[alias] + "/" + rest, roots[alias], alias, rest)
    if raw.startswith("/"):
        by_length = sorted(roots.items(), key=lambda pair: len(pair[1]), reverse=True)
        for name, root in by_length:
            if raw.startswith(root + "/"):
                return Located(raw, root, name, raw[len(root) + 1:])
    return Located(raw, None, None, "/".join(raw.rsplit("/", 2)[-2:]))


def classify_read(text, position):
    """Classify one occurrence by the command segment that contains it."""
    start = max((text.rfind(character, 0, position) for character in ";|&\n"), default=-1)
    end = min((offset for offset in
               (text.find(character, position) for character in ";|&\n") if offset != -1),
              default=len(text))
    segment = text[start + 1:end]
    words = {word.lower() for word in WORD.findall(segment)}
    return CONTENT_READ if words & set(READER_TOKENS) else PATH_REFERENCE


def skill_reads(rows):
    """Yield one occurrence tuple for every command text naming a skill file."""
    for index, row in enumerate(rows):
        payload = row.get("payload")
        if not isinstance(payload, dict) or payload.get("type") not in CALL_TYPES:
            continue
        found = []
        collect_strings(payload, found)
        for text in found:
            if CATALOG_MARKER in text:
                continue
            for match in SKILL_PATH.finditer(text):
                ordinal = row.get("ordinal")
                yield Occurrence(ordinal if isinstance(ordinal, int) else index, index,
                                 row.get("timestamp"), match.group(1),
                                 classify_read(text, match.start(1)))


def extract(arguments):
    session = Path(arguments.session)
    rows = read_session(session)
    session_id = next((row["payload"].get("id") for row in rows
                       if row.get("type") == "session_meta"
                       and isinstance(row.get("payload"), dict)), None)
    roots, catalog = parse_catalog(rows)
    path = Path(arguments.record) if arguments.record else None
    existing = check_record(read_record(path)) if path else []
    recorded = {event["task_slug"] for event in existing if event["task_slug"] is not None}
    if arguments.task_slug is not None and recorded and arguments.task_slug not in recorded:
        raise RecordError(f"task_slug {arguments.task_slug!r} does not match the record's "
                          f"{', '.join(sorted(repr(value) for value in recorded))}")
    chosen = {}
    for occurrence in sorted(skill_reads(rows)):
        located = locate(occurrence.raw, roots)
        previous = chosen.get(located.absolute)
        if previous is None or (previous[0].read_kind != CONTENT_READ
                                and occurrence.read_kind == CONTENT_READ):
            chosen[located.absolute] = (occurrence, located)
    events = []
    sequence = len(existing)
    for occurrence, located in sorted(chosen.values()):
        read_kind = occurrence.read_kind
        absolute, root, alias, relative = located
        name = catalog.get(absolute)
        sequence += 1
        events.append(build_event(
            sequence, SOURCE_ROLLOUT, occurrence.timestamp or UNAVAILABLE,
            host="codex", slug=arguments.task_slug, turn=None, invocation=None,
            parent_invocation=None, skill=name or relative.rsplit("/", 2)[0],
            parent=UNAVAILABLE, mode=None,
            outcome="applied" if read_kind == CONTENT_READ else UNAVAILABLE,
            evidence={
                "kind": "skill-file-read",
                "read_kind": read_kind,
                "session_id": session_id,
                "ordinal": occurrence.ordinal,
                "skill_path": relative,
                "root": REDACTED_ROOT if root else UNAVAILABLE,
                "root_alias": alias,
                "root_kind": classify_root(absolute),
                "catalog_match": name is not None,
            },
            gaps=ROLLOUT_GAPS))
    check_record(existing + events)
    if path:
        write_events(path, events)
    else:
        for event in events:
            print(json.dumps(event, sort_keys=True))
    return 0


def validate(arguments):
    path = Path(arguments.record)
    if not path.exists():
        raise RecordError(f"record does not exist: {path}")
    events = check_record(read_record(path))
    sources = sorted({event["source"] for event in events})
    print(f"{len(events)} events validated against {SCHEMA}"
          + (f"; sources: {', '.join(sources)}" if sources else ""))
    return 0


def build_parser():
    parser = argparse.ArgumentParser(
        prog="record_skill_invocations.py", description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)

    recorder = commands.add_parser("append", help="record one observed invocation")
    recorder.add_argument("--record", required=True, help="record file to create or extend")
    recorder.add_argument("--task-slug", required=True, help="task slug this record belongs to")
    recorder.add_argument("--turn-id", required=True, help="the turn log's generated turn ID")
    recorder.add_argument("--invocation-id", required=True, help="canonical invocation ID")
    recorder.add_argument("--parent-invocation-id", default=None,
                          help="canonical parent invocation ID, omitted for a root invocation")
    recorder.add_argument("--skill", required=True, help="exact host invocation name")
    recorder.add_argument("--parent", required=True, help="exact invoking parent")
    recorder.add_argument("--mode", default=None, help="lifecycle mode governing the turn")
    recorder.add_argument("--outcome", default="applied", choices=OUTCOMES,
                          help="observed outcome of the invocation")
    recorder.add_argument("--coding-host", default=UNAVAILABLE, choices=HOSTS,
                          help="observed coding host")
    recorder.add_argument("--timestamp", default=None,
                          help="ISO 8601 timestamp with offset; defaults to now")
    recorder.set_defaults(handler=append)

    reader = commands.add_parser("extract", help="recover invocations from a session rollout")
    reader.add_argument("--session", required=True, help="rollout JSONL file to read")
    reader.add_argument("--record", default=None,
                        help="record file to extend; omitted writes JSONL to stdout")
    reader.add_argument("--task-slug", default=None, help="optional task slug to stamp")
    reader.set_defaults(handler=extract)

    checker = commands.add_parser("validate", help="check schema, ordering, and identity")
    checker.add_argument("--record", required=True, help="record file to check")
    checker.set_defaults(handler=validate)
    return parser


def main(argv=None):
    arguments = build_parser().parse_args(argv)
    try:
        return arguments.handler(arguments)
    except RecordError as error:
        print(f"error: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
