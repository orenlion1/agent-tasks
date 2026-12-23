#!/usr/bin/env python3
"""Read-only structural validation of a marked task-wide Timing Analysis report.

This validates the report contract, not the truth or actionability of its claims.
Semantic evidence review is still required. Ordinary frozen reruns do not invoke
this gate; enabled new reports and explicitly authorized repairs do.
"""

import argparse
from datetime import datetime
import json
from pathlib import Path
import re
import sys
from urllib.parse import unquote, urlsplit


START = "<!-- agent-task-timing-analysis:start -->"
END = "<!-- agent-task-timing-analysis:end -->"
VIEWS = (
    "End-to-end Gantt timeline", "Evidence-driven sequence",
    "Copilot Request-to-Review Latency", "Review Feedback Loop",
    "Timing Totals", "Per-Mode Model Usage",
)
MODES = {"init", "spec", "plan", "ship", "build-all", "timing-analysis"}
RECOMMENDATIONS = ["Mode", "Metric", "Value", "Coverage", "Limitation", "Action"]
EVIDENCE_HEADERS = {"mode", "mode or scope", "lane", "phase", "interval"}
LABELS = ("**Key takeaway:**", "**Key suggestion:**")
HIDDEN = "\x00"
HEADING = re.compile(r"^ {0,3}(#{1,6})\s+(.+?)(?:\s+#+)?\s*$")


def visible_lines(source):
    """Mask non-prose while keeping barriers so hidden blocks break adjacency."""
    lines = []
    fence = None
    comment = False
    html = []
    for line in source.splitlines():
        if fence:
            if re.fullmatch(r" {0,3}" + re.escape(fence[0]) +
                            r"{" + str(len(fence)) + r",}\s*", line):
                fence = None
            lines.append(HIDDEN)
            continue
        if not comment:
            opening_html = re.match(r"^ {0,3}<([A-Za-z][\w:-]*)(?=\s|/?>|$)", line)
            if html or opening_html:
                # Raw HTML can suppress Markdown parsing, including labels and
                # markers. Conservatively mask the whole element, with nesting.
                for tag in re.finditer(r"<(/?)([A-Za-z][\w:-]*)(?=\s|/?>|$)([^>]*)>?", line):
                    closing, name, tail = tag.groups()
                    name = name.lower()
                    if closing:
                        if html and html[-1] == name:
                            html.pop()
                    elif name not in {"br", "hr", "img", "input", "link", "meta", "wbr"} and not tail.rstrip().endswith("/"):
                        html.append(name)
                lines.append(HIDDEN)
                continue
            opening = re.match(r"^ {0,3}(`{3,}|~{3,})", line)
            if opening:
                fence = opening.group(1)
                lines.append(HIDDEN)
                continue
            if line in (START, END):
                lines.append(line)
                continue
        if comment or "<!--" in line:
            # Conservatively hide the entire comment-bearing line, including
            # inline prose. A label hidden in a comment can never count.
            rest = line
            while rest:
                token = "-->" if comment else "<!--"
                if token not in rest:
                    break
                rest = rest.split(token, 1)[1]
                comment = not comment
            lines.append(HIDDEN)
        elif line.startswith(("    ", "\t")):
            lines.append(HIDDEN)
        else:
            lines.append(line)
    return lines


def selected_view_names(selection):
    if selection is None:
        return VIEWS
    if (not isinstance(selection, (list, tuple)) or not selection
            or any(not isinstance(view, str) or view not in VIEWS for view in selection)
            or len(set(selection)) != len(selection)):
        raise ValueError("Selected views must be nonempty, unique supported view names")
    return tuple(selection)


def report_sections(source, selected_views=None):
    required = selected_view_names(selected_views)
    lines = visible_lines(source)
    if lines.count(START) != 1 or lines.count(END) != 1:
        raise ValueError("Expected exactly one visible task-wide report marker pair")
    start, end = lines.index(START), lines.index(END)
    if start >= end:
        raise ValueError("Report markers are reversed")
    for line in lines[:start]:
        heading = HEADING.match(line)
        if heading and len(heading[1]) <= 2 and (
                heading[2].startswith("Turn:") or heading[2] == "Analytics Prelude"):
            raise ValueError("Task-wide report must precede raw turns and Analytics Preludes")
    other_report = False
    other_views = set()
    for line in lines[:start] + lines[end + 1:] + ["## End"]:
        heading = HEADING.match(line)
        if not heading:
            continue
        if len(heading[1]) <= 2:
            if set(required).issubset(other_views):
                raise ValueError("Ambiguous second unmarked task-wide Timing Analysis report")
            other_report = len(heading[1]) == 2 and heading[2] == "Timing Analysis"
            other_views = set()
        elif other_report and len(heading[1]) == 3 and heading[2] in VIEWS:
            other_views.add(heading[2])
    report = lines[start + 1:end]
    while report and not report[0].strip():
        report.pop(0)
    if not report or report.pop(0) != "## Timing Analysis":
        raise ValueError("Marked region must begin with ## Timing Analysis")

    sections = {view: [] for view in required}
    scoped = {view: [] for view in required}
    all_paragraphs = []
    seen = set()
    owner = None
    view_owner = None
    paragraph = []

    def flush():
        if paragraph:
            text = "\n".join(paragraph)
            all_paragraphs.append(text)
            if view_owner is not None:
                scoped[view_owner].append(text)
            if owner is not None:
                sections[owner].append(text)
            elif any(label in text for label in LABELS):
                raise ValueError("Interpretation pair is outside a required view's direct scope")
            paragraph.clear()

    for line in report + [""]:
        if paragraph and re.fullmatch(r" {0,3}(?:=+|-+)\s*", line):
            raise ValueError("A Setext heading leaves the task-wide report scope")
        heading = HEADING.match(line)
        if heading:
            flush()
            level, title = len(heading.group(1)), heading.group(2)
            if level <= 2:
                raise ValueError("Raw turn, prelude, or another report heading inside task-wide region")
            if title in VIEWS and title not in sections:
                raise ValueError(f"Unselected view is present: {title}")
            owner = title if level == 3 and title in sections else None
            if level == 3:
                view_owner = owner
            if owner:
                if owner in seen:
                    raise ValueError(f"Duplicate view: {owner}")
                seen.add(owner)
        elif not line.strip() or line == HIDDEN:
            flush()
            if line == HIDDEN and owner is not None:
                sections[owner].append(HIDDEN)
        else:
            paragraph.append(line)
    if seen != set(required):
        raise ValueError("Missing required views: " + ", ".join(sorted(set(required) - seen)))
    return sections, scoped, all_paragraphs


def check_pairs(sections):
    for view, paragraphs in sections.items():
        positions = []
        for label in LABELS:
            if sum(paragraph.count(label) for paragraph in paragraphs) != 1:
                raise ValueError(f"{view}: expected exactly one {label} paragraph")
            index = next(i for i, paragraph in enumerate(paragraphs) if label in paragraph)
            paragraph = paragraphs[index]
            if not paragraph.startswith(label) or not paragraph[len(label):].strip(" \t\n*_`"):
                raise ValueError(f"{view}: {label} must start a nonempty prose paragraph")
            positions.append(index)
        if positions[1] != positions[0] + 1:
            raise ValueError(f"{view}: takeaway and suggestion must be separate adjacent paragraphs")


def tables(paragraphs):
    for paragraph in paragraphs:
        lines = paragraph.splitlines()
        if len(lines) < 2 or not all(line.startswith("|") and line.endswith("|") for line in lines):
            continue
        rows = [[cell.strip() for cell in re.split(r"(?<!\\)\|", line)[1:-1]] for line in lines]
        if not all(re.fullmatch(r":?-{3,}:?", cell) for cell in rows[1]):
            continue
        if any(len(row) != len(rows[0]) for row in rows[1:]):
            raise ValueError("Inconsistent Markdown table column count")
        yield rows[0], rows[2:]


def _aware_instant(value):
    try:
        instant = datetime.fromisoformat(value.strip("`").replace("Z", "+00:00"))
    except ValueError as error:
        raise ValueError(f"Invalid sequence timestamp: {value}") from error
    if instant.tzinfo is None or instant.utcoffset() is None:
        raise ValueError(f"Sequence timestamp lacks an offset: {value}")
    return instant


def _sequence_gap(previous, current):
    if previous is None:
        return "Start"
    seconds = (current - previous).total_seconds()
    if seconds < 0:
        raise ValueError("Sequence checkpoints decrease in time")
    if seconds == 0:
        return "Same recorded time"
    if seconds < 1:
        return "<1s"
    hours, remainder = divmod(int(seconds), 3600)
    minutes, seconds = divmod(remainder, 60)
    if hours:
        return f"{hours}h {minutes:02d}m {seconds:02d}s"
    return f"{minutes}m {seconds:02d}s" if minutes else f"{seconds}s"


def _sequence_view(source):
    raw_lines = source.splitlines(keepends=True)
    visible = visible_lines(source)
    if visible.count(START) != 1 or visible.count(END) != 1:
        raise ValueError("Sequence coverage requires one marked report")
    start, end = visible.index(START), visible.index(END)
    if start >= end:
        raise ValueError("Sequence coverage requires ordered report markers")
    report_lines = raw_lines[start + 1:end]
    report_visible = visible[start + 1:end]
    cutoff_match = re.search(r"Frozen cutoff:\s*`([^`]+)`", "\n".join(report_visible))
    if not cutoff_match:
        raise ValueError("Sequence coverage requires an explicit frozen cutoff")
    headings = [index for index, line in enumerate(report_visible)
                if line == "### Evidence-driven sequence"]
    if len(headings) != 1:
        raise ValueError("Sequence coverage requires an Evidence-driven sequence")
    first = headings[0] + 1
    last = next((index for index in range(first, len(report_visible))
                 if re.match(r"^### [^#]", report_visible[index])), len(report_visible))
    view = "".join(report_lines[first:last])
    blocks = []
    for match in re.finditer(r"(?ms)^ {0,3}```mermaid[ \t]*\n(.*?)\n {0,3}```[ \t]*$", view):
        if visible_lines(view[:match.start()] + "VISIBLE_FENCE")[-1] == HIDDEN:
            continue
        if re.search(r"(?m)^sequenceDiagram\s*$", match.group(1)):
            blocks.append((match.group(1), view[:match.end()].count("\n")))
    if len(blocks) != 1:
        raise ValueError("Sequence coverage requires one Mermaid sequenceDiagram")
    block, after_block = blocks[0]
    return _aware_instant(cutoff_match.group(1)), view, block, after_block


def _sequence_inventory(view, after_block):
    lines = visible_lines(view)[after_block:]
    header = ["Checkpoint", "Exact instant", "Source", "Participants",
              "Gap from preceding timed checkpoint"]
    for index, line in enumerate(lines):
        if not line.startswith("|"):
            continue
        cells = [cell.strip() for cell in re.split(r"(?<!\\)\|", line)[1:-1]]
        if cells != header:
            continue
        if index + 1 >= len(lines) or not all(re.fullmatch(r":?-{3,}:?", cell.strip())
                                                for cell in re.split(r"(?<!\\)\|", lines[index + 1])[1:-1]):
            raise ValueError("Sequence event inventory has no divider")
        rows = []
        for row_line in lines[index + 2:]:
            if not row_line.startswith("|"):
                break
            row = [cell.strip() for cell in re.split(r"(?<!\\)\|", row_line)[1:-1]]
            if len(row) != len(header) or not all(row):
                raise ValueError("Sequence event inventory has an incomplete row")
            rows.append(dict(zip(header, row)))
        if not rows:
            raise ValueError("Sequence event inventory is empty")
        return rows
    raise ValueError("Sequence event and participant inventory is missing")


def _sequence_arrows(block):
    participants = {}
    arrows = []
    for line in block.splitlines():
        participant = re.match(r"^\s*participant\s+(\w+)(?:\s+as\s+.+)?$", line)
        if participant:
            alias = participant.group(1)
            participants[alias] = line.split(" as ", 1)[1].strip() if " as " in line else alias
            continue
        if re.search(r"\bafter[- ]cutoff\b", line, re.I):
            break
        arrow = re.match(r"^\s*(\w+)->>(\w+):\s*(.+)$", line)
        if arrow:
            arrows.append(arrow.groups())
    if not arrows:
        raise ValueError("Sequence diagram has no pre-cutoff arrows")
    return participants, arrows


def _raw_turn_lines(source, allow_unmarked=False):
    """Select raw turns/timestamped amendments, excluding report and prelude examples."""
    lines = visible_lines(source)
    if lines.count(START) == lines.count(END) == 0 and allow_unmarked:
        titles = [line for line in lines if line.startswith("# Agent Task Turn Log: ")]
        schemas = [line for line in lines if line.startswith("Schema:")]
        if len(titles) != 1 or schemas != ["Schema: agent-task-turn-log/v1"]:
            raise ValueError("Unmarked raw source requires the canonical turn-log title and schema")
        raw_lines = lines
    else:
        if lines.count(START) != 1 or lines.count(END) != 1 or lines.index(START) >= lines.index(END):
            raise ValueError("Raw invocation coverage requires one ordered visible report marker pair")
        raw_lines = lines[lines.index(END) + 1:]
    in_turn = False
    for line in raw_lines:
        heading = HEADING.match(line)
        if heading and len(heading[1]) <= 2:
            amendment = re.fullmatch(r".+ amendment: (\S+)", heading[2])
            if amendment:
                _aware_instant(amendment[1])
            in_turn = len(heading[1]) == 2 and (heading[2].startswith("Turn:") or bool(amendment))
        if in_turn:
            yield line


def _raw_skill_records(source, cutoff, *, allow_unmarked=False):
    raw = "\n".join(_raw_turn_lines(source, allow_unmarked=allow_unmarked))
    skills = []
    pattern = r"(?ms)^### (Skill invocations? [^\n]+)(?:\n|\Z)(.*?)(?=^### |^## |\Z)"
    for turn in re.split(r"(?m)^## .*$", raw)[1:]:
        contributed = []
        for match in re.finditer(pattern, turn):
            title, body = match.groups()
            parsed = re.fullmatch(r"Skill invocation(s?) (\d+)(?:-(\d+))?\s*(?:—|:)\s*(.+)", title)
            if not parsed:
                raise ValueError("Unsupported grouped or singular skill invocation heading")
            plural, first, last, timestamp = parsed.groups()
            instant = _aware_instant(timestamp)
            if instant > cutoff:
                continue
            names = []
            for line in body.splitlines():
                invocation = re.match(r"^- Invocation:[ \t]*`(\$[\w:-]+)`(?:[ \t]|$)", line)
                direct = re.match(r"^(\$[\w:-]+)(?:[ \t]*;|[ \t]*$)", line)
                field = re.fullmatch(r"(?:-[ \t]+)?Skill:[ \t]*(?:`(\$[\w:-]+)`|(\$[\w:-]+))[ \t]*", line)
                if invocation or direct:
                    names.append((invocation or direct)[1])
                elif field:
                    names.append(field[1] or field[2])
            if plural or last:
                if not plural or last is None or int(last) < int(first) or len(names) != int(last) - int(first) + 1:
                    raise ValueError("Invalid grouped skill invocation range or count")
            elif len(names) != 1:
                raise ValueError("Pre-cutoff skill invocation lacks its recorded name")
            contributed.extend((match.start(), instant, name) for name in names)
        for match in re.finditer(r"(?m)^- (\S+) Skill invocation(?!s\b)([^\n]*)$", turn):
            timestamp, payload = match.groups()
            instant = _aware_instant(timestamp)
            if instant > cutoff:
                continue
            parsed = re.fullmatch(r"(?: \d+:|:)? (\$?[\w-]+(?::[\w-]+)*);.*", payload)
            if not parsed:
                raise ValueError("Unsupported timestamped bullet skill invocation")
            name = parsed[1]
            contributed.append((match.start(), instant, name if name.startswith("$") else "$" + name))
        if not contributed:
            continue
        contributed.sort(key=lambda item: item[0])
        header = turn.split("\n### ", 1)[0]
        agents = re.findall(r"(?m)^(?:-[ \t]+)?Coding agent:[ \t]*(.*)$", header)
        if len(agents) > 1 or (agents and agents[0].strip() not in {"codex", "claude-code", "unavailable"}):
            raise ValueError("Ambiguous or unsupported coding agent metadata in contributing turn")
        host = agents[0].strip() if agents else None
        skills.extend((instant, name, host) for _, instant, name in contributed)
    return skills


def _raw_skill_invocations(source, cutoff):
    return [(instant, name) for instant, name, _ in _raw_skill_records(source, cutoff)]


def validate_sequence_coverage(source, raw_source=None):
    """Compare pre-cutoff raw skill events with the sequence and its event inventory."""
    cutoff, view, block, after_block = _sequence_view(source)
    rows = _sequence_inventory(view, after_block)
    participants, arrows = _sequence_arrows(block)
    if len(rows) != len(arrows):
        raise ValueError("Sequence arrows and event inventory have different counts")
    skill_arrows = []
    recorded_skills = _raw_skill_records(source if raw_source is None else raw_source, cutoff,
                                        allow_unmarked=raw_source is not None)
    local_targets = set()
    actions_targets = set()
    previous = None
    for row, (actor, target, label) in zip(rows, arrows):
        if actor not in participants or target not in participants:
            raise ValueError(f"Undeclared sequence participant: {actor}->>{target}")
        if row["Participants"].strip("`") != f"{actor}->>{target}":
            raise ValueError("Sequence arrow and inventory participants differ")
        instant = _aware_instant(row["Exact instant"])
        if instant > cutoff:
            raise ValueError("Pre-cutoff inventory includes an after-cutoff event")
        gap = _sequence_gap(previous, instant)
        if row["Gap from preceding timed checkpoint"] != gap or not label.startswith(gap + " - "):
            raise ValueError("Sequence arrow does not match its timed checkpoint")
        source_name = row["Source"].lower()
        if "raw verification" in source_name or "local test" in source_name:
            local_actors = [alias for alias in (actor, target)
                            if "local" in participants[alias].casefold()
                            and ("check" in participants[alias].casefold()
                                 or "test" in participants[alias].casefold())]
            if len(local_actors) != 1:
                raise ValueError("Local verification lacks a local-check participant")
            local_targets.add(local_actors[0])
        if "github check" in source_name or "actions run" in source_name:
            actions_actors = [alias for alias in (actor, target)
                              if "github actions" in participants[alias].casefold()]
            if len(actions_actors) != 1:
                raise ValueError("GitHub check lacks a GitHub Actions participant")
            actions_targets.add(actions_actors[0])
        if "invoke $" in label:
            if "skill invocation" not in source_name or actor == target:
                raise ValueError("Skill arrow lacks a raw invocation source or distinct participant")
            name = re.search(r"\binvoke\s+(\$[\w:-]+)", label)
            if not name:
                raise ValueError("Skill arrow lacks an exact invocation name")
            skill_name = name.group(1)
            target_name = participants[target].casefold()
            if len(skill_arrows) >= len(recorded_skills):
                raise ValueError("Sequence has an extra skill invocation")
            host = recorded_skills[len(skill_arrows)][2]
            expected_agent = {"codex": "codex", "claude-code": "claude"}.get(host)
            if expected_agent and expected_agent not in participants[actor].casefold():
                raise ValueError("Skill invocation does not originate with the recorded coding agent")
            if skill_name.startswith("$agent-skills:"):
                valid_target = "agent skills" in target_name
            elif skill_name.startswith("$agent-tasks:"):
                valid_target = "agent tasks" in target_name
            else:
                valid_target = skill_name[1:].casefold() in target_name or "skill" in target_name
            if not valid_target:
                raise ValueError("Skill invocation targets a non-skill participant")
            skill_arrows.append((instant, skill_name))
        previous = instant
    if local_targets and actions_targets and local_targets & actions_targets:
        raise ValueError("Local checks and GitHub Actions share a sequence participant")
    if skill_arrows != [(instant, name) for instant, name, _ in recorded_skills]:
        raise ValueError("Sequence omits, reorders, or mislabels a pre-cutoff skill invocation")


def _summary_duration_matches(label, previous, instant):
    """Compare whole-second display durations, including compact +8m29s labels."""
    parts = re.split(r" [-—] ", label, maxsplit=1)
    if len(parts) != 2 or not parts[1].strip():
        return False
    gap = parts[0]
    if previous is None:
        return gap == "Start"
    seconds = (instant - previous).total_seconds()
    if seconds <= 0:
        return seconds == 0 and gap == "Same recorded time"
    if seconds < 1:
        return gap.removeprefix("+") == "<1s"
    match = re.fullmatch(r"\+?(?:(\d+)h\s*)?(?:(\d+)m\s*)?(?:(\d+)s)?", gap)
    return bool(match and any(match.groups()) and
                sum(int(value or 0) * scale for value, scale in
                    zip(match.groups(), (3600, 60, 1))) == int(seconds))


def _inventory_with_resolved_links(rows, report_path):
    """Rebasing a report may change source hrefs, but never evidence identity."""
    if report_path is None:
        return rows
    def resolve_link(match):
        target = urlsplit(match.group(2).strip("<>"))
        if target.scheme or target.netloc:
            return match.group(0)
        path = (Path(report_path).parent / unquote(target.path)).resolve().as_uri()
        suffix = ("?" + target.query if target.query else "") + ("#" + target.fragment if target.fragment else "")
        return f"[{match.group(1)}]({path}{suffix})"
    return [{**row, "Source": re.sub(r"\[([^\]\n]+)\]\(([^)\n]+)\)", resolve_link, row["Source"])}
            for row in rows]


def validate_sequence_summary(source, detailed_source, mapping, raw_source=None, *,
                              source_path=None, detailed_path=None):
    """Validate displayed milestones against an independently exhaustive detail.

    Mapping indices are one-based occurrences in the full inventory, never IDs
    inferred from labels. This does not judge which milestones matter or whether
    a prose label accurately summarizes its mapped evidence.
    """
    if (not isinstance(mapping, dict) or set(mapping) != {"schema", "milestones"}
            or mapping["schema"] != "agent-task-sequence-summary/v1"
            or not isinstance(mapping["milestones"], list) or not mapping["milestones"]):
        raise ValueError("Invalid sequence summary mapping schema or milestones")
    cutoff, view, block, after_block = _sequence_view(source)
    detail_cutoff, detail_view, _, detail_after = _sequence_view(detailed_source)
    if cutoff != detail_cutoff:
        raise ValueError("Summary and exhaustive sequence frozen cutoffs differ")
    validate_sequence_coverage(detailed_source, raw_source=source if raw_source is None else raw_source)
    rows = _sequence_inventory(view, after_block)
    if (source_path is None) != (detailed_path is None):
        raise ValueError("Summary inventory comparison requires both report paths or neither")
    if _inventory_with_resolved_links(rows, source_path) != _inventory_with_resolved_links(
            _sequence_inventory(detail_view, detail_after), detailed_path):
        raise ValueError("Summary must retain the exhaustive sequence's full event inventory")
    participants, arrows = _sequence_arrows(block)
    if len(arrows) != len(mapping["milestones"]):
        raise ValueError("Summary arrows and mapped milestones have different counts")
    # Metadata may contain IDs; only visible diagram content is restricted.
    display = "\n".join(line for line in block.splitlines()
                        if not line.lstrip().startswith("%%"))
    if re.search(r"\b\d{1,2}:\d{2}(?::\d{2})?\b|\b\d{4}-\d{2}-\d{2}T", display):
        raise ValueError("Summary diagram must display durations, not clock timestamps")
    if re.search(r"\b[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}\b|"
                 r"\b(?:(?:parent|child)[ _-]+)?invocation[ _-]+ids?\b", display, re.I):
        raise ValueError("Summary diagram must omit invocation IDs")
    used = set()
    previous_index, previous_instant = 0, None
    for milestone, (actor, target, label) in zip(mapping["milestones"], arrows):
        if (not isinstance(milestone, dict)
                or set(milestone) != {"source_checkpoints", "observed_checkpoint"}):
            raise ValueError("Each summary milestone requires source and observed checkpoints")
        indices = milestone["source_checkpoints"]
        anchor = milestone["observed_checkpoint"]
        if (not isinstance(indices, list) or not indices
                or any(type(index) is not int or not 1 <= index <= len(rows) for index in indices)
                or indices != sorted(set(indices)) or used.intersection(indices)
                or type(anchor) is not int or anchor not in indices
                or anchor <= previous_index):
            raise ValueError("Invalid, duplicate, or unordered summary source checkpoints")
        # Grouped observations cannot claim evidence recorded after their anchor.
        if indices[-1] > anchor:
            raise ValueError("Summary milestone includes a source checkpoint after its observation")
        row = rows[anchor - 1]
        if (actor not in participants or target not in participants
                or row["Participants"].strip("`") != f"{actor}->>{target}"):
            raise ValueError("Summary arrow participants differ from its observed checkpoint")
        instant = _aware_instant(row["Exact instant"])
        if not _summary_duration_matches(label, previous_instant, instant):
            raise ValueError("Summary duration does not match preceding displayed milestone")
        used.update(indices)
        previous_index, previous_instant = anchor, instant


def _require_detail_link(source, log_path, detailed_path):
    """Require the verified local detail to be reachable from the summary view."""
    _, view, _, _ = _sequence_view(source)
    prose = "\n".join(visible_lines(view))
    prose = re.sub(r"(`+).*?\1", "", prose, flags=re.S)
    for target in re.findall(r"(?<!!)\[[^\]\n]+\]\(([^)\n]+)\)", prose):
        parsed = urlsplit(target.strip("<>"))
        if not parsed.scheme and not parsed.netloc and not parsed.query:
            candidate = log_path.parent / unquote(parsed.path)
            if candidate.resolve() == detailed_path.resolve():
                return
    raise ValueError("Summary requires a visible Markdown link to its verified local exhaustive sequence")


def validate_report(source, observed_modes=(), sequence_coverage=False, *, selected_views=None,
                    raw_source=None, sequence_summary=None, detailed_source=None,
                    source_path=None, detailed_path=None):
    """Return independently observed modes, or raise ValueError on invalid content."""
    sections, scoped, all_paragraphs = report_sections(source, selected_views=selected_views)
    check_pairs(sections)
    if (sequence_summary is None) != (detailed_source is None):
        raise ValueError("Sequence summary requires both a mapping and exhaustive detail")
    if sequence_summary is not None:
        if sequence_coverage:
            raise ValueError("Sequence summary and exhaustive sequence coverage are separate gates")
        if "Evidence-driven sequence" not in sections:
            raise ValueError("Sequence summary requires the sequence view to be selected")
        validate_sequence_summary(source, detailed_source, sequence_summary, raw_source=raw_source,
                                  source_path=source_path, detailed_path=detailed_path)
    if sequence_coverage:
        if "Evidence-driven sequence" not in sections:
            raise ValueError("Sequence coverage requires the sequence view to be selected")
        validate_sequence_coverage(source, raw_source=raw_source)
    observed = set(observed_modes)
    if observed - MODES:
        raise ValueError("Unknown explicit observed modes: " + ", ".join(sorted(observed - MODES)))
    recommendations = []
    recommendation_count = 0
    for header, rows in tables(all_paragraphs):
        if header == RECOMMENDATIONS:
            recommendation_count += 1
        elif header[0].lower() in EVIDENCE_HEADERS:
            for row in rows:
                match = re.match(r"^`?([a-z][a-z-]*)`?(?=\s|$)", row[0])
                if match and match.group(1) in MODES:
                    observed.add(match.group(1))
    for view, paragraphs in scoped.items():
        for header, rows in tables(paragraphs):
            if header == RECOMMENDATIONS:
                if view != "Per-Mode Model Usage":
                    raise ValueError("Recommendations must be inside Per-Mode Model Usage")
                recommendations.append(rows)
    if "Per-Mode Model Usage" not in sections:
        if recommendation_count:
            raise ValueError("Unselected Per-Mode Model Usage cannot contain recommendations")
        return observed
    unavailable = [paragraph for paragraph in sections["Per-Mode Model Usage"]
                   if re.fullmatch(r"Observed modes: unavailable;\s*\S.+", paragraph)]
    if not observed:
        if len(unavailable) != 1 or recommendation_count:
            raise ValueError("No observed modes: supply local evidence or an explicit unavailable reason without recommendations")
        return observed
    if unavailable:
        raise ValueError("Observed modes cannot also be declared unavailable")
    if len(recommendations) != 1 or recommendation_count != 1:
        raise ValueError("Expected one Mode | Metric | Value | Coverage | Limitation | Action table")
    covered = set()
    for row in recommendations[0]:
        if not all(cell.strip(" \t*_`") for cell in row):
            raise ValueError("Each mode recommendation requires six nonempty cells")
        mode = row[0].strip("`")
        if mode in covered or mode not in observed:
            raise ValueError(f"Duplicate or unobserved mode recommendation: {mode}")
        covered.add(mode)
    if covered != observed:
        raise ValueError("Missing mode recommendations: " + ", ".join(sorted(observed - covered)))
    return observed


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--log", required=True, type=Path)
    parser.add_argument("--observed-mode", action="append", default=[], choices=sorted(MODES),
                        help="Add a mode verified from independent local evidence; never narrows table evidence")
    parser.add_argument("--sequence-coverage", action="store_true",
                        help="Check the pre-cutoff event inventory and raw skill invocation coverage")
    parser.add_argument("--sequence-summary", type=Path,
                        help="Validate compact milestone mapping JSON and its exhaustive linked detail")
    parser.add_argument("--detailed-sequence", type=Path,
                        help="Full sequence report for --sequence-summary; raw coverage remains mandatory")
    parser.add_argument("--view", action="append", choices=VIEWS,
                        help="Select each enabled view explicitly; omitted preserves historical six-view validation")
    parser.add_argument("--raw-log", type=Path,
                        help="Read raw invocation evidence from the original marked or canonical unmarked log")
    args = parser.parse_args(argv)
    try:
        if bool(args.sequence_summary) != bool(args.detailed_sequence):
            raise ValueError("--sequence-summary and --detailed-sequence must be supplied together")
        source = args.log.read_text(encoding="utf-8")
        if args.detailed_sequence:
            _require_detail_link(source, args.log, args.detailed_sequence)
        modes = validate_report(source, args.observed_mode,
                                sequence_coverage=args.sequence_coverage, selected_views=args.view,
                                raw_source=args.raw_log.read_text(encoding="utf-8") if args.raw_log else None,
                                sequence_summary=json.loads(args.sequence_summary.read_text(encoding="utf-8"))
                                if args.sequence_summary else None,
                                detailed_source=args.detailed_sequence.read_text(encoding="utf-8")
                                if args.detailed_sequence else None,
                                source_path=args.log if args.detailed_sequence else None,
                                detailed_path=args.detailed_sequence)
    except (OSError, UnicodeError, ValueError) as error:
        print(f"Timing Analysis content invalid: {error}", file=sys.stderr)
        return 1
    print("Timing Analysis content valid; observed modes: " + (", ".join(sorted(modes)) or "unavailable"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
