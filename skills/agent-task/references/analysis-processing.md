# Shared Timing Analysis Processing

Paths: apply [effective locations](workflow-artifact-naming.md); literals below show defaults.

This is the complete agent-executed report workflow for both entry points: standalone
`timing-analysis` and automatic `ship`/`build-all` Batch Closure. The Python invocation renderer
and scoped AgentO11y retrieval helper supply evidence; neither replaces this full report procedure.
Use `logs/LOG-simplify-ticket-headers.md` as a worked example of sequence detail, reconciled
usage, coverage, and graphs. Its **Presentation changes: root cause and resolution — 2026-10-01**
section records the approved presentation and bounded local-render evidence; the original host
contrast cause remains unverified. Reuse its decisions, never its task IDs, counts or participant list.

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
instead of skipping silently. An automatic bake or ordinary standalone rerun is idempotent and
never duplicates or regenerates an existing report. An explicit user request to enrich or improve
an existing report is a narrow derived-report refresh: preserve its frozen cutoff and the entire
pre-bake raw region, including title and schema bytes; stage and verify only the requested report
and its task-stem assets. Do not use later evidence to revise frozen timing totals. Record the
later telemetry query timestamp and coverage separately. A request to run standalone analysis
without a refresh instruction keeps the report frozen.

An explicit user request to rehydrate selected charts also permits presentation repair of
selected completed-turn `## Analytics Prelude` regions and their affected task-stem assets.
Preserve the report's frozen cutoff, original prelude completion endpoint, original source values,
and each region's evidence scope; never extend a prior view with later events. Preserve unselected
preludes. This bounded repair does not reopen delivery or change raw evidence, and an ordinary
rerun still preserves every existing report, prelude, and asset.

Place the complete report after the log title and schema and before the first raw `## Turn:`.
If present, place it before the first turn's `## Analytics Prelude`, keeping that prelude immediately
beside its own turn. This applies to any turn ID, without matching a particular UUID. Later raw events
still append at EOF.

When an existing report is below the raw turns, relocate the complete existing report byte-for-byte;
never recalculate it or change its frozen cutoff. A report already in the required position is a no-op
unless the user explicitly requested a derived-report refresh.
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

- An end-to-end Gantt timeline of the task's elapsed wall-clock lifecycle and delivery phases.
- An evidence-driven end-to-end sequence diagram whose participant count follows the observed record.
- A Copilot request-to-review latency chart.
- A review feedback-loop diagram.
- A compact table of totals, medians, and ranges.

### Task-wide interpretive completeness

For every new enabled report and explicit derived-report repair, each of the five local views
and `### Per-Mode Model Usage` must contain exactly one `**Key takeaway:**` paragraph
immediately followed by exactly one `**Key suggestion:**` paragraph. Both paragraphs must be
nonempty, ordinary prose directly under their own view heading. A table, fenced example, nested
subsection, another view, raw turn, or per-turn Analytics Prelude cannot satisfy this requirement.
The takeaway explains what that view's evidence establishes and its limits; the suggestion names
an evidence-backed action or concrete next measurement. Keep supported interpretations when
telemetry is unavailable; never invent zero usage, attribution, causal improvements, or savings.

Use these level-three view titles in new reports and requested repairs: `End-to-end Gantt timeline`,
`Evidence-driven sequence`, `Copilot Request-to-Review Latency`, `Review Feedback Loop`,
`Timing Totals`, and `Per-Mode Model Usage`. Invocation chart subsections remain between the local
views and model usage and do not replace any required view or its pair.

Validate the actual candidate task-wide report before publication, then validate the saved log
again after read-back with this skill's read-only helper:

```sh
python3 "$AGENT_TASK_SKILL_ROOT/scripts/validate_timing_analysis.py" --log "$CANDIDATE_LOG"
python3 "$AGENT_TASK_SKILL_ROOT/scripts/validate_timing_analysis.py" --log "$SELECTED_LOG"
```

For each new enabled report or explicitly requested derived-report repair, add
`--sequence-coverage` to both commands. It checks the event inventory, timed arrows, declared
participants, and every pre-cutoff raw skill invocation. The unflagged command remains the
structural check for ordinary frozen-report inspection; an ordinary rerun never retrofits an old
report. A sequence-coverage failure blocks publication just like a structural failure.

Set `AGENT_TASK_SKILL_ROOT` to the installed skill directory, `CANDIDATE_LOG` to the staged
candidate outside the repository, and `SELECTED_LOG` to the selected log. The helper checks the
marked task-wide region, unique required views, pair count, paragraph adjacency and scope, and
per-mode recommendation coverage. For an unmarked legacy report, identify its full unambiguous
boundary first and validate a temporary marked copy; preserve its unmarked publication format.
Reject ambiguous boundaries instead of guessing. Review every interpretation against the exact
metric, value, coverage, and limitation in that frozen report; structural validation does not
establish semantic truth or actionability. A failure blocks publication and leaves the report and
assets unchanged, subject to the existing raw-event and concurrent-write rules below.

Both standalone and automatic entry points use this completeness gate. It applies only to new
enabled reports and explicitly requested repairs, after the existing configuration and frozen-report
decisions. Disabled analysis and ordinary frozen-report reruns do not run this new content gate,
silently backfill missing commentary, or reopen completed tasks.

### Shared Presentation

For both entry points, use `scripts/timing_presentation.py` to format explicit evidence for new
reports and authorized repairs. It supplies labels and init directives, not a report generator or
evidence collector. Set `PRESENTATION_EVIDENCE` to a staged JSON file outside the repository and
`AGENT_TASK_SKILL_ROOT` to the installed skill directory, then run:

```sh
python3 "$AGENT_TASK_SKILL_ROOT/scripts/timing_presentation.py" --input "$PRESENTATION_EVIDENCE"
```

Input example (replace every illustrative value with recorded evidence; omit unused sections):

```json
{
  "intervals": ["2000-01-01T00:00:00Z", null, "2000-01-01T00:01:05Z"],
  "usage": {"input_tokens": 1000, "output_tokens": 30, "cached_input_tokens": null},
  "issue": {"issue_type": "Task", "title": "Recorded title", "key": "EXAMPLE-1", "wrap": 48},
  "diagram": {"kind": "gantt", "theme": "inherit"}
}
```

Consume the JSON output: `intervals` preserves arrow order and untimed null entries; `usage` is
the compact phase label; `issue.text` is the full plain label for the endpoint table and
`issue.mermaid` is escaped diagram text with generated line breaks; `diagram` is the init directive
to place before `gantt`, `sequenceDiagram`, or `flowchart`. Repeat with the appropriate `kind`
(`gantt`, `sequence`, `flowchart`); use `inherit` for embedded reports and `light`/`dark` for exports.
`inherit` follows the host's configured Mermaid theme, not the operating system's color preference.
For explicit exports, select the requested Mermaid theme and a matching explicit canvas background;
for example, Mermaid CLI uses `-t default -b '#ffffff'` for light and
`-t dark -b '#0b1220'` for dark. A transparent SVG does not set the surrounding page's background.
Numeric `layout` overrides are bounded per diagram. Start Gantt at width 1400 and left padding 360;
increase space and adjust wrapping for the actual longest label. Never clip or abbreviate a title
to fit a fixed width. A missing recorded title is `null` and displays `title unavailable`.

Resolve the operating system's configured local timezone once per render using the helper's
`resolve_os_timezone()`; use `local_timestamp()` for clock labels. Its optional CLI `timestamps`
list accepts source ISO timestamps or null and returns `timestamps` with the resolved IANA
`timezone` and local ISO `values`. Use an empty list to resolve the zone alone. Do not infer the
zone from a source offset, process `TZ`, browser default, or assumed location; if OS timezone
resolution is unavailable, fail closed rather than substitute UTC.

Display all real clock times on chart axes, milestones, endpoints, cutoff annotations, and tooltips
in that resolved zone and explicitly label the chart's timezone. Apply date-specific offsets,
including daylight-saving transitions; show offsets wherever repeated local times need distinction.
Use epoch-based instants for real Gantt geometry (`dateFormat x`), then pin render workers to the
resolved OS timezone so ticks agree with labels. Do not position events using timezone-naive local
strings. Preserve original source timestamps, offsets, fractional precision, source attribution,
and instant-based elapsed arithmetic in the adjacent evidence tables. Display conversion must not
change instants, chronology, interval totals, cutoff membership, or usage totals.
Duration-only charts and sequence intervals remain timezone-neutral; never present a synthetic
aggregate anchor as a real local date or clock time. Verify mixed source offsets, local-date
rollover, daylight-saving transitions, and actual exported ticks in both themes.

Use `Epic / <recorded title> (<key>)` and `Task / <recorded title> (<key>)` consistently in Gantt
sections and supporting tables. Resolve exact capitalization, titles and keys from recorded ticket
evidence. Remove the redundant E/T legend. Preserve original labels in tables; use escaped labels
for Mermaid, including punctuation, rather than inserting arbitrary recorded text as diagram syntax.

Compute each sequence label from the preceding timed checkpoint. The first is `Start`; exact
coincidences say `Same recorded time`, never zero operation runtime. Untimed arrows and notes do not reset
the reference. Reject decreasing or timezone-naive checkpoints; separate compound timestamped messages
into individual arrows. Display positive intervals at whole-second precision (truncate fractions,
with `<1s` for a positive subsecond gap), while preserving fractional exact endpoints in the evidence
table. Do not sum rounded display labels as exact totals or use cumulative task-start offsets.
Keep provider actions distinct from read-backs, and explain in prose that elapsed intervals include
unobserved gaps and do not establish service, tool or model runtime.

When response-level usage is reconciled, phase notes show counted responses followed by a second
line of input, output and cached-input counts. Use millions with two decimals, thousands with one decimal and smaller counts exactly
(for example, `3.68M input / 25.4k output / 3.57M cached`). Keep exact counts and coverage in the
adjacent table. Missing telemetry is `null`/unavailable, never fabricated zero; explicit zero remains
zero, and cached input is a subset of input. Preserve phase boundaries and frozen subtotals.
Remove redundant duration-definition and no-review-summary bars while retaining the duration
explanation, timed polling/final-scan arrows, review-availability statements, phase usage notes and
after-cutoff separator. Do not drop evidence to simplify presentation.

The shared directives pair boxed text `#111827` with explicit gray, blue or yellow fills and visible
borders. Keep unboxed labels, arrows, and axes theme-appropriate; no blanket text-color override.
Preserve native large surfaces and unboxed colors, including Gantt section bands and titles.
Use the helper's targeted outside-label correction to inherit theme-appropriate Gantt text when
active/done bar styles would otherwise override it. Keep intentional small paired boxes readable;
do not recolor all text, remove every fill, or force light panels across a dark chart.
Exercise all four alternating section styles and short active/done bars when checking contrast.
Sequence numbers use white 18px bold digits on blue radius-10 circles with no stroke; keep the
quote-free marker selector, actor/note semibold layout settings and at least 24px box margin.
Number size and spacing must preserve message order without obscuring labels. Flowchart styling
covers SVG text and HTML labels. The invocation renderer reuses the shared Gantt config while
preserving its separate mode palette, width and exact-duration key.

Render representative Gantt, sequence and flowchart diagrams in light and dark themes before
publication. Theme fidelity and text contrast are separate acceptance criteria: broad surfaces must
retain the selected theme even when a mismatched surface has readable text. Check effective exported
styles and computed foreground/background contrast, including composited section bands, outside
Gantt labels and flowchart edge labels; successful rendering alone does not prove CSS applied.
Render the same inherited source under light and dark host configurations with an opposite browser
color preference, and explicit source themes under the opposite host theme with matching canvases.
Check mixed diagram order in one host session to detect leaked theme state or CSS between charts.
Reject both unintended light broad regions in dark output and blanket recoloring of paired boxes.
Visually inspect full titles/keys, wrapped labels, note fit, arrows and single- and double-digit
sequence numbers, verifying all numbers and message order. Use observed participant counts, and test
long labels and different counts when changing shared presentation. Wait for fonts and layout to settle
before inspection. Correct clipping, overlap or ignored styles and rerender affected diagrams.
Record the renderer version and distinguish local export validation from unverified host behavior.
This gate never changes frozen cutoffs, usage totals, exact endpoints or historical log bytes.

Title the first view `### End-to-end Gantt timeline`. Use
`logs/LOG-discoverable-turn-log-and-ticket-schemas.md` as the lane-detail example: show evidenced
lifecycle modes, a separate lane group for each observed
ticket, ticket pickup to PR opening, PR opening to protected merge or closure, Jira Done milestones,
and the frozen cutoff. When a task has multiple PR attempts, retain the closed-unmerged attempts
and their endpoints instead of folding them into one generic phase bar. Add an exact endpoint and
source table beside the Gantt; distinguish provider action times from later local read-backs and
mark overlapping parent/child lanes non-additive. Do not substitute generic `P1`/`P2` bars for
known modes, tickets, and PRs. If a mode start is estimated, backfilled, or absent, label its bar
an observed window with the true start unavailable; never present it as an exact mode duration.
Describe an upper or lower bound only when explicit endpoint evidence supports that direction.
For legacy logs without canonical mode boundaries, show only supported observed windows and state
which lifecycle mode durations cannot be recovered. A separate non-overlapping phase table may
define response-usage buckets for the sequence, without replacing these delivery lanes.

Title the view `### Evidence-driven sequence`. Match the detail of the ticket-headers example:
show each evidenced mode handoff, user decision, ticket transition, test result, review request or
submission, pull request creation, CI check, protected merge, and relevant closure read-back as
separate interactions with only the participants observed in this task. Distinguish action
timestamps from later read-backs and apply the shared consecutive-checkpoint interval labels.
Before drawing, inventory every material pre-cutoff event in raw source order: its exact timestamp,
source, actor and participant, interaction, and sequence disposition. Include recorded skill
invocations and mode handoffs, user decisions, local checks, provider actions and read-backs, and
relevant closure events. The inventory has no fixed participant count. Keep repeated and same-time
skill calls as separate rows in their recorded order; never use a post-cutoff event to change the
frozen timing or usage population. Keep an observed action distinct from a later local read-back.
Publish the pre-cutoff inventory beside the diagram as the timed checkpoint table with exactly
`Checkpoint | Exact instant | Source | Participants | Gap from preceding timed checkpoint` columns.
Give every timed arrow one row in the same order, put its exact offset-aware instant and evidence
source there, and record its declared Mermaid `actor->>participant` aliases in `Participants`.
Calculate each gap from the preceding table row and use that gap as the arrow-label prefix.

Show every recorded skill call as an agent-to-skill arrow labeled `invoke $exact-skill-name`.
Declare the skill participant explicitly; use separate participants where the observed skills have
different provenance, including Agent Skills routing and Agent Tasks. Invocation means the agent
called a skill; do not add an independent skill execution, response, or runtime arrow without
separate observed evidence. When both local repository tests and GitHub Actions checks appear,
give them distinct participants and retain their distinct source timestamps. Run the semantic
`--sequence-coverage` gate against both the staged candidate and saved log; reconcile any missing,
extra, mislabeled, or reordered invocation with the raw events before publication.
Name the first timed observation in adjacent prose. REST `201` proves request acceptance only,
not a submitted review. State the exact external action times and later local observation times
in adjacent prose or an evidence table. Show recorded modes, user decisions, ticket actions, tests,
review, pull request, CI, and merge interactions from the first recorded mode start through the
cutoff; exclude events after the frozen cutoff from timing and usage totals. If later closure events
help readers follow the sequence, put an explicit after-cutoff separator before them. Label missing
outcomes unobserved instead of inventing them. When response-level usage is reconciled below, add
compact phase notes with counted response and token subtotals and an adjacent exact-value table;
never attribute those tokens to an individual Jira, GitHub, Copilot, tool, or user arrow.

For a new enabled bake, calculate each eligible `## Turn:` independently, then combine its
durations into one mode chart and one skill chart pair for the log. Exclude inter-turn gaps from
all sums.
Use `scripts/render_invocation_elapsed.py` from this skill directory with the selected
`logs/LOG-{slug}.md` as the default `--log`; pass the actual selected log and `--repository-root "$TARGET_REPOSITORY_ROOT"` so links and configuration use the same target context. Stage its output outside the repository first; the published names
are `LOG-{slug}-log-*` under the effective LOG asset root (`logs/assets/LOG-{slug}-log-*` illustrates default placement). Use the renderer's explicit `Mode started`/`Mode ended` or verified current `Mode analysis cutoff`,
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
links on an ordinary rerun. An explicit user-directed derived-report refresh may replace only
the affected task-stem charts after staging and the same read-back checks. Publish only after all
report Mermaid blocks and staged charts render successfully; a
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
and title/schema and per-turn preludes are unchanged. For explicitly requested report/prelude
rehydration, exclude only explicitly selected derived regions from the comparison; raw bytes,
title/schema, pre-bake header metadata, and unselected preludes remain unchanged. Preserve each
selected region's original cutoff and completion endpoint. For relocation, also verify the existing report
bytes are identical. For an explicit refresh, preserve its cutoff and compare every byte outside
the identified derived regions, including pre-bake header metadata. Confirm exactly one task-wide
report precedes the first raw turn and its prelude.
Immediately before saving, re-read the target and compare it with the original snapshot; concurrent
changes abort the write and require rebuilding from a fresh snapshot. Read the saved file back and
repeat the byte, count, and order checks; report the updated file path and verification evidence.
A successful bake may rewrite or relocate the selected task log itself: the task's own
`logs/LOG-{slug}.md`, or the existing task log selected by standalone mode or named in an explicit presentation request. It must
mutate only the selected log and its task-stem chart assets under the effective LOG asset root (`logs/assets/` by default) for a new enabled
bake, plus verified asset indexing in an existing matching task as described above.
Preserve all other files. On relocation of an existing report, mutate only the selected log.

### Per-Mode Model Usage

For a new enabled bake or an explicit user-directed derived-report refresh, include `### Per-Mode Model Usage` inside the task-wide Timing Analysis
markers, after the five local timing views and invocation charts. Apply the shared two-toggle gate,
historical retrieval readiness, and the
[Analytics Prelude's user-scoped read-only query and redaction rules](turn-logging.md#analytics-prelude).
Unknown active-session hook trust is not a reason to skip an authorized historical refresh. On disabled or unavailable
AgentO11y enrichment, record the exact skip reason here; generate no enriched graphs or
enrichment-based suggestions. Retain the required takeaway/suggestion pair and a recommendation
for each locally observed mode: identify the unavailable metric and its coverage limitation, then
name a concrete next measurement. This is a measurement suggestion, never invented enrichment.
An `Enabled: false` bake adds no section. Existing reports remain
frozen on automatic and ordinary standalone runs: never backfill an existing report for newly
available telemetry without an explicit user request. Even on a requested refresh, later retrieval
does not move the original analysis cutoff or introduce post-cutoff evidence into frozen totals.

For a recorded Codex session, run `scripts/retrieve_agento11y_usage.py` with verified `--from`,
`--to`, `--conversation-id`, verified `--context` (active gcx context by default), and `--expected-cwd`
when verified; otherwise verify the unique worktree match. It reads effective
`config.tags.user` from `agento11y doctor --json` and filters `span.agento11y.tag.user` server-side.
Only an ID found in that complete single-page scoped search can be retrieved. Output
contains generation IDs, timestamps, model and usage, never prompts, tool payloads, user tags,
worktree paths or raw errors. Narrow incomplete pages; never use unfiltered discovery.
Discovery may extend to the verified containing host-turn completion to find a crossing
generation, without moving the frozen cutoff or widening identity scope.

The AgentO11y doctor lookup and each gcx search and detail request get one initial attempt and up
to five retries for transient HTTP 429/5xx, timeout, or connection failures, with bounded backoff. A temporarily empty scoped
search also gets those five retries when the log supplies a known conversation ID. Authentication,
filter rejection, unsafe identity, mismatched user/worktree, malformed data, and incomplete pages
fail closed without a broader query. After exhaustion, mark only AgentO11y enrichment unavailable
with the sanitized retrieval reason and attempt count; keep the five local timing views. Run no
retrieval when either enrichment toggle is disabled. Other coding hosts use the same exact-user,
bounded-retry, completeness, and safe-projection rules with their supported host identity source.

Require a verified task/conversation match before mode attribution;
exclude generations completing after the frozen cutoff from whole-generation totals. Consistent direct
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

For a generation crossing mode or phase boundaries, use finer host-native per-response usage only
when the source records have stable session and response identity, explicit completion timestamps,
and the same measured token fields. Identify compaction by an explicit compaction event linked to
its response ID; exclude only a compaction response demonstrably omitted by the matched AgentO11y
generation, and report its values separately. Sum every other response in the complete matched
generation and reconcile input, cached input, output, reasoning output, and total tokens exactly
to the AgentO11y usage fields. Check that cached input is within input and reasoning output within
output. If any field, identity, scope, or equality check fails, do not make response-level mode or
sequence claims; retain the generation-level exclusion and explain the gap. Never prorate a
generation by elapsed time or treat an excluded compaction response as zero.

Once reconciled, place response usage in the leaf-mode and sequence-phase intervals containing its
completion timestamp. A response whose start could cross a child-mode boundary remains unassigned
unless a trustworthy start is recorded. Exclude completions after the frozen cutoff from the
pre-cutoff subtotal. Label each bucket `observed subtotal`, list counted versus eligible response
records, and keep parent envelopes non-additive. A response's tokens describe that response; they
do not measure the cost or runtime of the nearby repository, Jira, GitHub, Copilot, or user action.
Use the ticket-headers sequence and usage tables as the presentation example.

Native usage-recorded timestamps may support sequence observation windows with the
same identity, deduplication, compaction, and exact-field reconciliation. Label usage recorded
during each window, not mode-attributed execution totals; disclose missing response start/completion pairs.
Preserve timestamp precision, cutoff, coverage and exclusions.

Group by observed lifecycle mode, coding host, provider, and model; include `spec`, `plan`, and
`ship` when observed; include `timing-analysis` when observed, including its frozen partial interval. Never infer coding host from the model name; absent identifiers are
unavailable. Render supported generation-count and token-composition graphs with an adjacent
exact-value and coverage table. Use compact labels mapped to exact observed identifiers. For each
group report unique generation count and supported input, output, cached input, and reasoning usage;
avoid double-counting cached input within input or reasoning within output. Compute fresh input or
shares only with documented compatible partitions and a nonzero denominator.
When exact response reconciliation supports finer mode totals, render observed input/output token
volume and cached/fresh-input plus reasoning/other-output composition by mode. Show separate scales
for very different input and output magnitudes, preserve exact values in the neighboring table,
omit zero or unavailable logarithmic points, and distinguish unassigned and parent rows from plotted
leaf modes. Stage dark and light PNG/SVG charts, verify table/chart agreement, and visually inspect
both themes before publication. A task-specific renderer may follow the ticket-headers example;
it must read the report table rather than duplicate values in chart code.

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
Write these recommendations in one table within this view with the exact columns
`Mode | Metric | Value | Coverage | Limitation | Action`, one nonempty row for each observed mode.
Keep this table separate from the view's single takeaway/suggestion pair. Determine the observed
mode set from the frozen report's evidence tables headed `Mode`, `Mode or scope`, `Lane`, `Phase`,
or `Interval`, including
non-additive parent modes, never from recommendation rows themselves. When local evidence
establishes a mode that those tables cannot represent (including unavailable telemetry), pass a
repeatable `--observed-mode MODE` to both validator calls; these arguments add to table-derived
coverage and cannot remove an observed mode. Record the independent local evidence for each
argument. Do not borrow modes from later turns beyond the cutoff or treat unassigned records as
a mode. With no independently observed mode, write `Observed modes: unavailable;` followed by
the specific nonempty evidence limitation, and omit mode rows. Absence of evidence tables alone
does not establish that no mode was observed.
Apply the report's existing Mermaid rendering, frozen-cutoff, and raw-byte integrity checks to this
section. Optional telemetry failure never waives those checks or the five local views.
