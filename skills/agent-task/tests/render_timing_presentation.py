#!/usr/bin/env python3
"""Render synthetic presentation fixtures and verify their actual exported styles.

Requires Mermaid CLI with its Puppeteer dependency and Node. This is an explicit
render gate, separate from the fast unittest suite; missing tools fail the gate.
"""

import argparse
import importlib.util
import json
from pathlib import Path
import shutil
import subprocess
import sys
from datetime import datetime, timedelta, timezone


ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("presentation", ROOT / "scripts/timing_presentation.py")
presentation = importlib.util.module_from_spec(spec)
spec.loader.exec_module(presentation)


def fixtures(theme="light"):
    label = presentation.mermaid_text(presentation.issue_label(
        "Task", "Preserve recorded titles and verify readable diagrams across light and dark themes",
        "DEMO-012"), wrap=38)
    gantt = presentation.mermaid_init("gantt") + f"""
gantt
    title Synthetic layout fixture - UTC
    dateFormat YYYY-MM-DD HH:mm:ss
    axisFormat %H:%M
    section Epic / Reporting readability (DEMO-1)
    In Progress to cutoff :active, epic, 2026-01-01 12:00:00, 2026-01-01 12:20:00
    Short active outside on first band :active, active0, 2026-01-01 12:19:00, 2026-01-01 12:19:10
    section {label}
    Pickup to PR open :done, pickup, 2026-01-01 12:00:00, 2026-01-01 12:09:00
    PR open to protected merge :done, merge, 2026-01-01 12:09:00, 2026-01-01 12:19:00
    Jira Done read-back :milestone, done, 2026-01-01 12:19:00, 0s
    Short interval with outside label :done, short, 2026-01-01 12:19:00, 2026-01-01 12:19:10
    section Task / Third section contrast (DEMO-013)
    Short done outside on third band :done, done2, 2026-01-01 12:08:00, 2026-01-01 12:08:10
    Short active outside on third band :active, active2, 2026-01-01 12:08:00, 2026-01-01 12:08:10
    section Task / Fourth section contrast (DEMO-014)
    Short active outside on fourth band :active, active3, 2026-01-01 12:18:00, 2026-01-01 12:18:10
    Short done outside on fourth band :done, done3, 2026-01-01 12:18:00, 2026-01-01 12:18:10
"""
    sequence = presentation.mermaid_init("sequence") + """
sequenceDiagram
    autonumber
    participant A as Agent
    participant R as Repository<br/>and tests
    participant J as Jira
"""
    for number in range(1, 13):
        interval = "Start" if number == 1 else "Same recorded time" if number == 3 else "1m 05s"
        sequence += f"    A->>R: {interval} - recorded checkpoint {number}\n"
        if number == 4:
            sequence += "    Note over A,J: Phase at read-back, 27 responses<br/>"
            sequence += presentation.phase_usage(3684966, 25448, 3570048) + "\n"
    sequence += "    Note over A,J: Later events excluded from frozen phase and usage totals\n"
    flow = """
flowchart LR
    start["Request accepted<br/>Action endpoint"] -->|Observed interval| scan["Review scan<br/>Read-back endpoint"]
    scan --> missing["Review submission unavailable<br/>Latency unavailable"]
"""
    svg_config = presentation.mermaid_config("flowchart")
    svg_config["htmlLabels"] = False
    renderer_spec = importlib.util.spec_from_file_location(
        "invocation_renderer", ROOT / "scripts/render_invocation_elapsed.py")
    renderer = importlib.util.module_from_spec(renderer_spec)
    sys.modules[renderer_spec.name] = renderer
    renderer_spec.loader.exec_module(renderer)
    start = datetime(2026, 1, 1, 12, tzinfo=timezone.utc)
    boundary = start + timedelta(seconds=1)
    end = boundary + timedelta(hours=1)
    turn = renderer.TurnAnalysis("synthetic", end)
    turn.invocations = [renderer.Invocation(1, start, "synthetic", "fixture", 0)]
    turn.spans = {
        "Spec": renderer.Span("Spec", start, boundary, 0, 1, "synthetic"),
        "Ship": renderer.Span("Ship", boundary, end, 1, 2, "synthetic"),
    }
    return {
        "gantt": gantt,
        "sequence": sequence,
        "flowchart": presentation.mermaid_init("flowchart") + flow,
        "flowchart-svg": "%%{init: " + json.dumps(svg_config) + "}%%" + flow,
        "invocation": renderer._mode_source(turn, theme)[0],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", required=True, type=Path)
    parser.add_argument("--stem", default="timing-presentation")
    parser.add_argument("--mmdc", default="mmdc")
    parser.add_argument("--negative-control", action="store_true",
                        help="Remove sequence styles; the exported-style gate must fail")
    args = parser.parse_args()
    if not args.stem or Path(args.stem).name != args.stem or args.stem in (".", ".."):
        parser.error("stem must be a basename")
    command = shutil.which(args.mmdc)
    if command is None or shutil.which("node") is None:
        parser.error("Mermaid CLI and Node are required")
    args.output_dir.mkdir(parents=True, exist_ok=True)
    manifest = []
    for theme in ("light", "dark"):
        for kind, source in fixtures(theme).items():
            if args.negative_control and kind == "sequence":
                source = source.split("\n", 1)[1]
            name = f"{args.stem}-{kind}-{theme}"
            input_path = args.output_dir / f"{name}.mmd"
            input_path.write_text(source, encoding="utf-8")
            output = args.output_dir / f"{name}.svg"
            background = "#ffffff" if theme == "light" else "#0b1220"
            subprocess.run([command, "-i", str(input_path), "-o", str(output), "-t",
                            "default" if theme == "light" else "dark", "-b", background,
                            "-w", "2400", "-q"], check=True)
            manifest.append({"kind": kind, "theme": theme, "path": str(output.resolve())})
    manifest_path = args.output_dir / f"{args.stem}-render-manifest.json"
    manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
    subprocess.run(["node", str(Path(__file__).with_name("verify_timing_presentation.mjs")),
                    str(Path(command).resolve()), str(manifest_path.resolve())], check=True)


if __name__ == "__main__":
    main()
