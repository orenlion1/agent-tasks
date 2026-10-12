#!/usr/bin/env python3
"""Render evidence-bounded elapsed charts from Agent Tasks turn logs."""

import argparse
from dataclasses import dataclass, field, replace
from datetime import datetime, timedelta, timezone
from html import escape
import importlib.util
from pathlib import Path
import re
import sys

_PRESENTATION_SPEC = importlib.util.spec_from_file_location(
    "timing_presentation", Path(__file__).with_name("timing_presentation.py"))
presentation = importlib.util.module_from_spec(_PRESENTATION_SPEC)
_PRESENTATION_SPEC.loader.exec_module(presentation)

_NAMING_SPEC = importlib.util.spec_from_file_location(
    "invocation_elapsed_artifact_names", Path(__file__).with_name("resolve_artifact_names.py"))
naming = importlib.util.module_from_spec(_NAMING_SPEC)
_NAMING_SPEC.loader.exec_module(naming)

STAMP = re.compile(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d+)?(?:Z|[+-]\d{2}:\d{2})")
TURN = re.compile(r"(?m)^## Turn: (.+)$")
SKILL = re.compile(r"\$(?:[\w-]+:)?([\w-]+)")
PHASE = re.compile(r"\b(?:lifecycle )?mode[: ]+[`']?(timing-analysis|spec|plan|ship)(?![\w-])[`']?", re.I)
LIFECYCLE_MODES = ("Spec", "Plan", "Ship")
ANALYSIS_MODE = "Timing Analysis"
MODES = LIFECYCLE_MODES + (ANALYSIS_MODE,)
ANCHORS = {"Spec": "spec-driven-development", "Plan": "planning-and-task-breakdown", "Ship": "incremental-implementation"}
ROUTES = {
    "Spec": re.compile(r"\b(?:specification|spec) routing\b|\brouting (?:loaded )?for specification\b", re.I),
    "Plan": re.compile(r"\b(?:planning|plan) routing\b|\brouting (?:loaded )?for planning\b", re.I),
    "Ship": re.compile(r"\b(?:ticket|ship|shipping|implementation) routing\b|\brouting (?:loaded )?for ticket\b", re.I),
}


@dataclass(frozen=True)
class Invocation:
    index: int
    at: datetime
    name: str
    comment: str
    position: int


@dataclass(frozen=True)
class Boundary:
    mode: str
    at: datetime
    position: int
    source: str
    invocation_id: str | None = None
    parent_invocation_id: str | None = None
    identity_error: str | None = None


@dataclass(frozen=True)
class Span:
    mode: str
    start: datetime
    end: datetime
    start_position: int
    end_position: int
    source: str
    parts: tuple[tuple[datetime, datetime], ...] | None = None
    invocation_id: str | None = None

    @property
    def seconds(self):
        return sum(int((end.astimezone(timezone.utc) - start.astimezone(timezone.utc)).total_seconds())
                   for start, end in self.intervals)

    @property
    def intervals(self):
        return self.parts if self.parts is not None else ((self.start, self.end),)


@dataclass(frozen=True)
class Row:
    index: int
    name: str
    mode: str
    start: datetime
    end: datetime
    seconds: int
    visible: bool


@dataclass
class TurnAnalysis:
    turn_id: str
    last_activity: datetime | None
    invocations: list[Invocation] = field(default_factory=list)
    spans: dict[str, Span] = field(default_factory=dict)
    rows: list[Row] = field(default_factory=list)
    issues: list[str] = field(default_factory=list)
    unassigned_seconds: int = 0
    aggregate: bool = False
    parent_spans: dict[str, Span] = field(default_factory=dict)
    analysis_boundaries_invalid: bool = False


def parse_timestamp(value):
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def _raw_lines(text):
    """Preserve source positions while excluding examples and derived regions."""
    fence, comment, derived, marked, raw_html, html = None, False, False, False, None, False
    for position, line in enumerate(text.splitlines()):
        if raw_html:
            if re.search(r"</" + raw_html + r"\s*>", line, re.I):
                raw_html = None
            continue
        if html:
            if line.strip():
                continue
            html = False
        if fence:
            if re.fullmatch(r" {0,3}" + re.escape(fence[0]) + r"{" + str(fence[1]) + r",}[ \t]*", line):
                fence = None
            continue
        opening = re.match(r"^ {0,3}(`{3,}|~{3,})", line)
        if opening:
            fence = (opening[1][0], len(opening[1]))
            continue
        if not comment and line.strip() == "<!-- agent-task-timing-analysis:start -->":
            marked = True
            continue
        if not comment and line.strip() == "<!-- agent-task-timing-analysis:end -->":
            marked, derived = False, False
            continue
        if comment or "<!--" in line:
            rest = line
            while rest:
                token = "-->" if comment else "<!--"
                if token not in rest:
                    break
                rest = rest.split(token, 1)[1]
                comment = not comment
            continue
        raw_tag = re.match(r"^ {0,3}<(script|pre|style)(?=\s|>|$)", line, re.I)
        if raw_tag:
            if not re.search(r"</" + raw_tag[1] + r"\s*>", line, re.I):
                raw_html = raw_tag[1]
            continue
        if re.match(r"^ {0,3}</?[A-Za-z][\w:-]*(?=\s|/?>|$)", line):
            html = True
            continue
        if marked:
            continue
        if line.startswith("## Turn: "):
            derived = False
        elif line.strip() in ("## Analytics Prelude", "## Timing Analysis"):
            derived = True
        if not derived and not line.startswith(("    ", "\t")) and not line.lstrip().startswith(">"):
            yield position, line


def _turn_blocks(text):
    offsets, offset = [], 0
    for line in text.splitlines(keepends=True):
        offsets.append(offset)
        offset += len(line)
    matches = [(offsets[position], offsets[position] + len(line), TURN.fullmatch(line)[1].strip())
               for position, line in _raw_lines(text) if TURN.fullmatch(line)]
    for number, (start, body_start, turn_id) in enumerate(matches):
        end = matches[number + 1][0] if number + 1 < len(matches) else len(text)
        yield turn_id, text[body_start:end]


def _route_mode(invocation):
    if invocation.name != "using-agent-skills":
        return None
    matches = [mode for mode, pattern in ROUTES.items() if pattern.search(invocation.comment)]
    return matches[0] if len(matches) == 1 else None


def _boundary_identity(description):
    """Read opaque IDs without truncating punctuation or confusing parent and child."""
    explicit = list(re.finditer(
        r"^(?:-[ \t]+)?(parent invocation ID|invocation ID):[ \t]*(.*)$", description, re.I | re.M))
    if explicit:
        fields = {}
        for match in explicit:
            key = "parent" if match[1].lower().startswith("parent") else "invocation"
            value = re.fullmatch(r"`([^`]+)`|'([^']+)'|([^\s`']+)", match[2].strip())
            if value is None or key in fields:
                return None, None, "invalid or duplicate explicit identity fields"
            fields[key] = value[1] or value[2] or value[3]
        return fields.get("invocation"), fields.get("parent"), None
    pattern = re.compile(
        r"(?<![\w-])(?P<field>parent(?:\s+invocation(?:\s+ID)?)?|invocation(?:\s+ID)?)"
        r"\s*(?::\s*|\s+)(?:`(?P<code>[^`\n]+)`|'(?P<quoted>[^'\n]+)'|(?P<plain>[^\s;]+))",
        re.I,
    )
    fields = {}
    for match in pattern.finditer(description):
        key = "parent" if match.group("field").lower().startswith("parent") else "invocation"
        value = match.group("code") or match.group("quoted") or match.group("plain").rstrip(".")
        if key in fields and fields[key] != value:
            return None, None, "conflicting explicit identity fields"
        fields[key] = value
    return fields.get("invocation"), fields.get("parent"), None


def _identity_conflict(start, end):
    if start.identity_error or end.identity_error:
        return start.identity_error or end.identity_error
    if start.invocation_id and end.invocation_id and start.invocation_id != end.invocation_id:
        return "endpoint identity does not match start"
    if (start.parent_invocation_id is not None and end.parent_invocation_id is not None
            and start.parent_invocation_id != end.parent_invocation_id):
        return "parent identity does not match start"
    return None


def _events(turn_id, block, analysis):
    raw_lines = list(_raw_lines(block))
    header = []
    for _, line in raw_lines:
        if line.startswith("### "):
            break
        header.append(line)
    values = [match[1].strip().strip("`") for line in header
              if (match := re.fullmatch(r"(?:-[ \t]+)?Last activity:[ \t]*(.*)", line))]
    if len(values) != 1 or not STAMP.fullmatch(values[0]):
        analysis.issues.append("Missing or invalid Last activity")
    else:
        try:
            analysis.last_activity = parse_timestamp(values[0])
        except ValueError:
            analysis.issues.append("Missing or invalid Last activity")
    explicit_starts = {mode: [] for mode in MODES}
    explicit_ends = {mode: [] for mode in MODES}
    cutoffs = []
    invalid_metadata = False

    def add_skill(stamp, position, description):
        match = SKILL.search(description)
        name = match.group(1) if match else ("agent-task" if re.search(r"@Agent-Tasks\b", description, re.I) else None)
        if name:
            analysis.invocations.append(Invocation(len(analysis.invocations) + 1, stamp, name, description, position))

    def add_boundary(stamp, position, description, action):
        match = PHASE.search(description)
        if not match:
            return
        mode = match.group(1).replace("-", " ").title()
        invocation_id, parent_id, identity_error = _boundary_identity(description)
        boundary = Boundary(mode, stamp, position, "explicit", invocation_id, parent_id, identity_error)
        if action == "cutoff":
            if mode == ANALYSIS_MODE:
                cutoffs.append(boundary)
        else:
            (explicit_starts if action == "start" else explicit_ends)[mode].append(boundary)

    sections = []
    section = None
    for position, line in raw_lines:
        if line.startswith("### "):
            section = (line[4:].strip(), position, [])
            sections.append(section)
        elif section is not None and not line.lstrip().startswith(">"):
            section[2].append((position, line))

    for title, position, body in sections:
        label = title.casefold()
        metadata = re.fullmatch(r"turn (?:completion|status(?: changed)?|metadata)(?:\s*(?::|—)\s*.+)?", label)
        if metadata:
            fields = {}
            for _, line in body:
                found = re.fullmatch(r"(?:-[ \t]+)?(Last activity|Turn ID|Turn status):[ \t]*(.*)", line)
                if found:
                    fields.setdefault(found[1], []).append(found[2].strip().strip("`"))
            values = fields.get("Last activity", [])
            identities, statuses = fields.get("Turn ID", []), fields.get("Turn status", [])
            try:
                title_parts = re.split(r"\s*(?::|—)\s*", title, maxsplit=1)
                title_stamp = None
                if len(title_parts) == 2:
                    title_timestamp = title_parts[1].strip("`")
                    if not STAMP.fullmatch(title_timestamp):
                        raise ValueError()
                    title_stamp = parse_timestamp(title_timestamp)
                if (len(values) != 1 or not STAMP.fullmatch(values[0])
                        or len(identities) > 1 or (identities and identities != [turn_id])
                        or len(statuses) > 1 or (statuses and statuses[0] not in {"In Progress", "Completed", "Blocked", "Degraded"})):
                    raise ValueError()
                latest = parse_timestamp(values[0])
                if analysis.last_activity is None or latest < analysis.last_activity or (title_stamp and latest > title_stamp):
                    raise ValueError()
                analysis.last_activity = latest
            except ValueError:
                analysis.issues.append("Invalid or ambiguous appended Last activity metadata")
                invalid_metadata = True
            continue
        grouped = re.fullmatch(r"skill invocations (\d+)-(\d+)\s*(?::|—)\s*(.+)", title, re.I)
        if grouped:
            calls = [(line_position, line) for line_position, line in body
                     if re.match(r"^\$[\w:-]+(?:\s*;|\s*$)", line)]
            try:
                timestamp = grouped[3].strip("`")
                if not STAMP.fullmatch(timestamp) or int(grouped[2]) < int(grouped[1]) or len(calls) != int(grouped[2]) - int(grouped[1]) + 1:
                    raise ValueError()
                stamp = parse_timestamp(timestamp)
                for line_position, line in calls:
                    add_skill(stamp, line_position, line)
            except ValueError:
                analysis.issues.append("Invalid grouped skill invocation count or timestamp")
                invalid_metadata = True
            continue
        if label.startswith("skill invocations ") or re.match(r"skill invocation \d+-", label):
            analysis.issues.append("Invalid grouped skill invocation heading")
            invalid_metadata = True
            continue
        if label in ("events", "event stream") or label.startswith("skill invocations"):
            for line_position, line in body:
                found = STAMP.search(line)
                if not found:
                    continue
                stamp = parse_timestamp(found.group())
                if "Skill invocation:" in line or re.search(r"\binvoked\s+`?(?:\$|@Agent-Tasks)", line, re.I):
                    add_skill(stamp, line_position, line)
                elif "Mode started:" in line:
                    add_boundary(stamp, line_position, line, "start")
                elif "Mode ended:" in line:
                    add_boundary(stamp, line_position, line, "end")
                elif "Mode analysis cutoff:" in line:
                    add_boundary(stamp, line_position, line, "cutoff")
            continue
        skill_heading = (label.startswith("skill invocation") or
                         re.match(r"event \d+.*skill invocation", label) is not None)
        mode_heading = (label.startswith("mode started") or label.startswith("mode ended") or
                        label.startswith("mode analysis cutoff") or
                        re.match(r"event \d+.*mode boundary", label) is not None)
        if not skill_heading and not mode_heading:
            continue
        body_text = "\n".join(line for _, line in body)
        found = STAMP.search(title)
        if not found:
            timestamp_line = next((line for _, line in body if line.startswith("Timestamp:")), "")
            found = STAMP.search(timestamp_line)
        if not found:
            analysis.issues.append(f"{title} lacks a timestamp")
            continue
        stamp = parse_timestamp(found.group())
        description = title + "\n" + body_text
        if skill_heading:
            add_skill(stamp, position, description)
        else:
            action = ("cutoff" if label.startswith("mode analysis cutoff") else
                      "start" if label.startswith("mode started") else
                      "end" if label.startswith("mode ended") else
                      "start" if re.search(r"\bboundary:\s*start\b", body_text, re.I) else
                      "end" if re.search(r"\bboundary:\s*end\b", body_text, re.I) else
                      "cutoff" if re.search(r"\bboundary:\s*(?:analysis )?cutoff\b", body_text, re.I) else None)
            if action:
                add_boundary(stamp, position, description, action)
            else:
                analysis.issues.append(f"{title} has no start/end action")
    if invalid_metadata:
        analysis.last_activity = None
    return explicit_starts, explicit_ends, cutoffs


def _choose_starts(analysis, explicit_starts):
    chosen = {}
    ambiguous_routes = set()
    for invocation in analysis.invocations:
        if invocation.name != "using-agent-skills":
            continue
        matches = [mode for mode, pattern in ROUTES.items() if pattern.search(invocation.comment)]
        if len(matches) > 1:
            ambiguous_routes.update(matches)
            analysis.issues.append("ambiguous routing comment for " + ", ".join(matches))
    for mode in LIFECYCLE_MODES:
        explicit = explicit_starts[mode]
        routes = [Boundary(mode, invocation.at, invocation.position, "routing")
                  for invocation in analysis.invocations if _route_mode(invocation) == mode]
        anchors = [Boundary(mode, invocation.at, invocation.position, "anchor")
                   for invocation in analysis.invocations if invocation.name == ANCHORS[mode]]
        for source, candidates in (("explicit", explicit), ("routing", routes), ("anchor", anchors)):
            if source != "explicit" and mode in ambiguous_routes:
                break
            if candidates:
                if source != "anchor" and len(candidates) > 1:
                    analysis.issues.append(f"{mode} has conflicting {source} starts")
                else:
                    chosen[mode] = candidates[0]
                break
    previous = None
    for mode in LIFECYCLE_MODES:
        candidate = chosen.get(mode)
        if candidate is None:
            continue
        if previous and (candidate.position <= previous.position or candidate.at < previous.at):
            analysis.issues.append(f"{mode} starts before or at {previous.mode}; boundary unresolved")
            chosen.pop(mode)
        else:
            previous = candidate
    return chosen


def _resolve_analysis_span(analysis, starts, ends, cutoffs):
    """Analysis has no inferred endpoint; a cutoff freezes its observed subtotal."""
    candidates = starts[ANALYSIS_MODE]
    if not candidates:
        if ends[ANALYSIS_MODE] or cutoffs:
            analysis.issues.append("Timing Analysis start unavailable")
            analysis.analysis_boundaries_invalid = True
        return None, None
    if len(candidates) != 1:
        analysis.issues.append("Timing Analysis has conflicting explicit starts")
        analysis.analysis_boundaries_invalid = True
        return min(candidates, key=lambda item: (item.at, item.position)), None
    start = candidates[0]
    endpoints = cutoffs if cutoffs else ends[ANALYSIS_MODE]
    if not endpoints:
        analysis.issues.append("Timing Analysis end unavailable: missing explicit end or cutoff")
        return start, None
    if len(endpoints) != 1:
        analysis.issues.append("Timing Analysis has conflicting explicit endpoints")
        return start, None
    end = endpoints[0]
    identity_conflict = _identity_conflict(start, end)
    if identity_conflict:
        analysis.issues.append("Timing Analysis " + identity_conflict)
        analysis.analysis_boundaries_invalid = True
        return start, None
    if end.position <= start.position or end.at < start.at:
        analysis.issues.append("Timing Analysis endpoint precedes start")
        return start, None
    if analysis.last_activity is None or end.at > analysis.last_activity:
        analysis.issues.append("Timing Analysis endpoint exceeds or lacks Last activity")
        return start, None
    source = "explicit"
    if cutoffs:
        source = "explicit cutoff; partial interval; true mode end remains unavailable"
        analysis.last_activity = end.at
        analysis.invocations = [item for item in analysis.invocations
                                if item.position < end.position and item.at <= end.at]
        for boundaries in (starts, ends):
            for mode in boundaries:
                boundaries[mode] = [item for item in boundaries[mode]
                                    if item.position <= end.position and item.at <= end.at]
    if not start.invocation_id or not end.invocation_id:
        source += "; local timing only; invocation identity unavailable"
    return start, Span(ANALYSIS_MODE, start.at, end.at, start.position, end.position, source,
                       invocation_id=start.invocation_id)


def _apply_analysis_span(analysis, start, child):
    if analysis.analysis_boundaries_invalid:
        affected = [span for span in analysis.spans.values() if start is None or span.end > start.at]
        for span in affected:
            analysis.parent_spans[span.mode] = analysis.spans.pop(span.mode)
        return
    if start is None:
        return
    # An unresolved child is unassigned, never silently charged to its parent.
    end = child.end if child else analysis.last_activity
    overlaps = [span for span in analysis.spans.values()
                if span.start < end and start.at < span.end]
    if any(start.parent_invocation_id == "None" or
           (start.parent_invocation_id is not None and parent.invocation_id is not None
            and start.parent_invocation_id != parent.invocation_id) for parent in overlaps):
        analysis.issues.append("Timing Analysis parent identity does not match overlapping phase")
        for parent in overlaps:
            analysis.parent_spans[parent.mode] = analysis.spans.pop(parent.mode)
        return
    if any(start.at < parent.start or end > parent.end or
           start.position < parent.start_position or
           (child and child.end_position > parent.end_position) for parent in overlaps):
        analysis.issues.append("Timing Analysis overlaps a phase without containment")
        for parent in overlaps:
            analysis.parent_spans[parent.mode] = analysis.spans.pop(parent.mode)
        return
    for parent in overlaps:
        analysis.parent_spans[parent.mode] = parent
        parts = tuple((left, right) for left, right in
                      ((parent.start, start.at), (end, parent.end)) if left < right)
        analysis.spans[parent.mode] = Span(parent.mode, parent.start, parent.end,
                                          parent.start_position, parent.end_position,
                                          parent.source + "; excludes Timing Analysis child", parts,
                                          parent.invocation_id)
        if start.parent_invocation_id is None or parent.invocation_id is None:
            note = "; local timing only; parent identity unavailable"
            analysis.spans[parent.mode] = replace(analysis.spans[parent.mode],
                                                  source=analysis.spans[parent.mode].source + note)
            if child:
                child = replace(child, source=child.source + note)
    if child:
        analysis.spans[ANALYSIS_MODE] = child


def _build_spans(analysis, starts, explicit_ends, analysis_start=None, analysis_span=None):
    if not analysis.invocations or analysis.last_activity is None:
        return
    first = analysis.invocations[0]
    if any(invocation.at > next_invocation.at for invocation, next_invocation in zip(analysis.invocations, analysis.invocations[1:])):
        analysis.issues.append("Invocation timestamps are backward")
        return
    if analysis.last_activity < analysis.invocations[-1].at:
        analysis.issues.append("Last activity precedes the final invocation")
        return
    ordered = [starts[mode] for mode in LIFECYCLE_MODES if mode in starts]
    if not ordered and analysis_start:
        ordered = [analysis_start]
    if ordered and first.position < ordered[0].position:
        boundary = ordered[0]
        analysis.spans["Init"] = Span("Init", first.at, boundary.at, first.position, boundary.position, "before first phase")
    for index, mode in enumerate(LIFECYCLE_MODES):
        start = starts.get(mode)
        if start is None:
            continue
        ends = explicit_ends[mode]
        following_index = next((later_index for later_index in range(index + 1, len(LIFECYCLE_MODES))
                                if LIFECYCLE_MODES[later_index] in starts), None)
        following = starts[LIFECYCLE_MODES[following_index]] if following_index is not None else None
        if len(ends) > 1:
            analysis.issues.append(f"{mode} has conflicting explicit ends")
            continue
        if ends:
            end = ends[0]
            identity_conflict = _identity_conflict(start, end)
            if identity_conflict:
                analysis.issues.append(f"{mode} {identity_conflict}")
                continue
            if end.position <= start.position or end.at < start.at:
                analysis.issues.append(f"{mode} explicit end precedes start")
                continue
            if following and (end.position > following.position or end.at > following.at):
                analysis.issues.append(f"{mode} explicit end overlaps next phase")
                continue
        elif following and following_index > index + 1:
            missing = ", ".join(LIFECYCLE_MODES[index + 1:following_index])
            analysis.issues.append(f"{mode} end unresolved: missing {missing} boundary")
            continue
        elif following:
            end = following
        else:
            end = Boundary(mode, analysis.last_activity, len(analysis.invocations) + len(analysis.issues) + len(analysis.rows) + 10_000, "turn end")
        if end.at > analysis.last_activity:
            analysis.issues.append(f"{mode} end exceeds Last activity")
            continue
        analysis.spans[mode] = Span(mode, start.at, end.at, start.position, end.position, start.source,
                                    invocation_id=start.invocation_id)
    _apply_analysis_span(analysis, analysis_start, analysis_span)
    if analysis.spans or analysis.parent_spans:
        observed_start = min(first.at, *(span.start for span in
                                        (*analysis.spans.values(), *analysis.parent_spans.values())))
        observed_seconds = int((analysis.last_activity - observed_start).total_seconds())
        analysis.unassigned_seconds = observed_seconds - sum(span.seconds for span in analysis.spans.values())
        if analysis.unassigned_seconds < 0:
            analysis.issues.append("Mode spans overlap")
            analysis.spans.clear()


def _build_rows(analysis, exclusions):
    for index, invocation in enumerate(analysis.invocations):
        end = analysis.invocations[index + 1].at if index + 1 < len(analysis.invocations) else analysis.last_activity
        if end is None or end < invocation.at:
            continue
        active = next((span for span in sorted(analysis.spans.values(), key=lambda span: span.mode != ANALYSIS_MODE)
                       if span.start_position <= invocation.position < span.end_position), None)
        mode = active.mode if active else "Unassigned"
        interval = next(((start, finish) for start, finish in active.intervals
                         if start <= invocation.at < finish), None) if active else None
        clipped_end = min(end, interval[1]) if interval else invocation.at if active else end
        seconds = max(0, int((clipped_end - invocation.at).total_seconds()))
        visible = (mode != "Unassigned" and invocation.name not in exclusions
                   and invocation.name != "using-agent-skills"
                   and not (invocation.name == "agent-task" and seconds == 0))
        analysis.rows.append(Row(invocation.index, invocation.name, mode, invocation.at, clipped_end, seconds, visible))


def analyze_log(text, exclude_skills=()):
    """Return independent analyses for every raw turn in text."""
    analyses = []
    for turn_id, block in _turn_blocks(text):
        analysis = TurnAnalysis(turn_id, None)
        starts, ends, cutoffs = _events(turn_id, block, analysis)
        analysis_start, analysis_span = _resolve_analysis_span(analysis, starts, ends, cutoffs)
        selected = _choose_starts(analysis, starts)
        _build_spans(analysis, selected, ends, analysis_start, analysis_span)
        _build_rows(analysis, set(exclude_skills))
        analyses.append(analysis)
    return analyses


def combine_turns(turns):
    """Sum independently resolved turn intervals without counting time between turns."""
    eligible = [turn for turn in turns if turn.invocations and turn.spans and turn.last_activity]
    if not eligible:
        raise ValueError("no turns have resolvable invocation timing")
    anchor = datetime(2000, 1, 1, tzinfo=timezone.utc)
    combined = TurnAnalysis("log", anchor)
    combined.aggregate = True
    combined.invocations.append(Invocation(1, anchor, "agent-task", "log aggregate", 0))
    cursor = anchor
    for mode in ("Init",) + MODES:
        present = [turn.spans[mode] for turn in eligible if mode in turn.spans]
        if not present:
            continue
        seconds = sum(span.seconds for span in present)
        end = cursor + timedelta(seconds=seconds)
        source = f"sum of {len(present)} turn{'s' if len(present) != 1 else ''}"
        if any("partial interval" in span.source for span in present):
            source += "; includes partial interval; true mode end remains unavailable"
        if any("identity unavailable" in span.source for span in present):
            source += "; includes local timing only; identity unavailable"
        combined.spans[mode] = Span(mode, cursor, end, len(combined.spans), len(combined.spans) + 1,
                                    source)
        cursor = end
    for turn_number, turn in enumerate(eligible, 1):
        for row in turn.rows:
            name = f"T{turn_number} · {row.name}" if len(eligible) > 1 else row.name
            combined.rows.append(Row(len(combined.rows) + 1, name, row.mode, row.start, row.end,
                                     row.seconds, row.visible))
    combined.unassigned_seconds = sum(turn.unassigned_seconds for turn in eligible)
    combined.last_activity = cursor + timedelta(seconds=combined.unassigned_seconds)
    combined.issues = [f"{turn.turn_id}: {issue}" for turn in turns for issue in turn.issues]
    return combined


def _duration(seconds):
    minutes, remainder = divmod(seconds, 60)
    return f"{minutes}m{remainder:02d}s" if minutes else f"{remainder}s"


def _mode_source(turn, theme, display_zone=None):
    import json
    display_zone = display_zone if display_zone is not None else presentation.resolve_os_timezone()
    colors = ({"background": "#0b1220", "text": "#f8fafc", "bar": "#3b82f6", "edge": "#1d4ed8", "marker": "#93c5fd"}
              if theme == "dark" else
              {"background": "#ffffff", "text": "#0f172a", "bar": "#2563eb", "edge": "#1d4ed8", "marker": "#1d4ed8"})
    section = "#142037" if theme == "dark" else "#eef2ff"
    css = (f".grid .tick text {{ fill: {colors['text']} !important; }} "
           f".grid .tick line, .grid path {{ stroke: {colors['marker']} !important; }} "
           f".section0 {{ fill: {section} !important; }} "
           f".sectionTitle0, .titleText {{ fill: {colors['text']} !important; }} "
           f".done0 {{ fill: {colors['bar']} !important; stroke: {colors['edge']} !important; }} "
           ".doneText0 { fill: #ffffff !important; font-weight: 700 !important; } "
           f".milestone {{ fill: {colors['marker']} !important; stroke: {colors['marker']} !important; }} "
           f".milestoneText {{ fill: {colors['text']} !important; font-weight: 700 !important; }}")
    settings = presentation.mermaid_config("gantt", layout={"useWidth": 1900, "leftPadding": 240})
    settings["theme"] = "base"
    settings["themeVariables"].update(
        background=colors["background"], primaryTextColor=colors["text"],
        doneTaskBkgColor=colors["bar"], doneTaskBorderColor=colors["edge"],
        taskTextColor="#ffffff", taskTextDarkColor="#ffffff", taskTextOutsideColor=colors["text"])
    settings["themeCSS"] += " " + css
    if turn.aggregate:
        settings["themeCSS"] += " .grid .tick text { display: none !important; }"
    title = ("Elapsed time by mode (cumulative elapsed; turn gaps excluded)" if turn.aggregate
             else f"Elapsed time by mode ({display_zone.key}; local time with offset)")
    lines = [f"%%{{init: {json.dumps(settings, separators=(',', ':'))}}}%%", "gantt",
             f"    title {title}", "    dateFormat x", "    axisFormat %H:%M %Z"]
    for number, (mode, span) in enumerate(turn.spans.items(), 1):
        for part, (start, end) in enumerate(span.intervals, 1):
            stamp = (start.astimezone(timezone.utc) - datetime(1970, 1, 1, tzinfo=timezone.utc)) // timedelta(milliseconds=1)
            seconds = int((end.astimezone(timezone.utc) - start.astimezone(timezone.utc)).total_seconds())
            label = "INIT" if mode == "Init" else mode.upper()
            if seconds == 0:
                lines.append(f"    START :milestone, mode{number}p{part}, {stamp}, 0s")
            else:
                lines.append(f"    {label} {_duration(seconds)} :done, mode{number}p{part}, {stamp}, {seconds}s")
    return "\n".join(lines) + "\n", colors["background"]


def _skill_svg(turn, theme):
    dark = theme == "dark"
    bg, band, text, accent, bar, grid = (("#0b1220", "#142037", "#f8fafc", "#93c5fd", "#60a5fa", "#64748b") if dark else
                                         ("#ffffff", "#eef2ff", "#0f172a", "#1d4ed8", "#2563eb", "#94a3b8"))
    groups = [(mode, [row for row in turn.rows if row.visible and row.mode == mode])
              for mode in ("Init",) + MODES]
    groups = [(mode, rows) for mode, rows in groups if rows]
    rows = [row for _, items in groups for row in items]
    label_length = max((len(row.name) for row in rows), default=12)
    bracket_x = 164 if any(mode == ANALYSIS_MODE for mode, _ in groups) else 76
    left = max(410, bracket_x + 114 + label_length * 9)
    width = max(1800, left + 1200)
    plot_width = width - left - 100
    row_height = 58
    top = 145
    height = top + max(1, len(rows)) * row_height + 65
    largest = max((row.seconds for row in rows), default=1)
    scale = max(1, largest)
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="{width}" height="{height}" role="img" aria-label="Skill Elapsed Times">',
           '<title>Skill Elapsed Times</title>',
           '<desc>Elapsed wall-clock seconds between recorded skill invocations; not measured skill execution time.</desc>',
           f'<rect width="{width}" height="{height}" fill="{bg}"/>',
           f'<text x="{width/2:.0f}" y="42" fill="{text}" font-family="Arial, Helvetica, sans-serif" font-size="27" text-anchor="middle">Skill Elapsed Times</text>',
           f'<text x="{left + plot_width/2:.0f}" y="78" fill="{text}" font-family="Arial, Helvetica, sans-serif" font-size="17" text-anchor="middle">Elapsed seconds</text>']
    for tick in range(6):
        value = largest * tick / 5
        x = left + plot_width * tick / 5
        out.append(f'<line x1="{x:.1f}" y1="110" x2="{x:.1f}" y2="{height-35}" stroke="{grid}" stroke-width="1" opacity="0.55"/>')
        out.append(f'<text x="{x:.1f}" y="104" fill="{text}" font-family="Arial, Helvetica, sans-serif" font-size="15" text-anchor="middle">{value:.0f}</text>')
    index = 0
    for group_number, (mode, items) in enumerate(groups):
        group_top = top + index * row_height
        group_bottom = group_top + len(items) * row_height
        if group_number % 2 == 0:
            out.append(f'<rect x="0" y="{group_top}" width="{width}" height="{group_bottom-group_top}" fill="{band}"/>')
        out.append(f'<path d="M {bracket_x+22} {group_top+16} H {bracket_x} V {group_bottom-16} H {bracket_x+22}" fill="none" stroke="{accent}" stroke-width="3" stroke-linecap="round"/>')
        out.append(f'<text x="{bracket_x-12}" y="{(group_top+group_bottom)/2:.1f}" fill="{accent}" font-family="Arial, Helvetica, sans-serif" font-size="18" font-weight="700" text-anchor="end" dominant-baseline="middle">{mode}</text>')
        for row in items:
            y = top + index * row_height + row_height / 2
            bar_width = plot_width * row.seconds / scale
            out.append(f'<text x="{left-22}" y="{y:.1f}" fill="{text}" font-family="Arial, Helvetica, sans-serif" font-size="17" text-anchor="end" dominant-baseline="middle">{escape(row.name)}</text>')
            if row.seconds:
                out.append(f'<rect x="{left}" y="{y-15:.1f}" width="{max(4,bar_width):.1f}" height="30" fill="{bar}"/>')
                value_x = min(width - 20, left + max(4,bar_width) + 10)
                anchor = "end" if value_x == width - 20 else "start"
                out.append(f'<text x="{value_x:.1f}" y="{y:.1f}" fill="{text}" font-family="Arial, Helvetica, sans-serif" font-size="17" font-weight="700" text-anchor="{anchor}" dominant-baseline="middle">{row.seconds}</text>')
            else:
                out.append(f'<line x1="{left}" y1="{y-15:.1f}" x2="{left}" y2="{y+15:.1f}" stroke="{bar}" stroke-width="3"/>')
            index += 1
    if not rows:
        out.append(f'<text x="{width/2:.0f}" y="{top+20}" fill="{text}" font-family="Arial, Helvetica, sans-serif" font-size="18" text-anchor="middle">No visible skill rows</text>')
    out.append('</svg>')
    return ("\n".join(out) + "\n").encode()


def _append_mode_duration_key(root, turn, theme, box):
    """Keep exact values inside readable bars when a proportional Gantt bar is narrow."""
    import xml.etree.ElementTree as ET
    namespace = "http://www.w3.org/2000/svg"
    width, original_height = float(box[2]), float(box[3])
    entries = [(mode, span) for mode, span in turn.spans.items() if span.seconds > 0]
    if not entries:
        return original_height
    panel_height = 58 + len(entries) * 44
    panel_top = original_height
    panel_color = "#142037" if theme == "dark" else "#eef2ff"
    label_color = "#f8fafc" if theme == "dark" else "#0f172a"
    bar_color = "#3b82f6" if theme == "dark" else "#2563eb"
    left = 240 if width >= 600 else 24
    bar_width = min(260, width - left - 24)
    root.set("viewBox", f"{box[0]} {box[1]} {box[2]} {original_height + panel_height:g}")
    root.set("height", f"{original_height + panel_height:g}")
    ET.SubElement(root, f"{{{namespace}}}rect", {"x": box[0], "y": f"{panel_top:g}",
                  "width": box[2], "height": f"{panel_height:g}", "fill": panel_color})
    title = ET.SubElement(root, f"{{{namespace}}}text", {"x": f"{left:g}", "y": f"{panel_top + 28:g}",
                          "fill": label_color, "font-family": "Arial, Helvetica, sans-serif", "font-size": "17"})
    title.text = "Exact elapsed values (duration keys; display widths not to scale)"
    for index, (mode, span) in enumerate(entries):
        y = panel_top + 43 + index * 44
        ET.SubElement(root, f"{{{namespace}}}rect", {"x": f"{left:g}", "y": f"{y:g}",
                      "width": f"{bar_width:g}", "height": "30", "rx": "3", "fill": bar_color})
        label = ET.SubElement(root, f"{{{namespace}}}text", {"x": f"{left + bar_width / 2:g}",
                              "y": f"{y + 21:g}", "fill": "#ffffff", "font-family": "Arial, Helvetica, sans-serif",
                              "font-size": "16", "font-weight": "700", "text-anchor": "middle"})
        label.text = f"{mode.upper()} {_duration(span.seconds)}"
    return original_height + panel_height


def render_turn(turn, stem, output_dir):
    """Write a complete deterministic dark/light asset set, or reuse it unchanged."""
    import os
    import shutil
    import subprocess
    import tempfile
    import xml.etree.ElementTree as ET
    if not re.fullmatch(r"LOG-[a-z0-9-]+", stem):
        raise ValueError("log stem must be LOG-{slug}")
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]*", turn.turn_id):
        raise ValueError("turn identifier is not filename-safe")
    if not turn.invocations or not turn.spans or turn.last_activity is None:
        raise ValueError("turn has no resolvable invocation timing")
    display_zone = presentation.resolve_os_timezone()
    output_dir = Path(output_dir)
    if output_dir.is_symlink():
        raise ValueError("chart output directory must not be a symlink")
    output_dir.mkdir(parents=True, exist_ok=True)
    base = f"{stem}-{turn.turn_id}"
    paths = []
    sources = {}
    for theme in ("dark", "light"):
        source, background = _mode_source(turn, theme, display_zone)
        mode_base = f"{base}-buckets-{theme}"
        skill_base = f"{base}-skill-elapsed-{theme}"
        mmd = output_dir / f"{mode_base}.mmd"
        mode_svg = output_dir / f"{mode_base}.svg"
        mode_png = output_dir / f"{mode_base}.png"
        skill_svg = output_dir / f"{skill_base}.svg"
        skill_png = output_dir / f"{skill_base}.png"
        paths.extend((mmd, mode_svg, mode_png, skill_svg, skill_png))
        sources[theme] = (source.encode(), background, mmd, mode_svg, mode_png, skill_svg, skill_png)
    existing = {path: path.read_bytes() for path in paths if os.path.lexists(path) and not path.is_symlink() and path.is_file()}
    for path in paths:
        if os.path.lexists(path) and path not in existing:
            raise ValueError(f"existing chart asset is not a regular file: {path}")
    for path in existing:
        if path.is_symlink() or not path.is_file() or path.stat().st_size == 0:
            raise ValueError(f"existing chart asset is not a nonempty regular file: {path}")
        if path.suffix == ".svg":
            ET.parse(path)
        elif path.suffix == ".png" and not path.read_bytes().startswith(b"\x89PNG\r\n\x1a\n"):
            raise ValueError(f"existing PNG is invalid: {path}")
    for theme, (_, _, mmd, mode_svg, mode_png, skill_svg, skill_png) in sources.items():
        theme_paths = (mmd, mode_svg, mode_png, skill_svg, skill_png)
        if any(path in existing for path in theme_paths):
            if mmd not in existing or b"gantt\n" not in existing[mmd] or b"title Elapsed time by mode" not in existing[mmd]:
                raise FileExistsError(f"existing chart source is not renderer-owned: {mmd}")
            if skill_svg in existing and b"<title>Skill Elapsed Times</title>" not in existing[skill_svg]:
                raise FileExistsError(f"existing skill chart is not renderer-owned: {skill_svg}")
    source_changed = any(
        (mmd in existing and existing[mmd] != source) or
        (skill_svg in existing and existing[skill_svg] != _skill_svg(turn, theme))
        for theme, (source, _, mmd, _, _, skill_svg, _) in sources.items()
    )
    presentation_changed = any(
        mode_svg in existing and b'data-invocation-chart-version="2"' not in existing[mode_svg]
        for _, (_, _, _, mode_svg, _, _, _) in sources.items()
    )
    if len(existing) == len(paths) and not source_changed and not presentation_changed:
        return paths
    if shutil.which("mmdc") is None or shutil.which("rsvg-convert") is None:
        raise RuntimeError("mmdc and rsvg-convert are required")
    with tempfile.TemporaryDirectory(prefix="invocation-elapsed-") as temporary:
        temp = Path(temporary)
        staged = {}
        for theme, (source, background, mmd, mode_svg, mode_png, skill_svg, skill_png) in sources.items():
            temp_mmd = temp / mmd.name
            temp_mode_svg = temp / mode_svg.name
            temp_mode_png = temp / mode_png.name
            temp_skill_svg = temp / skill_svg.name
            temp_skill_png = temp / skill_png.name
            temp_mmd.write_bytes(source)
            subprocess.run(["mmdc", "-i", str(temp_mmd), "-o", str(temp_mode_svg), "-w", "1900", "-b", background],
                           check=True, capture_output=True, text=True, env={**os.environ, "TZ": display_zone.key})
            tree = ET.parse(temp_mode_svg)
            root = tree.getroot()
            root.set("data-invocation-chart-version", "2")
            box = root.get("viewBox", "").split()
            if len(box) != 4:
                raise ValueError("Mermaid SVG lacks a viewBox")
            ns = "http://www.w3.org/2000/svg"
            height = _append_mode_duration_key(root, turn, theme, box)
            root.insert(0, ET.Element(f"{{{ns}}}rect", {"x": box[0], "y": box[1],
                                                      "width": box[2], "height": f"{height:g}", "fill": background}))
            ET.register_namespace("", ns)
            tree.write(temp_mode_svg, encoding="utf-8", xml_declaration=True)
            subprocess.run(["rsvg-convert", "-o", str(temp_mode_png), str(temp_mode_svg)], check=True, capture_output=True, text=True)
            temp_skill_svg.write_bytes(_skill_svg(turn, theme))
            subprocess.run(["rsvg-convert", "-o", str(temp_skill_png), str(temp_skill_svg)], check=True, capture_output=True, text=True)
            for target, candidate in ((mmd, temp_mmd), (mode_svg, temp_mode_svg), (mode_png, temp_mode_png),
                                      (skill_svg, temp_skill_svg), (skill_png, temp_skill_png)):
                if os.path.lexists(target) and (target.is_symlink() or not target.is_file()):
                    raise FileExistsError(f"chart path is not a regular file: {target}")
                if candidate.suffix == ".svg":
                    ET.parse(candidate)
                elif candidate.suffix == ".png" and not candidate.read_bytes().startswith(b"\x89PNG\r\n\x1a\n"):
                    raise ValueError(f"invalid PNG: {candidate}")
                staged[target] = candidate
        for target in staged:
            if target in existing and target.read_bytes() != existing[target]:
                raise RuntimeError(f"chart asset changed during rendering: {target}")
            if target not in existing and os.path.lexists(target):
                raise RuntimeError(f"chart path appeared during rendering: {target}")
        for target, candidate in staged.items():
            if target not in existing:
                descriptor = os.open(target, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o644)
                with os.fdopen(descriptor, "wb") as handle:
                    handle.write(candidate.read_bytes())
            elif existing[target] != candidate.read_bytes():
                descriptor, temporary_name = tempfile.mkstemp(prefix=f".{target.name}.", dir=output_dir)
                try:
                    with os.fdopen(descriptor, "wb") as handle:
                        handle.write(candidate.read_bytes())
                    if target.is_symlink() or target.read_bytes() != existing[target]:
                        raise RuntimeError(f"chart asset changed during rendering: {target}")
                    os.replace(temporary_name, target)
                finally:
                    if os.path.lexists(temporary_name):
                        os.unlink(temporary_name)
    return paths


def renderer_link(stem, log_document=None, repository_root=None):
    """Link to this copied renderer from the actual containing log document."""
    inferred_root = (Path(log_document).absolute().parent.parent if log_document is not None
                     else Path(__file__).resolve().parents[3])
    root = naming.repository_root(repository_root if repository_root is not None else inferred_root)
    directory, _, _ = naming.resolve_location(root, "LOG")
    document = Path(log_document).absolute() if log_document is not None else directory / (stem + ".md")
    return naming.document_link(document, Path(__file__).resolve())


def markdown_for_turn(turn, stem, log_document=None, repository_root=None):
    """Return links and exact values for inclusion above a raw turn."""
    base = f"{stem}-{turn.turn_id}"
    reference = renderer_link(stem, log_document, repository_root)
    lines = [f"### Invocation Elapsed Time: {turn.turn_id}", "",
             "These intervals are elapsed wall-clock time between recorded markers, not measured skill execution time.", "",
             "#### Elapsed time by mode", "",
             f"![Elapsed time by mode, dark theme](assets/{base}-buckets-dark.png)", "",
             f"[Light mode chart](assets/{base}-buckets-light.png) · [Dark SVG](assets/{base}-buckets-dark.svg) · [Light SVG](assets/{base}-buckets-light.svg) · [Dark Mermaid timeline source](assets/{base}-buckets-dark.mmd) · [Light Mermaid timeline source](assets/{base}-buckets-light.mmd) · [Renderer and duration key]({reference})", "",
             "| Mode | Boundary source | Elapsed |", "| --- | --- | ---: |"]
    for mode, span in turn.spans.items():
        lines.append(f"| {mode} | {span.source} | {_duration(span.seconds)} |")
    lines += ["", f"Unassigned between-mode or terminal gaps: {_duration(turn.unassigned_seconds)}.", "",
              "#### Skill Elapsed Times", "",
              f"![Skill Elapsed Times, dark theme](assets/{base}-skill-elapsed-dark.png)", "",
              f"[Light skill chart](assets/{base}-skill-elapsed-light.png) · [Dark SVG](assets/{base}-skill-elapsed-dark.svg) · [Light SVG](assets/{base}-skill-elapsed-light.svg)", "",
              "| Group | Invocation | Skill | Elapsed |", "| --- | ---: | --- | ---: |"]
    for row in turn.rows:
        if row.visible:
            lines.append(f"| {row.mode} | {row.index} | `{row.name}` | {_duration(row.seconds)} |")
    lines += ["", "| Mode | Total | Visible rows | Not shown |", "| --- | ---: | ---: | ---: |"]
    for mode, span in turn.spans.items():
        shown = sum(row.seconds for row in turn.rows if row.visible and row.mode == mode)
        if shown > span.seconds:
            raise ValueError(f"visible {mode} intervals exceed the mode total")
        lines.append(f"| {mode} | {_duration(span.seconds)} | {_duration(shown)} | {_duration(span.seconds - shown)} |")
    lines += ["", "Not shown includes routing, zero-second root, explicit example exclusions, and any uncovered portion within a mode; those intervals are never reassigned to a visible skill."]
    if turn.issues:
        lines += ["", "Unresolved evidence: " + "; ".join(escape(issue) for issue in turn.issues) + "."]
    return "\n".join(lines) + "\n"


def markdown_for_log(turns, combined, stem, log_document=None, repository_root=None):
    """Describe the one log-level chart pair and retain each turn's source totals."""
    fragment = markdown_for_turn(combined, stem, log_document, repository_root)
    intro = ("### Invocation Elapsed Time: all turns\n\n"
             "Chart totals sum independently calculated turn intervals; inter-turn gaps are excluded. "
             "T1, T2, and later prefixes identify eligible turns in source order.\n\n")
    fragment = fragment.replace("### Invocation Elapsed Time: log\n\n", intro, 1)
    modes = ("Init",) + MODES
    table = ["| Label | Turn ID | " + " | ".join(modes) + " | Unassigned | Evidence |",
             "| --- | --- | " + " | ".join("---:" for _ in modes) + " | ---: | --- |"]
    eligible_number = 0
    for turn in turns:
        turn_id = turn.turn_id.replace("|", "\\|").replace("<", "&lt;").replace(">", "&gt;")
        issue_text = "; ".join(turn.issues).replace("|", "\\|").replace("<", "&lt;").replace(">", "&gt;")
        if turn.invocations and turn.spans and turn.last_activity:
            eligible_number += 1
            cells = [_duration(turn.spans[mode].seconds) if mode in turn.spans else "—"
                     for mode in modes]
            table.append(f"| T{eligible_number} | {turn_id} | " + " | ".join(cells) +
                         f" | {_duration(turn.unassigned_seconds)} | " +
                         (issue_text if turn.issues else "resolved") + " |")
        else:
            table.append(f"| — | {turn_id} | " + " | ".join("—" for _ in modes) + " | — | " +
                         (issue_text if turn.issues else "no eligible invocations") + " |")
    parents = [(turn.turn_id, span) for turn in turns for span in turn.parent_spans.values()]
    if parents:
        table += ["", "Parent intervals are non-additive evidence; leaf totals exclude Timing Analysis children.", "",
                  "| Turn ID | Parent mode | Recorded start | Recorded endpoint | Parent elapsed |",
                  "| --- | --- | --- | --- | ---: |"]
        for turn_id, span in parents:
            safe_id = escape(turn_id).replace("|", "\\|")
            table.append(f"| {safe_id} | {span.mode} | {span.start.isoformat()} | {span.end.isoformat()} | {_duration(span.seconds)} |")
    return fragment.replace("#### Elapsed time by mode\n", "\n".join(table) + "\n\n#### Elapsed time by mode\n", 1)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--log", required=True, type=Path)
    parser.add_argument("--output-dir", required=True, type=Path)
    parser.add_argument("--repository-root", type=Path,
                        help="target repository for configured LOG locations, including sibling roots")
    parser.add_argument("--exclude-skill", action="append", default=[], help="Example-specific visible-row exclusion; interval remains in the mode total")
    args = parser.parse_args()
    try:
        # Validate location configuration before producing any chart assets.
        renderer_link(args.log.stem, args.log, args.repository_root)
    except (OSError, ValueError, RuntimeError) as error:
        print(f"Invocation charts unavailable: {error}", file=sys.stderr)
        return 1
    turns = analyze_log(args.log.read_text(encoding="utf-8"), exclude_skills=set(args.exclude_skill))
    try:
        combined = combine_turns(turns)
    except ValueError as error:
        print(f"Invocation charts unavailable: {error}")
        return
    markdown = markdown_for_log(turns, combined, args.log.stem, args.log, args.repository_root)
    render_turn(combined, args.log.stem, args.output_dir)
    print(markdown)


if __name__ == "__main__":
    sys.exit(main())
