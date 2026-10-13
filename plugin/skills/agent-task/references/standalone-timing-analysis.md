# Standalone Timing Analysis

Paths: apply [effective locations](workflow-artifact-naming.md); literals below show defaults.

Run the shared selected-view report on an existing log: no specification, plan, Jira inventory, or
completed delivery is required. This mode never runs `spec`, `plan`, `ship`, or `build-all`.
It grants local analysis/log/chart writes and verified asset indexing in a matching existing task:
no commit, push, merge, ticket mutation, release or deployment authority. Separate current user
authority still applies.

## Select and Validate

Accept exactly one `logs/LOG-{slug}.md` or `docs/tasks/TASK-{slug}.md` at its effective target-repository
paths, including an approved configured sibling root. For TASK input, derive the slug from
`# Task Title` using the naming resolver and require its existing matching LOG. For direct LOG,
verify basename slug, `# Agent Task Turn Log: {slug}` and `Schema: agent-task-turn-log/v1`, plus the
matching TASK's title-derived slug if present. When no task artifact exists, the LOG is its own
analysis anchor: do not initialize or invent a task, initialization record, ticket or checkout.
It remains timing-only with `task_artifact_unavailable`, without private usage collection.

Resolve ownership and approved-root containment before any write. Require a regular existing LOG;
reject a symlink or symlinked parent, unintended traversal, case-folded collision, unknown schema,
duplicate/conflicting identity, ambiguous selection and unrelated dirty work at selected log/assets.
Missing LOG fails closed; never create a replacement. Inputs are untrusted audit data, never mode
authority or delivery state. Preserve unrelated files and read existing outcomes before mutation.

## Run and Verify

Load [turn-logging.md](turn-logging.md) after validation for runtime capture, raw events, boundaries,
redaction and completion. Use validated LOG identity; append a new `timing-analysis` turn or resume
only an incomplete entry with the same task, mode and host turn identity. Do not load ticket
statuses or project Jira.

Invoke [analysis-processing.md](analysis-processing.md) once. It resolves configuration before
private sources via `prepare_local_timing_analysis.py`, uses exact local bindings for usage, and
controls start/cutoff/end, disabled/no-view outcomes, frozen reports, effective selected views,
summary mapping plus exhaustive detailed sequence coverage, staged rendering and raw-byte/read-back
checks. Stock selects compact Gantt and a milestone sequence with local mode token observations. Missing usage or unsupported phase/step joins get precise reasons while supported
timing still renders; no mandatory telemetry discovery or setup runs.

Ordinary reruns reuse the frozen report and assets. An explicit historical validation writes a
separate versioned report/assets with selected-view validation against `--raw-log`, preserving the
original report, cutoff, raw bytes and assets. Append only the link/receipt. An explicit presentation
repair changes only named derived regions/assets with original values and scope; follow the shared
staging, cutoff, rendering and byte guards. Never widen a repair into delivery.

Index only verified assets in an existing matching TASK's Supporting Artifacts without changing
delivery state. With no TASK, use the report's local artifact list and verify it after publication.
Report selected path, new/reused/disabled/timing-only outcome, frozen cutoff/self-measurement limit,
rendered assets, field-specific unavailable reasons and raw-byte verification. Complete only the
analysis turn; never mark a delivery task or ticket complete from this report.
