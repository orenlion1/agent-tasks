#!/usr/bin/env python3
"""Read-only gate for the actual task-derived completion report and its index.

Checks structure and raw Unicode length; evidence truthfulness requires separate review.
"""

import argparse
import importlib.util
import os
from pathlib import Path
import re
import sys


_NAMING_SPEC = importlib.util.spec_from_file_location(
    "completion_report_artifact_names", Path(__file__).with_name("resolve_artifact_names.py"))
naming = importlib.util.module_from_spec(_NAMING_SPEC)
_NAMING_SPEC.loader.exec_module(naming)


MAX_CHARACTERS = 8000
HEADINGS = (
    "Original failure", "Root cause and repair scope",
    "Live end-to-end evidence", "Automated verification",
)
HEADING = re.compile(r"^ {0,3}(#{1,6})(?:[ \t]+|$)(.*?)(?:[ \t]+#+[ \t]*)?$")
LINK_TITLE = r'''(?:"(?:\\[^\n]|[^"\\\n]|\n(?![ \t]*\n))*"|'(?:\\[^\n]|[^'\\\n]|\n(?![ \t]*\n))*'|\((?:\\[^\n]|[^()\\\n]|\n(?![ \t]*\n))*\))'''
REFERENCE = re.compile(
    r"^ {0,3}\[(?:\\[^\n]|[^\[\]\\\n]|\n(?![ \t]*\n))+\]:[ \t]*(?:\n[ \t]*)?"
    r"(?:<[^<>\n]*>|(?:\\[^\n]|[^\\\s])+)"
    r"(?:(?:[ \t]+|[ \t]*\n[ \t]*)" + LINK_TITLE + r")?[ \t]*(?=\n|$)", re.M,
)


def visible_lines(source):
    """Conservatively mask blocks that cannot supply Markdown headings or prose."""
    result = []
    fence = None
    comment = False
    html = False
    html_end = None
    raw_tag = False
    # Unicode separators such as U+2028 are content, not Markdown line endings.
    raw_lines = re.split(r"\r\n?|\n", source)
    markdown = "\n".join(raw_lines)
    definitions = {}
    for match in REFERENCE.finditer(markdown):
        start = markdown[:match.start()].count("\n")
        definitions[start] = start + match[0].count("\n")
    # Definitions also disappear inside quote/list containers. Strip only their
    # prefixes for discovery; preserve the original lines for ordinary prose.
    container_lines = []
    contained = set()
    for index, line in enumerate(raw_lines):
        while prefix := re.match(r"^[ \t]*(?:>[ \t]?|[-+*][ \t]+|\d+[.)][ \t]+)(.*)$", line):
            contained.add(index)
            line = prefix[1]
        container_lines.append(line)
    container_markdown = "\n".join(container_lines)
    for match in REFERENCE.finditer(container_markdown):
        start = container_markdown[:match.start()].count("\n")
        if start in contained:
            definitions[start] = start + match[0].count("\n")
    reference_end = -1
    for index, line in enumerate(raw_lines):
        if index <= reference_end:
            result.append("")
            continue
        if fence:
            if re.fullmatch(r" {0,3}" + re.escape(fence[0]) + r"{" + str(len(fence)) + r",}[ \t]*", line):
                fence = None
            result.append("")
            continue
        if html:
            # Ordinary GFM HTML blocks (including closing/void tags) end at a
            # blank line, even if the opening line already closes its element.
            if not line.strip(" \t"):
                html = False
            result.append("")
            continue
        if raw_tag:
            if re.search(r"</(?:script|pre|style)>", line, re.I):
                raw_tag = False
            result.append("")
            continue
        if html_end:
            if html_end in line:
                html_end = None
            result.append("")
            continue
        if comment or "<!--" in line:
            rest = line
            while rest:
                token = "-->" if comment else "<!--"
                if token not in rest:
                    break
                rest = rest.split(token, 1)[1]
                comment = not comment
            result.append("")
            continue
        special = re.match(r"^ {0,3}(<\?|<!\[CDATA\[|<![A-Z])", line)
        if special:
            terminator = {"<?": "?>", "<![CDATA[": "]]>"}.get(special[1], ">")
            html_end = None if terminator in line[special.end():] else terminator
            result.append("")
            continue
        if re.match(r"^ {0,3}<(?:script|pre|style)(?=\s|>|$)", line, re.I):
            raw_tag = not bool(re.search(r"</(?:script|pre|style)>", line, re.I))
            result.append("")
            continue
        if re.match(r"^ {0,3}</?[A-Za-z][\w:-]*(?=\s|/?>|$)", line):
            html = True
            result.append("")
            continue
        if index in definitions:
            reference_end = definitions[index]
            result.append("")
            continue
        opening = re.match(r"^ {0,3}(`{3,}|~{3,})", line)
        if opening:
            fence = opening.group(1)
            result.append("")
        elif line.startswith(("    ", "\t")):
            result.append("")
        else:
            result.append(line)
    return result


def safe_path(root, relative):
    """Require exact spelling and ordinary descendants instead of following symlinks."""
    if root.is_symlink():
        raise ValueError(f"Path must not traverse a symlink: {root}")
    current = root
    for component in relative.parts:
        matches = [item.name for item in current.iterdir() if item.name.casefold() == component.casefold()]
        if matches and matches != [component]:
            raise ValueError(f"Path has a case-folded collision or spelling mismatch: {relative}")
        current = current / component
        if current.is_symlink():
            raise ValueError(f"Path must not traverse a symlink: {relative}")
        if not current.exists():
            raise ValueError(f"Missing path: {relative}")
    if not current.is_file():
        raise ValueError(f"Expected a regular file: {relative}")
    return current


def read_utf8(path):
    try:
        # read_text() would normalize CRLF. Count every raw Unicode code point instead.
        return path.read_bytes().decode("utf-8")
    except UnicodeDecodeError as error:
        raise ValueError(f"Input is not valid UTF-8: {path.name}") from error


def task_slug(lines):
    titles = []
    for line in lines:
        heading = HEADING.fullmatch(line)
        if heading and heading[1] == "#" and heading[2].startswith("Task Title:"):
            titles.append(heading[2].removeprefix("Task Title:").strip())
    if len(titles) != 1 or not titles[0]:
        raise ValueError("Expected one nonempty visible # Task Title: heading")
    try:
        return naming.normalize_slug(titles[0])
    except naming.NamingError as error:
        raise ValueError("Task Title produces an empty slug") from error


def check_index(lines, relative):
    headings = [(index, HEADING.fullmatch(line)) for index, line in enumerate(lines)]
    starts = [index for index, heading in headings
              if heading and heading[1] == "##" and heading[2].rstrip(" \t") == "Supporting Artifacts"]
    if len(starts) != 1:
        raise ValueError("Expected one visible ## Supporting Artifacts heading")
    start = starts[0]
    end = next((index for index, heading in headings
                if index > start and heading and len(heading[1]) <= 2), len(lines))
    entries = []
    for line in lines[start + 1:end]:
        entry = re.fullmatch(r"-\s+(?:`([^`]+)`|(\S+))[ \t]*", line)
        if entry:
            entries.append(entry[1] or entry[2])
    matching = [entry for entry in entries if entry.casefold() == relative.casefold()]
    if matching != [relative]:
        raise ValueError(f"Supporting Artifacts must index exactly once, with exact spelling: {relative}")


def check_sections(source):
    lines = visible_lines(source)
    for index, line in enumerate(lines):
        if index and lines[index - 1].strip() and re.fullmatch(r" {0,3}(?:=+|-+)[ \t]*", line):
            raise ValueError("Report headings must not introduce a Setext section")
    headings = [(index, HEADING.fullmatch(line)) for index, line in enumerate(lines)]
    sections = [(index, heading[2].rstrip(" \t")) for index, heading in headings if heading and heading[1] == "##"]
    if tuple(title for _, title in sections) != HEADINGS:
        raise ValueError("Report headings must be the four required unique level-two headings in order")
    for position, (start, title) in enumerate(sections):
        end = sections[position + 1][0] if position + 1 < len(sections) else len(lines)
        body = []
        for line in lines[start + 1:end]:
            heading = HEADING.fullmatch(line)
            if heading and heading[1] == "#":
                raise ValueError("Report headings must not leave a required section's scope")
            if not heading:
                body.append(line)
        prose = "\n".join(body)
        prose = re.sub(r"!\[[^\]]*\]\([^)]*\)", "", prose)
        prose = re.sub(r"!\[(?:\\.|[^\[\]\\]|\[[^\[\]]*\])*\](?:[ \t]*(?:\n[ \t]*)?\[[^\]]*\])?", "", prose)
        prose = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", prose)
        words = re.findall(r"\w+", prose)
        if not words or all(word.casefold() in {"todo", "tbd", "pending"} for word in words):
            raise ValueError(f"Section needs substantive visible content: {title}")


def validate(task, repository_root=None):
    task = Path(task).absolute()
    if repository_root is None:
        if task.parent.name != "tasks" or task.parent.parent.name != "docs":
            raise ValueError("Task must be at docs/tasks/TASK-{slug}.md; supply --repository-root for configured locations")
        repository_root = task.parent.parent.parent
    root = naming.repository_root(repository_root)
    directory, boundary, _ = naming.resolve_location(root, "TASK")
    # Permit system aliases above the approved root, while refusing symlinks in
    # the supplied task path rather than silently validating their targets.
    for component in (task, *task.parents):
        if component.is_symlink():
            raise ValueError(f"Path must not traverse a symlink: {task}")
        if component.resolve() == boundary:
            break
    else:
        raise ValueError("Task is outside its approved output root")
    if task.parent.resolve() != directory:
        relative_directory = Path(os.path.relpath(directory, root)).as_posix()
        raise ValueError(f"Task must be at {relative_directory}/TASK-{{slug}}.md")
    task_path = safe_path(boundary, (directory / task.name).relative_to(boundary))
    lines = visible_lines(read_utf8(task_path))
    slug = task_slug(lines)
    expected_task = f"TASK-{slug}.md"
    if task.name != expected_task:
        raise ValueError(f"Task filename must match its title: {expected_task}")
    resolved = naming.resolve_artifact(root, "REPORT", slug=slug)
    relative = Path(resolved["path"])
    report_boundary = Path(resolved["output_root"])
    report = safe_path(report_boundary, Path(resolved["absolute_path"]).relative_to(report_boundary))
    source = read_utf8(report)
    count = len(source)
    if count > MAX_CHARACTERS:
        raise ValueError(f"Report contains {count} Unicode characters; fixed maximum is {MAX_CHARACTERS}")
    check_sections(source)
    check_index(lines, relative.as_posix())
    return relative, count


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--task", type=Path, required=True)
    parser.add_argument("--repository-root", type=Path,
                        help="target repository for configured TASK locations, including sibling roots")
    args = parser.parse_args()
    try:
        relative, count = validate(args.task, repository_root=args.repository_root)
    except (OSError, ValueError, RuntimeError) as error:
        print(f"Completion report invalid: {error}", file=sys.stderr)
        return 1
    print(f"Valid completion report: {relative.as_posix()} ({count}/{MAX_CHARACTERS} Unicode characters).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
