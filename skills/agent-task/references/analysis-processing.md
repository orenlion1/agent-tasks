# Shared Timing Analysis Processing

Paths: apply [effective locations](workflow-artifact-naming.md); literals below show defaults.

This agent-executed workflow serves both entry points: standalone `timing-analysis` and automatic
`ship`/`build-all` Batch Closure. The local preparation and presentation helpers supply evidence and
formatting; the agent stages, reviews, renders, validates, and publishes the selected report.
Use `logs/LOG-simplify-timing-analysis.md` as a historical example of compact charts and local
usage enrichment. Reuse its presentation principles, never its IDs, values, participants or cutoff.

## Analysis Invocation

The caller validates selected-log identity and ownership before any boundary append. Before
automatic analysis starts, while ship is still the verified active leaf, append its `Mode analysis
cutoff` with the recorded task, turn, invocation, and parent IDs. This current-execution handoff
cutoff and the analysis child's `Mode started` use the same observed timestamp. The ship
start-to-handoff window is an eligible prior leaf interval; the parent's true mode end remains
unavailable. Require the recorded ship start and verified active identity; never add historical or
retrospective handoff cutoffs. Without that proof, omit the parent checkpoint and mark its attribution
unavailable. Standalone has no ship handoff.

Record the true entry as a distinct `timing-analysis` leaf invocation before analysis work, including configuration
checks. Append `Mode started` with observed timestamp, task slug, host turn ID, canonical invocation
ID, parent invocation ID and observed host under [Mode Boundaries](turn-logging.md#mode-boundaries).
Standalone uses parent `None`; automatic analysis uses the active ship invocation. Preserve the
outer selected mode. Do not derive IDs from a branch, ticket or revision. Reuse of an existing
frozen report records only the new invocation/outcome in raw events, outside that report.

If entry was not observed before analysis work, its true start and full analysis duration are
unavailable. Never infer full analysis duration from a later publication window, response completion,
first usage row or reconstructed boundary. A separately observed publication window may be reported
with that precise label and endpoints; never backfill `Mode started` or present it as complete analysis.

For a new report, finish evidence gathering, append `Mode analysis cutoff` for the verified current
analysis leaf, and freeze that observed timestamp before rendering. Display its explicit
start-to-cutoff window as a `partial interval` and `observed subtotal`. Its true end, including
rendering and publication, is unavailable in its own report. Append `Mode ended` only when the
invocation actually ends, including disabled, reused and failed outcomes. Later events never trigger
a recursive bake. Show overlapping parents but exclude child intervals from parent attribution;
parent and child elapsed/usage totals are non-additive. Historical invocation records without
canonical parent/leaf IDs remain timing evidence with attribution unavailable.

## Timing Analysis Configuration

Timing Analysis is enabled by default. Apply [timing-analysis.md](timing-analysis.md) and `scripts/resolve_timing_analysis_config.py` before
checking for an existing bake. Resolve `effective_views` before opening the manifest or any private
source. Master `Enabled` and each view flag govern generation; disabled views generate no charts,
usage queries, or placeholder sections. Invalid configuration blocks the bake and parent closure
without falling back to stock. Standalone reports the sanitized failure and stops analysis.

With `Enabled: true`, require the task-wide bake for effective selected views at an eligible boundary.
With `Enabled: false`, record an explicit disabled skip and return without report mutation. A disabled bake produces no Timing Analysis mutation. Also skip when every effective view is false. This skip cannot waive any other completion gate.
Required raw logging and completion metadata remain
independent. Do not materialize this configuration during `init`, `spec`, or `plan`; those reads are read-only.
Loading this reference never materializes settings. At eligible closure or standalone analysis, `--materialize` exclusively copies stock only
when configuration is absent and verifies bytes. Never overwrite or migrate existing settings.
Legacy AgentO11y is inert compatibility metadata; local usage requires no telemetry setup.

Use `scripts/prepare_local_timing_analysis.py` to apply that gate, verify the effective TASK/LOG
naming identity, and invoke `collect_local_usage.py` only for proved task bindings. Set
`AGENT_TASK_SKILL_ROOT` to the installed skill directory, `REPOSITORY_ROOT` to the target root,
`TASK_SLUG` to the resolved slug, `SELECTED_LOG` to its existing log, `TIMING_CONFIG` to the named
settings and `BINDING_MANIFEST` to the private exact-binding manifest. Set `CODEX_ROOT` and/or
`CLAUDE_ROOT` to explicitly authorized absolute source-store roots containing regular source files.
Pass only available authorized host roots: omit an unavailable host's flag, never supply an empty
path or rely on implicit private-store discovery. No root is opened merely because it is a native
host default. The command below requires both named roots; remove the unused host flag when only
one authorized store is available.

```sh
python3 -B "$AGENT_TASK_SKILL_ROOT/scripts/prepare_local_timing_analysis.py" \
  --repository-root "$REPOSITORY_ROOT" --slug "$TASK_SLUG" --log "$SELECTED_LOG" \
  --config "$TIMING_CONFIG" --manifest "$BINDING_MANIFEST" --materialize \
  --codex-root "$CODEX_ROOT" --claude-root "$CLAUDE_ROOT"
```

Consume its `agent-task-local-timing-preparation/v1` receipt: `status`, `usage_status`, field-specific
`reason`, resolved configuration, `selected_keys`, `effective_views`, validator `selected_views`,
`selected_extra_keys`, verified relative artifacts and sanitized `usage`. The helper does not render,
publish, create bindings, or authorize writes. A missing manifest or unavailable source produces
timing-only output with its precise sanitized reason, while supported timing still renders. Only
`source_root_unavailable`, `selected_source_unavailable` and `source_unavailable` are recoverable
source categories (`usage_status: unavailable`, `usage: null`). Malformed records, conflicting
identities/usage, invalid proofs, missing requested snapshot/phase evidence and unknown errors fail
closed; they cannot become source-unavailable skips or synthetic zero usage. A valid LOG without a matching TASK remains timing-only with
`task_artifact_unavailable`; do not invent task identity or read private sources for it.

## Timing Analysis

With the validated setting enabled and a selected view effective, automatic analysis is eligible
after every planned ticket has verified completion evidence and scope-wide gates pass; standalone
requires only validated selected-log ownership. If no report exists and the enabled bake is eligible,
save exactly one task-wide `## Timing Analysis` after the log title and schema, before the first raw
`## Turn:` and before the first turn's `## Analytics Prelude`. This applies to any turn ID; keep each
prelude beside its own turn. Later raw events still append at EOF. The task-wide report is distinct
from the per-turn `## Analytics Prelude`. Stock selects `End-to-end Gantt timeline` and
`Evidence-driven sequence`; use every effective selection from the receipt, not a fixed six-view
requirement. Clearly identify unavailable data in each affected view. Use only explicit timestamps for elapsed
wall-clock time, never tool runtime; distinguish provider action timestamps
from later read-backs. Omit an incomplete timing pair and name its unavailable endpoint. Never
invent attribution, runtime, timing boundaries, medians or totals.

An automatic bake or ordinary standalone rerun is idempotent and never duplicates or regenerates an existing report;
do not regenerate or overwrite its chart assets. Reuse the frozen report and record the current
outcome outside it. Changing the setting never removes or rewrites a prior bake. Re-enabling does not duplicate or
retroactively backfill it or reopen a verified completed task.
For an eligible new report, an enabled but unavailable log fails closed rather than silently
skipping. Later events never move the cutoff.

For explicitly requested historical validation or new local enrichment of a frozen report, create a
separate versioned report and task-stem assets. Preserve the original report, raw records, cutoff,
existing assets, title and schema byte-for-byte. Validate the new selected views against the original
raw source with `--raw-log`; identify both original cutoff and later validation timestamp separately.
Append only a link and validation receipt to the selected log; never revise historical metrics using
later evidence. Ordinary reruns do not create a versioned report.

An explicit user request to rehydrate selected charts permits repair of only explicitly selected
derived regions, including selected completed-turn `## Analytics Prelude` regions and affected
assets. Preserve frozen cutoff, original prelude completion endpoint, source values and evidence
scope; preserve unselected preludes. An explicit presentation request may relocate an existing
report even for a completed task or a disabled bake: relocate the complete existing report
byte-for-byte, never recalculate it or change its frozen cutoff. A report already in the required
position is a no-op. Automatic placement never reopens completed tasks or backfills presentation.

Identify complete boundaries outside fenced code blocks: nested report headings belong to the
report; trailing raw feedback, skill events, and closure records do not. Never use the next
level-two heading or EOF alone to delimit a legacy report. Distinguish legacy per-turn reports from the task-wide report;
with multiple task-wide reports or ambiguous boundaries, stop without mutation. New reports use exactly one
`<!-- agent-task-timing-analysis:start -->` / `<!-- agent-task-timing-analysis:end -->` pair.
Preserve existing unmarked reports; inspect them using an unambiguous temporary marked copy.

### Task-wide interpretive completeness

Every selected view has exactly one `**Key takeaway:**` paragraph immediately followed by exactly
one `**Key suggestion:**` paragraph, directly under its own heading. Each is nonempty ordinary
prose, not a table, fenced example, nested subsection or another view's commentary. Explain the
metric, value, coverage and limitation; give a measured suggestion or name the next measurement
when evidence is insufficient. Usage cannot establish quality, productivity, savings or causal
improvement without independent evidence.

Validate both staged and saved selected reports using `selected_views` from preparation. For the
stock two-view profile, set `CANDIDATE_LOG` to the staged candidate outside the repository and
`SELECTED_LOG` to the published report; `RAW_LOG` names its unchanged original raw source. For an
in-place new report, `--raw-log` may be omitted when that candidate contains its own raw evidence.

For a concise sequence, set `SEQUENCE_MAPPING` to its source mapping and `DETAILED_SEQUENCE`
to the linked exhaustive report. Both are staged with the candidate. Run the same check again
against saved paths after publication:

```sh
python3 "$AGENT_TASK_SKILL_ROOT/scripts/validate_timing_analysis.py" --log "$CANDIDATE_LOG" \
  --view 'End-to-end Gantt timeline' --view 'Evidence-driven sequence' \
  --sequence-summary "$SEQUENCE_MAPPING" --detailed-sequence "$DETAILED_SEQUENCE" --raw-log "$RAW_LOG"
```

Repeat `--view` only for effective selected task-wide headings. An exhaustive selected sequence
uses `--sequence-coverage --raw-log "$RAW_LOG"` directly instead of the summary flags. Summary
validation requires full coverage on its detailed dependency; it never waives that gate. The
mapping is `agent-task-sequence-summary/v1` with `milestones`, each containing ordered
`source_checkpoints` (original inventory row numbers) and an `observed_checkpoint` selected from
them. Map every displayed arrow once; compute its gap from the preceding displayed anchor.
Preserve the full inventory and cutoff in both reports. Review the meaning of each summary label
against its sources as well as the mechanical mapping.

Legacy calls without `--view` retain the six historical required views; they do not change new
selection defaults or retrofit frozen reports. Disabled analysis and frozen reuse skip new-content
generation. Structural success does not prove semantic truth: review exact sources and
interpretations too. A failed validation blocks publication and leaves assets unchanged.

### Shared Presentation

For selected diagrams in both entry points, use `scripts/timing_presentation.py` to format explicit evidence for new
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
Numeric `layout` overrides are bounded per diagram; supported boolean overrides are explicit.
Start with the helper's compact defaults: Gantt width 1400, left padding 300, right padding 40,
24px bars, 12px gaps and no extra bottom margin. Reduce unused title-to-bar and bottom-frame space;
fit horizontal ticks first and rotate or thin ticks only when real labels collide. Size padding from
rendered label extents and axis text, not a fixed large gutter. Keep responsive scaling and inspect
at a 900px viewport, including a 10px minimum rendered text size for the shared Gantt fixture;
increase width or padding only for demonstrated clipping/overlap. Never clip,
shrink illegibly or abbreviate a title to fit a fixed width. A missing recorded title is `null` and displays `title unavailable`.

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

Compute each sequence label from the preceding timed checkpoint in that displayed diagram;
a summary uses its preceding displayed milestone, not an omitted detail event. The first is `Start`; exact
coincidences say `Same recorded time`, never zero operation runtime. Untimed arrows and notes do not reset
the reference. Reject decreasing or timezone-naive checkpoints; separate compound timestamped messages
into individual detailed arrows. Display positive intervals at whole-second precision (truncate fractions,
with `<1s` for a positive subsecond gap), while preserving fractional exact endpoints in the evidence
table. Do not sum rounded display labels as exact totals or use cumulative task-start offsets.
Keep provider actions distinct from read-backs in the evidence, and explain in prose that elapsed intervals include
unobserved gaps and do not establish service, tool or model runtime.

Mode notes distinguish strictly attributed usage from observed-window reports under
[sequence enrichment](#local-sequence-enrichment). Show duration and total tokens, followed by a
second line of input, output and cached-input counts; retain response counts in the adjacent table. Use millions with two decimals, thousands with one decimal and smaller counts exactly
(for example, `3.68M input / 25.4k output / 3.57M cached`). Keep exact counts and coverage in the
adjacent table. Missing source fields are `null`/unavailable, never fabricated zero; explicit zero remains
zero, and cached input is a subset of input. Preserve phase boundaries and frozen subtotals.
Remove redundant duration-definition and no-review-summary bars; keep their necessary explanations
in prose. The summary retains mode notes and key outcomes; detailed polling, final scans, review
availability and after-cutoff boundaries remain in linked evidence.

The shared directives pair boxed text `#111827` with explicit gray, blue or yellow fills and visible
borders. Keep unboxed labels, arrows, and axes theme-appropriate; no blanket text-color override.
Preserve native large surfaces and unboxed colors, including Gantt section bands and titles.
Use the helper's targeted outside-label correction to inherit theme-appropriate Gantt text when
active/done bar styles would otherwise override it. Keep intentional small paired boxes readable;
do not recolor all text, remove every fill, or force light panels across a dark chart.
Exercise all four alternating section styles and short active/done bars when checking contrast.
Sequence numbers use white 18px bold digits on blue radius-10 circles with no stroke; keep the
quote-free marker selector and actor/note semibold text. Compact sequence defaults use 8px box
margin, 28px actor/message margins, 125px actors and 16px note margin, with no repeated footer actors.
Increase spacing only when rendered text or numbers collide.
Number size and spacing must preserve message order without obscuring labels. Flowchart styling
covers SVG text and HTML labels. The invocation renderer reuses the shared Gantt config while
preserving its separate mode palette, width and exact-duration key.

Render every selected Mermaid diagram in light and dark themes before publication.
Exercise flowcharts and invocation styles only when those views or their shared helper change. Theme fidelity and text contrast are separate acceptance criteria: broad surfaces must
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


### End-to-end Gantt timeline

Use descriptive lifecycle and ticket-delivery labels to chart observed windows from the first
recorded mode start through the cutoff: pickup, local verification, PR open to
protected merge, closure/Jira Done and report cutoff. Retain closed-unmerged attempts as separate
observed lanes. Use meaningful mode and full ticket labels, never generic phase-number bars when
identity is known. Show overlapping parent and child modes without adding elapsed intervals. Keep exact timestamp
sources and endpoints for each lane, action versus read-back and duration in an adjacent table.
Absent, estimated or backfilled starts do not establish a true start: show the observed window and
field-specific unavailable boundary. Record an explicit bound's direction only when the source does.
Missing usage does not remove supported timing lanes. Usage buckets supplement delivery lanes;
they do not replace them or claim provider execution duration.

### Evidence-driven sequence

Use a concise main diagram of key workflow milestones: observed mode outcomes, major delivery
transitions, meaningful failures/recovery and the frozen cutoff. Choose milestones from the evidence;
the participant count follows the observed record, with no fixed arrow or participant count. Omit parent/child invocation IDs from visible labels,
retaining them in raw evidence and machine-readable provenance. Use duration labels rather than clock
timestamps. Notes report mode duration and token usage or the exact unavailable reason, including
init when requested but unobserved. Render total usage and latest root context once, separately.

Preserve the full checkpoint table and a linked detailed sequence/report with every material
pre-cutoff mode handoff, user decision, ticket transition, test, review request/submission,
PR/CI/merge/closure action and read-back. The table remains in raw chronological order:

`Checkpoint | Exact instant | Source | Participants | Gap from preceding timed checkpoint`

Record source anchor, actor, target, interaction and disposition. Every detailed timed arrow has
its own inventory row and preceding-checkpoint gap. Same-time events stay separate; untimed
observations do not reset the clock. Each pre-cutoff skill event has an agent-to-skill
`invoke $exact-skill-name` arrow, including repeats and distinct AgentSkills/AgentTasks routing.
Keep local tests separate from GitHub Actions and skill invocations from provider actions. Never
invent skill response/runtime; REST `201` proves request acceptance only. Preserve polling, final scans,
review availability and compound timestamps in detail. For totals/coverage, exclude events after
the frozen cutoff; later events appear only below a labeled separator and never change frozen totals. Validate the summary mapping and
exhaustive dependency before and after publication.

### Local sequence enrichment

Use the packaged `scripts/enrich_timing_sequence.py` with the existing metadata-only preparation
receipt and a source-backed checkpoint inventory. It reads neither private stores nor AgentO11y;
it validates task identity, cutoff, deduplication and root/child admission before projecting usage.
Set `PREPARED_USAGE` to the saved preparation JSON, `SEQUENCE_INVENTORY` to explicit events and
mode windows, and `SEQUENCE_ENRICHMENT` to a resolved absolute output path in an existing
staging directory without symlink ancestors:

```sh
python3 -B "$AGENT_TASK_SKILL_ROOT/scripts/enrich_timing_sequence.py" \
  --prepared "$PREPARED_USAGE" --inventory "$SEQUENCE_INVENTORY" \
  --output "$SEQUENCE_ENRICHMENT"
```

The inventory schema is `agent-task-timing-sequence-inventory/v1`: `task_artifact`, `cutoff`,
`events` with `checkpoint`, `id`, `at`, `kind`, `mode`, `invocation_id`, and `mode_windows` with
`id`, `mode`, `start_checkpoint`, `end_checkpoint`, `partial`. Optional `requested_modes` lists
modes that must appear even when unavailable, such as init. Start events use `mode_started`; complete
ends use `mode_ended`, while observed partial ends use `mode_handoff` or `analysis_cutoff`.
Endpoints must share mode and invocation identity. Resolve these from explicit source boundaries; IDs are evidence, not chart labels. Select non-overlapping leaf windows, never parent
envelopes that double-count children. A missing init window stays unavailable; pre-mode activity
is not init. Repeated mode invocations aggregate only disjoint observed windows; preserve each leaf
and partial status in metadata. Use `--checkpoint` repeatedly to select cumulative observations
for displayed milestones; these observations are non-additive across checkpoints. The output
`agent-task-timing-sequence-enrichment/v1` separates cumulative `notes`, `observed_mode_windows`,
canonical `strict_phase_usage`, population `reconciliation`, field coverage and source hashes.
`--baseline-summary` optionally checks a saved source-hash-bound task subtotal before publication.

Keep two measures distinct. Strict phase/step attribution requires complete response boundaries
and a proved canonical join; provider arrows, elapsed overlap and report timestamps cannot prove
it. Never prorate tokens across an arrow. Observed-window totals instead count whole task-admitted responses by canonical `observed_at`
within explicit mode windows. Label these notes "reported within observed window" and name the
missing strict join. Never prorate or interpolate. Interior windows use `[start,end)`; a final
window ending at the inclusive frozen cutoff includes exact-cutoff observations once. Preserve
pre-mode, between-mode and post-mode residuals as unallocated, separate from recorded modes.

Report exact input/output/cached/total, root/child counts, all supported token fields and available
field denominators in the adjacent table/metadata. Missing fields and empty populations remain
unavailable, while observed zero remains zero. Sum mode windows plus residuals once and reconcile
to the admitted task population; raw cumulative snapshot comparisons remain separate. Keep
same-record root context counts, capacity and percentages together with their observation age or
source timestamp; they are never additive usage. Use `elapsed_duration` and `observed_mode_note`
from the presentation helper for compact safe labels, retaining exact durations/endpoints/counts
in evidence. Summary gaps are between displayed milestones; mode durations are their explicit
observed spans, with partial intervals marked. Neither establishes action or model runtime.

### Optional views

The separate Per-Mode Model Usage view is disabled by default; generate it only when explicitly
effective. Mode notes belong to the selected sequence and do not enable that optional view. Skill
invocation charts are disabled by default too; merely recorded skill events do not invoke
`render_invocation_elapsed.py`. The legacy latency/review/totals views and R1–R10 are optional
selections, not two-view pipeline dependencies. If enabled, preserve their source boundaries and
interpretive pairs; unsupported fields get precise gaps rather than fabricated zeros. Separate
invocation renderers remain utilities and cannot replace detailed sequence/raw coverage.

### Per-Mode Model Usage

`collect_local_usage.py` consumes an explicit private manifest with positive task/native IDs and
cutoff proof: ordinary human task commands or selected task/log artifact evidence verified in the
source, plus exact host, conversation, turn and contributing root turn. Parent/child admission needs
validated ancestry; cwd, branch, timestamps, AGENTS injection or a `verified=true` claim alone cannot
bind a task. Unrelated turns and raw-snapshot-only sessions remain excluded. Read private sources
read-only; emit metadata only, never prompts, tool payloads, source-store paths or secrets.

Deduplicate native Codex response ID/thread/turn records, preferring response `token_usage_record`
over overlapping legacy counters; retain canonical compaction usage. Claude assistant message IDs
reconcile duplicates, and structurally pure tool-result envelopes continue their human turn; mixed
or human envelopes remain barriers and tool data cannot prove a command. Conflicting response IDs
or malformed counters fail closed. Never sum cumulative carried history, inherited prefixes or
repeated snapshots as new response usage. Legacy deltas require an exact same-turn predecessor;
reset/missing baseline is unavailable, never zero.

A child requires exact parent/root ancestry and contributing root turn; exclude inherited parent
prefix records and reused child records from another turn. Keep root and child totals separate,
with additive totals only over deduplicated admitted responses. Parent aggregate and child totals
are non-additive when the parent already includes those children. Keep source host and model as
observed metadata; do not infer host from a model name or infer an unknown model from examples.

Task usage counts whole admitted responses observed through the cutoff even when response start
is missing. Strict per-mode/phase and step joins require complete source response start/end plus canonical
leaf/window/step evidence; completion timestamp alone is insufficient. Boundary-crossing records
are excluded from interval attribution, not prorated or guessed. Local native records without that
join retain task aggregate and make strict mode/phase/step fields unavailable; the separately labeled
observed-window measure does not supply that join. Historical missing
canonical IDs likewise do not invalidate supported task response totals.

Keep root and child context snapshots separate from request usage and separate from independent
raw accuracy snapshots. Context capacity, last-input, last-total, percentages and compaction context
are same-record observations: preserve their timestamp and semantics, never sum them. A context-only
observation may retain capacity even when last-input plus last-output does not reconcile last-total;
mark the request join unavailable rather than dropping supported context fields. Cache read remains
within input; Claude normalized input is fresh plus cache creation plus cache read, with cache-write
and reasoning fields shown only when observed. Explicit zero is valid; absent fields are unavailable.

An optional raw snapshot accuracy comparison is a separate population with exact source snapshot
IDs/cutoffs and table rows. Compare additive input/output/cached/total once across that population;
require every metric's deviation strictly below 10%, with exact 10% failing. Context utilization uses
the same snapshot numerator/capacity, not sums or cross-record joins. This comparison never admits
unrelated snapshot sessions into task usage and never substitutes cumulative snapshot totals for
attributed responses. Missing reference/source fields or identity/cutoff mismatch fail comparison.

Report coverage, available-count denominator and field-specific exclusion/gap reasons. Label partial
coverage as observed subtotals rather than complete task totals; no matched response is missing
evidence, not proof of no activity. With missing local usage, supported timing analysis still completes after its required checks.
Report model execution duration only from an explicit source field
with known unit and measurement semantics; otherwise execution is unavailable. Report
source-reported cost with its currency only. Never estimate cost from tokens or pricing. Do not sum
different currencies or incompatible metric semantics. Keep token usage as usage units, not cost.

### Staging and Publication

Freeze the newest pre-bake event as the cutoff, recording the active leaf checkpoint first when
applicable. Later parent-closure and delivery events never move the cutoff. Read the target as bytes
after raw start/cutoff events; stage the candidate outside the log and assets outside the repository.
Render the complete candidate outside the log and insert it once above the raw turns. Render-test
every required Mermaid block before insertion. A render failure blocks the bake and mutates nothing
in the report/assets; render failure leaves the repository unchanged apart from already appended
raw lifecycle events. Review full sequence
coverage, selected view commentary and shared presentation before copying any asset.

Compare every byte outside explicitly identified derived regions: raw bytes and their order are
identical, including title/schema, feedback, skill events, closure records and unselected preludes.
After relocation, existing report bytes are identical. A permitted prelude repair keeps its original
completion endpoint/scope; historical validation keeps original reports/cutoffs/assets byte-identical
and only appends its link/receipt. Before publication, re-read the target and compare it with the original snapshot; concurrent
changes abort the write. Read the saved file back, validate bytes, report count/order, exact frozen
cutoff and assets, and report the updated file path.

A successful bake may rewrite or relocate the selected task log itself. Mutate only the selected
log and its task-stem chart assets under the effective LOG root.
Index only successfully written/read-back assets in an existing matching TASK's Supporting Artifacts;
without a TASK, use the report's local artifact list. Never invent a task or change delivery state.
Do not touch unrelated logs, tasks, settings or assets. Apply this transaction to both entry points.
