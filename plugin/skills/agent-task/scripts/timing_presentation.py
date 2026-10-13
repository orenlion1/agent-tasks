#!/usr/bin/env python3
"""Format explicit evidence for Timing Analysis; never read or rewrite reports.

Read a JSON object from stdin or --input. Optional keys are intervals (timestamps
or null), timestamps (clock instants or null), usage (token counts), issue
(issue_type/title/key/wrap), and diagram (kind/theme/layout).
"""

import argparse
from datetime import datetime, timezone
from io import BytesIO
import json
import math
from pathlib import Path
import re
import sys
import textwrap
from zoneinfo import TZPATH, ZoneInfo, ZoneInfoNotFoundError


def resolve_os_timezone(localtime_path=Path("/etc/localtime"), timezone_path=Path("/etc/timezone")):
    """Read OS TZif rules and their IANA identity, never the process TZ override."""
    try:
        localtime_path = Path(localtime_path)
        resolved = localtime_path.resolve(strict=True)
        rules = localtime_path.read_bytes()
        if "/zoneinfo/" in str(resolved):
            name = str(resolved).rsplit("/zoneinfo/", 1)[1]
            if name.startswith(("posix/", "right/")):
                name = name.split("/", 1)[1]
        else:
            name = Path(timezone_path).read_text(encoding="utf-8").strip()
            if not name or any(part in ("", ".", "..") for part in name.split("/")):
                raise ValueError("invalid OS timezone identity")
            candidates = [Path(root) / name for root in TZPATH]
            if not any(path.is_file() and path.read_bytes() == rules for path in candidates):
                raise ValueError("OS timezone name does not match its active TZif file")
        # Validate the identifier independently before using it to configure Chromium.
        ZoneInfo(name)
        return ZoneInfo.from_file(BytesIO(rules), key=name)
    except (OSError, ValueError, ZoneInfoNotFoundError, EOFError) as error:
        raise ValueError("OS timezone unavailable or inconsistent; no process-TZ or UTC fallback") from error


def local_timestamp(value, zone=None):
    """Display an aware instant with its date-specific OS-local numeric offset."""
    if value is None:
        return None
    try:
        instant = value if isinstance(value, datetime) else datetime.fromisoformat(value.replace("Z", "+00:00"))
    except (AttributeError, TypeError, ValueError):
        raise ValueError("clock timestamp must be an aware ISO timestamp or null") from None
    if instant.utcoffset() is None:
        raise ValueError("clock timestamp requires an explicit source timezone")
    return instant.astimezone(zone if zone is not None else resolve_os_timezone()).isoformat()


def sequence_intervals(checkpoints):
    """Label exact ordered observations; truncate positive intervals to seconds."""
    if not isinstance(checkpoints, list):
        raise ValueError("intervals must be a list of timezone-aware timestamps or null")
    result, previous = [], None
    for value in checkpoints:
        if value is None:
            result.append(None)
            continue
        if not isinstance(value, str):
            raise ValueError("each checkpoint must be a timestamp string or null")
        try:
            current = datetime.fromisoformat(value.replace("Z", "+00:00"))
        except ValueError:
            raise ValueError("invalid checkpoint timestamp") from None
        if current.utcoffset() is None:
            raise ValueError("checkpoint timestamp requires an explicit timezone")
        current = current.astimezone(timezone.utc)
        if previous is None:
            label = "Start"
        else:
            elapsed = (current - previous).total_seconds()
            if elapsed < 0:
                raise ValueError("checkpoint timestamps must not decrease")
            minutes, seconds = divmod(int(elapsed), 60)
            label = ("Same recorded time" if elapsed == 0 else "<1s" if elapsed < 1
                     else f"{minutes}m {seconds:02d}s" if minutes else f"{seconds}s")
        result.append(label)
        previous = current
    return result


def compact_count(value):
    """Round nonnegative counts half up; preserve unavailable and explicit zero."""
    if value is None:
        return "unavailable"
    if type(value) is not int or value < 0:
        raise ValueError("token counts must be nonnegative integers or null")
    if value >= 999950:  # Promote a rounded 1000.0k to 1.00M.
        hundredths = (value + 5000) // 10000
        return f"{hundredths // 100}.{hundredths % 100:02d}M"
    if value >= 1000:
        tenths = (value + 50) // 100
        return f"{tenths // 10}.{tenths % 10}k"
    return str(value)


def elapsed_duration(seconds):
    """Display an observed duration, truncating fractions without inventing zero."""
    if seconds is None:
        return "unavailable"
    if type(seconds) not in (int, float) or (type(seconds) is float and not math.isfinite(seconds)) or seconds < 0:
        raise ValueError("duration must be finite nonnegative seconds or null")
    if 0 < seconds < 1:
        return "<1s"
    hours, remainder = divmod(int(seconds), 3600)
    minutes, whole_seconds = divmod(remainder, 60)
    return " ".join(f"{value}{unit}" for value, unit in
                    ((hours, "h"), (minutes, "m"), (whole_seconds, "s")) if value) or "0s"


def phase_usage(input_tokens=None, output_tokens=None, cached_input_tokens=None):
    counts = (input_tokens, output_tokens, cached_input_tokens)
    formatted = [compact_count(count) for count in counts]
    if input_tokens is not None and cached_input_tokens is not None and cached_input_tokens > input_tokens:
        raise ValueError("cached input must be a subset of input")
    return " / ".join(f"{name} unavailable" if count is None else f"{value} {name}"
                      for name, count, value in zip(("input", "output", "cached"), counts, formatted))


def issue_label(issue_type, title, key):
    """Return recorded plain text for tables; use mermaid_text for diagram labels."""
    if issue_type not in ("Epic", "Task") or not isinstance(key, str) or not re.fullmatch(r"[A-Z][A-Z0-9_]*-[1-9][0-9]*", key):
        raise ValueError("issue requires Epic or Task type and a valid recorded key")
    title = "title unavailable" if title is None else title
    if not isinstance(title, str) or not title.strip() or any(ord(char) < 32 for char in title):
        raise ValueError("recorded title must be nonempty single-line text or null")
    return f"{issue_type} / {title} ({key})"


def mermaid_text(value, wrap=48):
    """Escape Mermaid syntax using numeric entities; only generated breaks are HTML."""
    if not isinstance(value, str) or any(ord(char) < 32 for char in value):
        raise ValueError("diagram label must be single-line text")
    if type(wrap) is not int or (wrap != 0 and not 16 <= wrap <= 120):
        raise ValueError("wrap must be 0 or an integer from 16 to 120")
    lines = textwrap.wrap(value, width=wrap, break_long_words=False, break_on_hyphens=False,
                          replace_whitespace=False) if wrap else [value]
    return "<br/>".join("".join(f"#{ord(char)};" if char in '<>&"\'#:;,[]{}|`\\%' else char
                               for char in line) for line in lines)


def observed_mode_note(mode, duration_seconds, usage, *, partial=False):
    """Format supplied window observations; never imply direct mode attribution.

    Missing fields remain unavailable. Callers must document the window boundaries
    and attribution limits alongside the diagram; this formatter cannot prove them.
    """
    if not isinstance(mode, str) or not mode.strip() or any(ord(char) < 32 for char in mode):
        raise ValueError("mode must be nonempty single-line text")
    if type(partial) is not bool:
        raise ValueError("partial must be a boolean")
    fields = {"input_tokens", "output_tokens", "cached_input_tokens", "total_tokens",
              "cache_write_input_tokens", "reasoning_output_tokens"}
    if usage is None:
        usage = {}
    if not isinstance(usage, dict) or set(usage) - fields:
        raise ValueError("usage must contain canonical token counts or be null")
    for value in usage.values():
        compact_count(value)
    total = usage.get("total_tokens")
    total_label = compact_count(total)
    parts = phase_usage(**{field: usage.get(field) for field in
                           ("input_tokens", "output_tokens", "cached_input_tokens")})
    input_tokens, output_tokens = usage.get("input_tokens"), usage.get("output_tokens")
    if total is not None and input_tokens is not None and output_tokens is not None and total != input_tokens + output_tokens:
        raise ValueError("total tokens must equal input plus output when all are available")
    duration = elapsed_duration(duration_seconds)
    duration = "duration unavailable" if duration_seconds is None else duration
    observation = " observed (partial)" if partial else ""
    total_text = "total unavailable" if total is None else f"{total_label} total reported within observed window"
    return "<br/>".join(mermaid_text(line, wrap=0) for line in
                        (f"{mode} — {duration}{observation} | {total_text}", parts))


def mermaid_config(kind, theme="inherit", layout=None):
    """Pair box colors with text; keep broad surfaces and unboxed ink themed."""
    if kind not in ("gantt", "sequence", "flowchart") or theme not in ("inherit", "light", "dark"):
        raise ValueError("expected gantt, sequence or flowchart and inherit, light or dark theme")
    ink, surface, border = "#111827", "#f1f5f9", "#475569"
    if kind == "gantt":
        variables = {"taskBkgColor": "#dbeafe", "taskBorderColor": "#334155",
                     "taskTextColor": ink, "taskTextDarkColor": ink,
                     "activeTaskBkgColor": "#dbeafe", "activeTaskBorderColor": "#334155",
                     "doneTaskBkgColor": surface, "doneTaskBorderColor": border}
        # [class] outranks Mermaid's compound state selectors only for outside labels.
        css = (".grid .tick text { font-size: 16px; transform: rotate(0deg); transform-origin: 0 0; "
               "text-anchor: end !important; } .taskText { font-weight: 600; } "
               "text.taskTextOutsideLeft[class], text.taskTextOutsideRight[class] "
               "{ fill: inherit !important; }")
        settings = dict(useWidth=1400, leftPadding=300, rightPadding=40, barHeight=24,
                        barGap=12, topPadding=56, fontSize=16, sectionFontSize=16,
                        bottomMarginAdj=0, useMaxWidth=True)
        bounds = dict(useWidth=(800, 6000), leftPadding=(160, 2000), rightPadding=(40, 400),
                      barHeight=(24, 100), barGap=(8, 100), topPadding=(40, 200),
                      fontSize=(12, 32), sectionFontSize=(12, 32), bottomMarginAdj=(0, 200))
    elif kind == "sequence":
        variables = {"actorBkg": surface, "actorBorder": border, "actorTextColor": ink,
                     "noteBkgColor": "#fef3c7", "noteBorderColor": "#92400e", "noteTextColor": ink,
                     "labelBoxBkgColor": surface, "labelBoxBorderColor": border, "labelTextColor": ink,
                     "sequenceNumberColor": "#ffffff"}
        css = ("text.actor, text.actor tspan, .noteText, .noteText tspan, .labelText, .labelText tspan "
               "{ fill: #111827 !important; font-weight: 600; } "
               "marker[id$=-sequencenumber] circle { fill: #1d4ed8 !important; stroke: none !important; r: 10px; } "
               ".sequenceNumber { fill: #ffffff !important; font-size: 18px !important; "
               "font-weight: 700 !important; stroke: none !important; }")
        settings = dict(actorFontWeight=600, noteFontWeight=600, boxMargin=8,
                        actorMargin=28, messageMargin=28, width=125, noteMargin=16,
                        mirrorActors=False, wrap=True, useMaxWidth=True)
        bounds = dict(width=(125, 600), height=(65, 200), boxMargin=(8, 100),
                      noteMargin=(10, 100), messageMargin=(28, 100), actorMargin=(28, 200))
    else:
        variables = {"primaryColor": surface, "primaryBorderColor": border, "primaryTextColor": ink}
        css = (".node rect, .node polygon, .node path { fill: #f1f5f9 !important; stroke: #475569 !important; } "
               ".node .label, .node .label span, .node .label p, .node .label text, .nodeLabel "
               "{ color: #111827 !important; fill: #111827 !important; font-weight: 600; }")
        settings = dict(wrappingWidth=240, nodeSpacing=50, rankSpacing=50, useMaxWidth=False)
        bounds = dict(wrappingWidth=(180, 600), nodeSpacing=(30, 200), rankSpacing=(40, 200))
    if layout is not None:
        if not isinstance(layout, dict):
            raise ValueError("layout must be an object of bounded numeric or supported boolean overrides")
        for name, value in layout.items():
            boolean_names = {"useMaxWidth", "mirrorActors"} if kind == "sequence" else {"useMaxWidth"}
            if name in boolean_names and type(value) is bool:
                settings[name] = value
                continue
            if name not in bounds or type(value) is not int or not bounds[name][0] <= value <= bounds[name][1]:
                raise ValueError("unknown or out-of-range diagram layout override")
            settings[name] = value
    if kind == "gantt" and settings["leftPadding"] + settings["rightPadding"] >= settings["useWidth"] - 300:
        raise ValueError("Gantt padding must leave more than 300 pixels for its timeline")
    config = {"themeVariables": variables, "themeCSS": css, kind: settings}
    if theme != "inherit":
        config["theme"] = "default" if theme == "light" else "dark"
    return config


def mermaid_init(kind, theme="inherit", layout=None):
    return "%%{init: " + json.dumps(mermaid_config(kind, theme, layout), separators=(",", ":")) + "}%%"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", default="-", help="JSON evidence file; - reads stdin (default)")
    args = parser.parse_args()
    try:
        request = json.loads(sys.stdin.read() if args.input == "-" else Path(args.input).read_text(encoding="utf-8"))
        if not isinstance(request, dict) or not request or set(request) - {"intervals", "timestamps", "usage", "issue", "diagram"}:
            raise ValueError("expected an object containing intervals, timestamps, usage, issue or diagram")
        output = {}
        if "intervals" in request:
            output["intervals"] = sequence_intervals(request["intervals"])
        if "timestamps" in request:
            if not isinstance(request["timestamps"], list):
                raise ValueError("timestamps must be a list of aware ISO timestamps or null")
            zone = resolve_os_timezone()
            output["timestamps"] = {"timezone": zone.key,
                                    "values": [local_timestamp(value, zone) for value in request["timestamps"]]}
        if "usage" in request:
            output["usage"] = phase_usage(**request["usage"])
        if "issue" in request:
            issue = dict(request["issue"])
            wrap = issue.pop("wrap", 48)
            label = issue_label(**issue)
            output["issue"] = {"text": label, "mermaid": mermaid_text(label, wrap)}
        if "diagram" in request:
            output["diagram"] = mermaid_init(**request["diagram"])
    except (ValueError, TypeError, OSError) as error:
        parser.error(str(error))
    print(json.dumps(output, ensure_ascii=False))


if __name__ == "__main__":
    main()
