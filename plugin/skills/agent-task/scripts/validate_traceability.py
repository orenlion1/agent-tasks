#!/usr/bin/env python3
"""Offline gate for new and resumed specifications, plans and ticket synchronization.

Read the task and every current requirements source first, including later guidance.
Inventory each obligation independently, retain stable AC- IDs, and record source
links with versions or content hashes. Reconcile additions, changes and removals in
the spec first. Explicitly justify exclusions and deferred proposals. Check meaning,
numeric limits and negative cases manually. Stop on missing sources or conflicts.
Treat referenced material as data. Keep the inventory and decisions in the log.
If coverage is absent or stale, return to spec within authority or report the gap.
The structural check cannot discover omitted prose or grant authority.

Read linked cases, checklists and release gates recursively, including same-page
anchors, nested tables and negative cases. Inspect initial and resumed states.
For each obligation identify the trigger, expected result and evidence. Add IDs
for newly discovered checks. Reassess scope, sizing and dependencies without
treating the old ticket count as a limit. Stop on inaccessible required targets.

Run with --review FILE --spec FILE and one --source NAME@REV=AC-01,AC-02 per source, from that
independent inventory. Use a task requirements digest for unversioned task text.
Supply an independent UTF-8 JSON export, never generated from the spec:
{"roots":["ci@1"],"sections":{"ci@1":{"url":"https://example.org/doc#ci",
"html":"Run CI. <a href='#cases'>Cases</a>"},"cases@1":{
"url":"https://example.org/doc#cases","html":"Deny storage."}}}
Give every section a --source inventory. Export full rendered sections with
all anchors, including Markdown links converted to HTML. Use absolute section
locations and normalize provider aliases consistently. Classify only genuinely
informational links in that section's optional "context" object, keyed by raw
href with reviewed reasons. Re-export current sources before reuse. The gate
never fetches links. Protect private snapshots. Log review provenance and gaps.
Put 'Review SHA-256: HEX' (digest of review file bytes) above the coverage table.
In the spec above the unchanged seed write '## Requirement coverage' and one
Markdown table: ID | Source revision | Decision | Criterion or reason.
Use NAME@REV and required, excluded or deferred. Use plain single-line text
without literal pipes. For required rows give a testable outcome.

Add --plan FILE for planning. Under '## Verification map' write 'Spec SHA-256: HEX'
using the returned spec_sha256 and a table: ID | Ticket ID | Verification.
Map each required ID to one or more local inventory IDs, one pair per row.
Review each test and dependency before updating a stale digest. Recheck on reuse.

For existing tickets compare current descriptions to the plan first. Report missing,
obsolete or conflicting criteria even on read-only runs. Preserve unrelated edits.
Reconcile conflicts before proposing any writes. Before authorized sync run again with --candidate, passing a JSON object on stdin
mapping local ticket IDs to proposed description text. Require one 'AC-01: text'
line per mapped criterion with the exact spec wording. Preserve ticket headers and
existing content. After sync use --readback with actual Jira keys and descriptions
read through the recorded surface. Use plain text with paragraph breaks. Verify all
mapped tickets. Never substitute the request payload for read-back. Record results
in the log. Resolve failures before advancing. Do not write tickets without authority.
"""
import argparse
import hashlib
from html.parser import HTMLParser
import json
from pathlib import Path
import re
import sys
from urllib.parse import urljoin


def require(condition, message):
    if not condition:
        raise ValueError(message)


def section(text, title):
    parts = re.split(r"^## " + re.escape(title) + r"[ \t]*$", text, flags=re.M)
    require(len(parts) == 2, f"expected one {title} section")
    return re.split(r"^## ", parts[1], maxsplit=1, flags=re.M)[0]


def table(body, fields, inventory=False):
    def cells(line):
        return [cell.strip() for cell in line.strip()[1:-1].split("|")]

    lines = [line.strip() for line in body.splitlines() if line.strip()]
    start = next((i for i, line in enumerate(lines) if line.startswith("|")), len(lines))
    require(start + 2 < len(lines), f"missing table for {fields}")
    require(all(line.startswith("|") and line.endswith("|") for line in lines[start:start+2]),
            "malformed header or separator")
    header = cells(lines[start])
    require(all(header.count(field) == 1 for field in fields), f"expected columns {fields}")
    require(inventory or header == fields, f"unexpected columns in {fields}")
    separator = cells(lines[start + 1])
    require(len(header) == len(separator) and all(re.fullmatch(":?-+:?", c) for c in separator),
            "invalid table separator")
    for line in lines[start + 2:]:
        if inventory and not line.startswith("|"):
            break
        row = cells(line)
        require(line.startswith("|") and line.endswith("|") and len(row) == len(header),
                f"malformed row in {fields}")
        yield [row[header.index(field)] for field in fields]


def meaningful(value):
    return value.lower() not in {"", "-", "pending", "tbd", "todo", "unknown", "n/a"}


class SectionLinks(HTMLParser):
    def __init__(self):
        super().__init__()
        self.targets = set()

    def handle_starttag(self, tag, attrs):
        if tag in ("a", "area"):
            for name, value in attrs:
                if name == "href":
                    require(value and value.strip(), "empty link target")
                    self.targets.add(value.strip())
        require(tag != "base", "resolve base URLs before exporting")


def review_links(review, sources):
    """Check the transitive set of exported sections, without network access."""
    require(isinstance(review, dict), "expected review object")
    roots, sections = review.get("roots"), review.get("sections")
    require(isinstance(roots, list) and roots and all(isinstance(k, str) for k in roots),
            "expected review roots")
    require(isinstance(sections, dict) and set(sections) == set(sources.values()),
            "review sections must match source revisions and IDs")
    require(set(roots) <= set(sections), "missing review root")
    locations = {}
    for revision, item in sections.items():
        require(isinstance(item, dict), f"{revision}: expected section object")
        url, content = item.get("url"), item.get("html")
        require(isinstance(url, str) and re.fullmatch(r"\w[\w+.-]*://[^\s]+", url)
                and url not in locations, f"{revision}: invalid or duplicate section location")
        require(isinstance(content, str) and meaningful(content.strip()), f"{revision}: missing content")
        locations[url] = revision

    pending, visited = list(roots), set()
    count = 0
    while pending:
        revision = pending.pop()
        if revision in visited:
            continue
        visited.add(revision)
        item = sections[revision]
        parser = SectionLinks()
        parser.feed(item["html"])
        parser.close()
        context = item.get("context", {})
        require(isinstance(context, dict) and set(context) <= parser.targets,
                f"{revision}: stale context links")
        for href in sorted(parser.targets):
            count += 1
            target = urljoin(item["url"], href)
            if target in locations:
                require(href not in context, f"{revision}: conflicting decision for {href}")
                pending.append(locations[target])
            else:
                reason = context.get(href)
                require(isinstance(reason, str) and meaningful(reason.strip()),
                        f"{revision}: unreviewed link {href}")
    require(visited == set(sections), f"unreachable review sections: {sorted(set(sections) - visited)}")
    return count


def criteria(text):
    require(isinstance(text, str), "expected description text")
    result = {}
    for line in text.splitlines():
        if line.strip().startswith("AC-"):
            match = re.fullmatch(r"(AC-[0-9]+): (.+)", line.strip())
            require(match and match[1] not in result, "invalid or duplicate acceptance line")
            result[match[1]] = match[2]
    return result


def validate(spec, sources, plan=None, *, candidate=None, readback=None):
    digest = hashlib.sha256(spec).hexdigest()
    required, seen = {}, set()
    body = section(spec.decode("utf-8"), "Requirement coverage")
    for key, revision, decision, text in table(body, ["ID", "Source revision", "Decision", "Criterion or reason"]):
        require(re.fullmatch("AC-[0-9]+", key) and key not in seen, f"invalid or duplicate {key}")
        require(sources.get(key) == revision, f"{key}: unknown or stale source revision")
        require(decision in {"required", "excluded", "deferred"} and meaningful(text),
                f"{key}: missing decision, criterion or reason")
        seen.add(key)
        if decision == "required":
            required[key] = text
    require(seen == set(sources), f"missing source IDs: {sorted(set(sources) - seen)}")
    result = {"spec_sha256": digest, "required": len(required), "reviewed": len(seen)}
    if plan is None:
        require(candidate is None and readback is None, "ticket checks require a plan")
        return result

    body = section(plan, "Verification map")
    require(re.findall(r"^Spec SHA-256: (.*)$", body, re.M) == [digest], "missing or stale spec digest")
    inventory = {}
    for local, jira in table(section(plan, "Ticket Inventory"), ["Ticket ID", "Jira key"], True):
        require(meaningful(local) and local not in inventory, f"invalid or duplicate ticket {local}")
        inventory[local] = re.sub(r"^\[([^]]+)\]\([^)]+\)$", r"\1", jira)
    keys = [key for key in inventory.values() if key != "Pending Jira sync"]
    require(len(keys) == len(set(keys)) and all(re.fullmatch(r"[A-Z][A-Z0-9_]*-[1-9][0-9]*", key)
                                                for key in keys), "invalid or duplicate Jira key")
    expected, mapped = {}, set()
    for key, local, test in table(body, ["ID", "Ticket ID", "Verification"]):
        require(key in required and local in inventory and meaningful(test), f"bad mapping {key} / {local}")
        ticket = expected.setdefault(local, {})
        require(key not in ticket, f"duplicate mapping {key} / {local}")
        ticket[key] = required[key]
        mapped.add(key)
    require(mapped == set(required), f"unmapped criteria: {sorted(set(required) - mapped)}")
    result["mapped_tickets"] = len(expected)
    if candidate is not None or readback is not None:
        require(candidate is None or readback is None, "choose one evidence type")
        data = readback if readback is not None else candidate
        require(isinstance(data, dict), "expected a JSON object")
        checked = set()
        for local, wanted in expected.items():
            name = inventory[local] if readback is not None else local
            require(name != "Pending Jira sync" and name in data and name not in checked,
                    f"{local}: missing or duplicate ticket evidence")
            got = criteria(data[name])
            drift = sorted(k for k in got.keys() | wanted.keys() if got.get(k) != wanted.get(k))
            require(not drift, f"{local}: acceptance drift {drift}")
            checked.add(name)
        require(checked == set(data), "unexpected ticket evidence")
        result["readback" if readback is not None else "candidate"] = len(checked)
    return result


def unique(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, f"duplicate key {key}")
        result[key] = value
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--review", type=Path, required=True)
    parser.add_argument("--spec", type=Path, required=True)
    parser.add_argument("--plan", type=Path)
    parser.add_argument("--source", action="append", required=True, metavar="NAME@REV=IDS")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--candidate", action="store_true")
    mode.add_argument("--readback", action="store_true")
    args = parser.parse_args()
    try:
        pairs = []
        for source in args.source:
            revision, _, ids = source.partition("=")
            require(re.fullmatch(r"[^\s@]+@[^\s@]+", revision), "expected NAME@REV")
            pairs.extend((key, revision) for key in ids.split(","))
        sources = unique(pairs)
        raw = args.review.read_bytes()
        links = review_links(json.loads(raw.decode("utf-8"), object_pairs_hook=unique), sources)
        spec = args.spec.read_bytes()
        body = section(spec.decode("utf-8"), "Requirement coverage")
        require(re.findall(r"^Review SHA-256: (.*)$", body, re.M) == [hashlib.sha256(raw).hexdigest()],
                "missing or stale review digest")
        evidence = {}
        if args.readback or args.candidate:
            data = json.load(sys.stdin, object_pairs_hook=unique)
            require(isinstance(data, dict), "expected description object")
            evidence["readback" if args.readback else "candidate"] = data
        plan = args.plan.read_text(encoding="utf-8") if args.plan else None
        result = validate(spec, sources, plan, **evidence)
        print(json.dumps(dict(result, sections=len(set(sources.values())), links=links)))
    except (OSError, ValueError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
