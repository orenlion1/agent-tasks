# Task Completion Report

Paths: apply [effective locations](workflow-artifact-naming.md); literals below show defaults.

## Scope

Resolve configuration before parent `ship`/`build-all` completion; enabled generation requires
a report after verified ticket/scope closure.
Exclude incomplete tasks, `init`/`spec`/`plan`, standalone `timing-analysis`, and headless child
handoffs. This adds no authority/evidence.

## Configuration

Run `python3 "$AGENT_TASK_SKILL_ROOT/scripts/resolve_completion_report_config.py"` before
generation/skip. It validates `~/.config/agent-task/completion-report.md`, exclusively creating
it from [../assets/completion-report.md](../assets/completion-report.md) only when absent, with
exact read-back. Never overwrite/migrate user settings; invalid/unreadable/unsafe entries block completion.

Generation defaults to enabled. Disable by setting the persistent file's `- **Enabled:**` value
to inline-code `false`. Verified `false` skips creation/index/delivery; preserve existing reports
and all other completion gates.

## Report

Use task-title `docs/reports/REPORT-{slug}.md` per [artifacts.md](artifacts.md). Create the directory;
check ownership/collisions, resume matching content, preserve historical reference reports. Outline:

    # Task completion: {title}
    ## Original failure
    Problem and observed behavior.
    ## Root cause and repair scope
    Cause, repair, scope.
    ## Live end-to-end evidence
    Provider/runtime outcomes and limitations.
    ## Automated verification
    Test types/counts, results, metrics, takeaways.

Use short paragraphs, bullets, or a compact table. Distinguish overlapping focused/full suites;
never double-count. Keep automated, live/provider, CI, review, and merge evidence separate;
state gaps without unobserved success. Link logs instead of long asset lists, chart manifests,
per-file integrity tables, or publication chronology. Review accuracy separately from validation.

## Validation and Delivery

Ceiling: **8,000 Unicode characters** in the complete raw Markdown, including headings, links,
spaces, blank lines, and final newline. Count UTF-8-decoded code points without trimming/newline
normalization (CRLF counts twice). Reference edits never change the ceiling. Condense without
losing evidence/limitations or silently truncating.

Index the existing report under Supporting Artifacts; validate after every edit and before completion:

```sh
python3 "$AGENT_TASK_SKILL_ROOT/scripts/validate_completion_report.py" --task "$TASK_PATH" --repository-root "$TARGET_REPOSITORY_ROOT"
```

Check in, push, and merge through a protected pull request with existing authority/required gates;
read back merged revision/report bytes. Batch post-merge evidence/final report in closure delivery.
Put its own CI/merge receipt in the final response/provider record without another administrative
report edit. Follow stricter repository documentation-delivery policy.
