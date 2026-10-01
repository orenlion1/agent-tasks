#!/usr/bin/env python3
"""Read-only structural validation of a marked task-wide Timing Analysis report.

This validates the report contract, not the truth or actionability of its claims.
Semantic evidence review is still required. Ordinary frozen reruns do not invoke
this gate; enabled new reports and explicitly authorized repairs do.
"""

import argparse
from pathlib import Path
import re
import sys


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


def report_sections(source):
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
            if other_views == set(VIEWS):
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

    sections = {view: [] for view in VIEWS}
    scoped = {view: [] for view in VIEWS}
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
    if seen != set(VIEWS):
        raise ValueError("Missing required views: " + ", ".join(sorted(set(VIEWS) - seen)))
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


def validate_report(source, observed_modes=()):
    """Return independently observed modes, or raise ValueError on invalid content."""
    sections, scoped, all_paragraphs = report_sections(source)
    check_pairs(sections)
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
    args = parser.parse_args(argv)
    try:
        modes = validate_report(args.log.read_text(encoding="utf-8"), args.observed_mode)
    except (OSError, UnicodeError, ValueError) as error:
        print(f"Timing Analysis content invalid: {error}", file=sys.stderr)
        return 1
    print("Timing Analysis content valid; observed modes: " + (", ".join(sorted(modes)) or "unavailable"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
