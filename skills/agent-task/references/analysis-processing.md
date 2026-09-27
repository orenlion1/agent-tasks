# Shared Timing Analysis Processing

This is the complete agent-executed report workflow for both entry points: standalone
`timing-analysis` and automatic `ship`/`build-all` Batch Closure. The Python renderer supplies
invocation charts only; it does not replace this full report procedure.

## Analysis Invocation

The caller validates the selected log identity and ownership before any entry-boundary append.
Before automatic analysis starts, while ship is still the verified active leaf, append its
`Mode analysis cutoff` using its recorded task, turn, invocation, and parent IDs. Mark this as a
current-execution handoff cutoff. Read one timestamp for this checkpoint and the analysis child's
`Mode started`; both use the same observed timestamp. This checkpoint preserves the completed
generations observed before ship delegates analysis; it is not a ship end or the report's cutoff.
Require the recorded ship start and verified active identity; never add historical or retrospective
handoff cutoffs. If that evidence is unavailable, omit the parent checkpoint and label its usage
unavailable. Standalone analysis has no ship handoff.

After the caller validates the selected log identity and ownership, record a distinct
`timing-analysis` leaf invocation before analysis work, including configuration checks. Append
`Mode started` with the observed timestamp, task slug, turn ID, canonical invocation ID, parent
invocation ID, and host under [Mode Boundaries](turn-logging.md#mode-boundaries). Standalone uses
parent `None`; automatic analysis uses the active `ship` invocation as parent. Preserve the
outer turn's selected mode. Do not invent a ship parent for legacy logs or derive IDs from a
branch or ticket. A reused frozen report still records the current invocation and its outcome
as new raw events; it never adds those events to the existing frozen report.

For a new bake, finish evidence gathering, then append `Mode analysis cutoff` for this verified
current analysis leaf and freeze that observed timestamp before rendering. Include its explicit
start-to-cutoff elapsed interval in charts and timing totals, labeled `partial interval` and
`observed subtotal`. Its true end, including rendering and publication, is unavailable in its own
report. Whole completed generations may be attributed only within that observed interval; an
in-flight generation cannot be counted. Append `Mode ended` only after the actual invocation ends,
including on a disabled, reused, or failed outcome. Later events never trigger a recursive bake.
Show the overlapping ship parent in the timeline, but exclude child intervals from parent
attribution and additive timing totals. Do not sum parent and child usage. Historical records
without canonical invocation and parent IDs remain local timing evidence only.

## Timing Analysis Configuration

Timing Analysis is enabled by default. Use the shared [configuration policy](timing-analysis.md)
to materialize and validate both settings before checking for an existing bake or deciding to skip.
Do not materialize this configuration during `init`, `spec`, or `plan` automatically; those
dependency-policy reads remain read-only. Loading the turn-logging reference alone does not resolve
it. An invalid policy blocks the bake and parent closure without falling back to stock,
independently of telemetry availability; standalone reports the exact failure and stops analysis.

With `Enabled: true`, require the task-wide bake below. With `Enabled: false`, record an explicit
disabled skip in the caller's local evidence and return without inserting a Timing Analysis section.
This skip cannot waive any other completion gate and does not disable required raw logging or the
per-turn prelude. Changing the setting never removes or rewrites a prior bake. Re-enabling does not
duplicate or retroactively backfill it, and a verified completed task is not reopened solely because
the setting changed.

Neither `AgentO11y Enabled: false` nor unavailable telemetry disables the task-wide bake.

## Timing Analysis

With the validated setting enabled, save exactly one task-wide `## Timing Analysis` section in the
selected log. Automatic closure is eligible after every planned ticket has verified completion
evidence; standalone is eligible after selected-log validation without a delivery prerequisite.
This is task-wide and distinct from the per-turn `## Analytics Prelude` in
[turn-logging.md](turn-logging.md#analytics-prelude): it runs once per task log, not once per turn. The five local timing views
remain sourced only from explicit timestamps already recorded in the log, GitHub, and Jira — never
from telemetry; conditional per-mode enrichment is separate below. A
disabled bake produces no Timing Analysis mutation; an enabled but unavailable log fails closed
instead of skipping silently. The bake is idempotent on rerun and never duplicates or regenerates
an existing report.

Place the complete report after the log title and schema and before the first raw `## Turn:`.
If present, place it before the first turn's `## Analytics Prelude`, keeping that prelude immediately
beside its own turn. This applies to any turn ID, without matching a particular UUID. Later raw events
still append at EOF.

When an existing report is below the raw turns, relocate the complete existing report byte-for-byte;
never recalculate it or change its frozen cutoff. A report already in the required position is a no-op.
An explicit presentation request may relocate an existing report even for a completed task or a disabled
bake, without reopening the task or running the bake. Automatic placement remains part of enabled,
eligible closure; never backfill or reopen completed tasks solely to change presentation.

Identify the complete report boundary outside fenced code blocks before editing: nested report headings
belong to the report; trailing raw feedback, skill events, and closure records do not, even when they
follow the report within the same turn. Never use the next level-two heading or EOF alone to delimit a
legacy report. Distinguish legacy per-turn telemetry preludes that used the same heading from the
task-wide five-view report. With multiple task-wide reports or ambiguous boundaries, stop without
mutation. For new reports, enclose the complete section in `<!-- agent-task-timing-analysis:start -->`
and `<!-- agent-task-timing-analysis:end -->` markers; preserve existing reports without adding markers.

If no report exists and the enabled bake is eligible, generate the five views below. Freeze the newest
pre-bake event as the cutoff before rendering, recording the active leaf's
[Mode analysis cutoff](turn-logging.md#mode-boundaries) checkpoint first when applicable. Render the complete candidate outside the log and insert
it once above the raw turns. Later parent-closure and delivery events never move the cutoff and never
trigger a recursive bake.

Include exactly these five local timing views, computed only from explicit timestamps:

- An end-to-end Gantt timeline of the task's elapsed wall-clock phases.
- An evidence-driven end-to-end sequence diagram whose participant count follows the observed record.
- A Copilot request-to-review latency chart.
- A review feedback-loop diagram.
- A compact table of totals, medians, and ranges.

In the sequence, distinguish action timestamps from later read-backs. REST `201` proves request acceptance only,
not a submitted review. Show recorded modes, user decisions, ticket actions, tests, review, pull request, CI,
and merge interactions with their justified participants from the first recorded mode start through the cutoff;
exclude events after the frozen cutoff.
Label missing outcomes unobserved instead of inventing them.

For a new enabled bake, calculate each eligible `## Turn:` independently, then combine its
durations into one mode chart and one skill chart pair for the log. Exclude inter-turn gaps from
all sums.
Use `scripts/render_invocation_elapsed.py` from this skill directory with the selected
`logs/LOG-{slug}.md` as `--log`. Stage its output outside the repository first; the published names
are `logs/assets/LOG-{slug}-log-*`. Use the renderer's explicit `Mode started`/`Mode ended` or verified current `Mode analysis cutoff`,
routing-comment, then ordered anchor precedence and its reconciliation table. A turn with no
resolvable interval gets an unavailable-data note with the reported reason, not a borrowed interval
from another turn. Do not pass the example-only `--exclude-skill release-plugin` option for normal
logs; it applies only when reproducing `LOG-simplify-modes.md`.

Include the renderer's log-level Markdown, including per-turn reconciliation, after the five local
timing views and before `### Per-Mode Model Usage`. It provides dark PNG embeds and light-theme
links for both charts, source and SVG links,
boundary-source and elapsed tables, and any unresolved-evidence note. Verify every relative link
against the staged asset set. Render-test the Mermaid mode sources, parse both SVG themes, check
both PNG signatures and dimensions, and visually inspect both charts in dark and light themes.
For narrow proportional mode bars, retain the timeline and show a clearly labeled exact-duration
key with each nonzero value inside its own readable bar; say that key widths are not to scale.
Keep elapsed wall-clock intervals separate from measured skill execution time. If no turn is
eligible, state that in the chart subsection without inventing output.

The renderer may refresh its own existing chart assets when a log changes before the bake. Once an
existing frozen task-wide report is found, do not regenerate or overwrite its chart assets or
links. Publish only after all report Mermaid blocks and staged charts render successfully; a
render failure leaves the repository unchanged relative to the pre-publication snapshot.
Append-only raw failure events may follow; the report and chart assets stay untouched. Check existing chart paths for symlinks, invalid
content, unrelated ownership, or concurrent changes before replacement. Read back every published
asset and the inserted report, then index the verified asset paths under `## Supporting Artifacts`
in the matching task when present. Without a task, include a local artifact list in the report
and verify its paths; do not create a task. Preserve raw turn bytes and their chronological order throughout.

Calculate using only explicit timestamps already present in the record. Clearly distinguish
elapsed event intervals from tool runtime: label an elapsed interval as elapsed wall-clock time
between two named endpoints, never as tool or model runtime. Label every unobserved gap. Omit an
incomplete timing pair rather than guessing its missing endpoint. Never invent attribution of a gap
or interval to a specific actor, tool, or cause not evidenced by an explicit timestamp.
Clearly identify unavailable data in each affected view; retain the required view with an explicit
unavailable-data label when no supported measurements exist.

Render-test every required Mermaid block using the existing Mermaid render-test mechanism before
insertion or relocation. A render failure blocks the bake or move: it mutates nothing in the report or asset set.
This does not suppress required append-only analysis outcome events.

After the analysis start/cutoff events append, establish a preservation snapshot. Read the target as bytes
and stage the candidate outside the log. Keep later raw events out of the publication transaction. Compare the original and candidate
with only the identified Timing Analysis region excluded: raw bytes and their order are identical,
and title/schema and per-turn preludes are unchanged. For relocation, also verify the existing report
bytes are identical. Confirm exactly one task-wide report precedes the first raw turn and its prelude.
Immediately before saving, re-read the target and compare it with the original snapshot; concurrent
changes abort the write and require rebuilding from a fresh snapshot. Read the saved file back and
repeat the byte, count, and order checks; report the updated file path and verification evidence.
A successful bake may rewrite or relocate the selected task log itself: the task's own
`logs/LOG-{slug}.md`, or the existing task log selected by standalone mode or named in an explicit presentation request. It must
mutate only the selected log and its task-stem chart assets under `logs/assets/` for a new enabled
bake, plus verified asset indexing in an existing matching task as described above.
Preserve all other files. On relocation of an existing report, mutate only the selected log.

### Per-Mode Model Usage

For a new enabled bake, include `### Per-Mode Model Usage` inside the task-wide Timing Analysis
markers, after the five local timing views and invocation charts. Apply the shared two-toggle readiness gate and the
[Analytics Prelude's user-scoped read-only query and redaction rules](turn-logging.md#analytics-prelude). On disabled or unavailable
AgentO11y enrichment, record only the exact skip reason here; generate no enriched graphs or
enrichment-based suggestions. An `Enabled: false` bake adds no section. Existing reports remain
frozen: never backfill an existing report for newly available telemetry.

Require a verified task/conversation match before mode attribution; bound queries to the task's
recorded intervals and exclude generations completing after the frozen cutoff. Consistent direct
task/turn/mode tags must agree with the recorded boundaries. Without tags, require the unique
cwd/branch/conversation match. The analysis interval ends at the recorded mode end, or only for the
verified current leaf, its explicit pre-bake `Mode analysis cutoff` checkpoint. For either route,
generation start must be at or after the mode start and before the analysis interval end;
generation completion must be at or before that same analysis interval end. Require ordered,
explicit endpoints. Conflicting tags, overlapping sibling intervals,
missing endpoints, boundary-crossing, outside, and ambiguous records remain separately identified;
exclude them from attributed per-mode totals. Never prorate generation-level
tokens, calls, or spans.

The recorded current-execution ship start-to-handoff window is an eligible prior leaf interval,
even after analysis becomes the active child. Label that window `partial interval` and its usage
an `observed subtotal`; the parent's true mode end remains unavailable. Its endpoint is the
verified ship handoff checkpoint, never the later analysis cutoff. Boundary-crossing generations
remain excluded from both intervals. Do not substitute a parent rollup spanning the child or add
the overlapping parent and child usage together.

Deduplicate by source/context, conversation ID, and generation ID before any aggregation;
conflicting duplicates or missing stable IDs are excluded with their reason. Assign each generation
once to one leaf mode. A generation spanning the analysis child boundary remains excluded from
both child and parent totals. `build-all` rollups are non-additive and show their child membership;
parent-only records remain unassigned. Retain per-generation values and never sum cumulative
metadata again; cumulative-only usage without a verified per-generation delta stays unavailable.

Group by observed lifecycle mode, coding host, provider, and model; include `spec`, `plan`, and
`ship` when observed; include `timing-analysis` when observed, including its frozen partial interval. Never infer coding host from the model name; absent identifiers are
unavailable. Render supported generation-count and token-composition graphs with an adjacent
exact-value and coverage table. Use compact labels mapped to exact observed identifiers. For each
group report unique generation count and supported input, output, cached input, and reasoning usage;
avoid double-counting cached input within input or reasoning within output. Compute fresh input or
shares only with documented compatible partitions and a nonzero denominator.

Report model execution duration only from an explicit source field with known unit and measurement
semantics; generation spans remain end-to-end agent spans and never substitute for model execution.
Report source-reported cost with its currency and source semantics. Never estimate cost from tokens
or pricing. Do not sum different currencies or incompatible metric semantics; partition their rows.
Missing values are unavailable, never zero; preserve explicit observed zero. Show available/eligible
generation counts for each metric. Label partial aggregates as observed subtotals and disclose the
denominator. Incomplete pages, query failures, or missing fields affect only supported enrichment;
local timing analysis still completes. Mark missing coverage and never imply no activity. With no
attributed generations, show the gap and exclusion counts instead of a fabricated zero-usage graph.

Identify source/context, query timestamp, analysis range, and frozen cutoff, plus attribution class,
excluded-record counts/reasons, and retrieval completeness. For each observed mode, state an
actionable suggestion and name the supporting metric, value, coverage, and limitation. For example,
a measured fresh-input concentration can support a trial of smaller context with a repeat
measurement; it does not establish savings. When evidence is insufficient, say so and propose a
specific next measurement, such as complete mode tags or per-generation duration. Keep suggestions
within observed scope; do not claim model quality, productivity, savings, or causal improvements.
Apply the report's existing Mermaid rendering, frozen-cutoff, and raw-byte integrity checks to this
section. Optional telemetry failure never waives those checks or the five local views.
