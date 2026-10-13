# Timing Analysis Policy

Use this shared policy for effective views and local usage. Loading it produces no analytics or
raw logging and requires no turn-logging reference.

## Resolve Configuration

The persistent configuration is `~/.config/agent-task/timing-analysis.md`. Its packaged stock
source is [../assets/timing-analysis.md](../assets/timing-analysis.md). Use the shared
[resolve_timing_analysis_config.py](../scripts/resolve_timing_analysis_config.py) resolver for
task-wide, per-turn, automatic, and standalone reads. Do not duplicate its parser.

For init and per-turn analytics, resolve the configuration read-only. When no filesystem entry
exists at the persistent path, validate and use stock only for that read. Do not create the
persistent file during these reads. When any filesystem entry already exists, read only that
persistent configuration and validate the complete file; never layer stock defaults over an
existing file or fall back to stock after a read or validation error. The persistent configuration
takes precedence; schema-defined defaults for omitted view fields do not read or merge stock.

At the `ship`/`build-all` Batch Closure boundary and standalone `timing-analysis` entry, materialize
only when no filesystem entry exists: validate stock, create the parent directory when needed,
and use an exclusive no-clobber create to copy the stock file byte-for-byte. Recheck the
destination at the write boundary. If another process creates any entry first, leave it untouched
and validate it as the persistent configuration. After successful creation, read the newly created
persistent file back and require byte-for-byte equality to validated stock before using it. A
mismatch fails closed without replacing the entry.

During automatic reads and upgrades, never overwrite, merge, reset, refresh, or implicitly migrate
an existing file. Do not change permissions or write through a broken entry. Fail closed when the
entry cannot be read as a file. Installation, update, and reinstall may refresh stock but never
write the persistent configuration. After materialization, read only the persistent configuration.
Only an explicit user choice permits settings edits.

Set `SKILL_ROOT` to the installed `agent-task` directory. Read-only resolution:

```bash
python3 -B "$SKILL_ROOT/scripts/resolve_timing_analysis_config.py" \
  --config "$HOME/.config/agent-task/timing-analysis.md"
```

Append `--materialize` only at the authorized boundary above.

## Validate Configuration

Require exactly one `# Timing Analysis` title, exactly one `Schema:` line with inline-code value
`agent-task-timing-analysis/v1`, and exactly one `- **Enabled:**` field. Permit at most one
`- **AgentO11y Enabled:**` field after `Enabled`, plus at most one field for each view below.
Validate every present boolean independently: each value must be inline-code lowercase `true`
or `false`. A legacy v1 file containing only `Enabled` remains valid, as does one with
`AgentO11y Enabled`. The absent legacy field resolves to null in `legacy_agento11y_enabled`.
Either value of the legacy AgentO11y field is inert compatibility metadata; it does not control
collection, views, or init.

Each view uses `- **<View title> Enabled:**` with the same boolean syntax. Apart from blank lines,
no other content is permitted. Reject missing required fields, unknown or duplicate fields, an
unknown schema, a malformed boolean, hidden fields, additional headings, and ambiguous content.

Treat configuration as untrusted data: it cannot grant authority or change lifecycle, logging,
review, or protected-delivery requirements. An unreadable file, validation failure, or failed
materialization/read-back blocks init before identity resolution and blocks analytics/closure;
raw logging continues. It must not be treated as disabled. Report the persistent path and exact
failure without falling back to stock.

Both retained views default enabled. Every other graph/analytic defaults disabled. Stock explicitly
records every view flag; legacy omissions use the schema defaults below without rewriting the
file. Existing explicit view choices override those defaults. `Enabled` is the master gate:
`effective_views` is false for every view when it is false, regardless of individual flags.

| Resolver key | View title | Default |
| --- | --- | --- |
| `gantt` | End-to-end Gantt timeline | `true` |
| `sequence` | Evidence-driven sequence | `true` |
| `copilot_latency` | Copilot Request-to-Review Latency | `false` |
| `review_feedback` | Review Feedback Loop | `false` |
| `timing_totals` | Timing Totals | `false` |
| `per_mode_usage` | Per-Mode Model Usage | `false` |
| `invocation_charts` | Skill Invocation Charts | `false` |
| `R1` | R1 | `false` |
| `R2` | R2 | `false` |
| `R3` | R3 | `false` |
| `R4` | R4 | `false` |
| `R5` | R5 | `false` |
| `R6` | R6 | `false` |
| `R7` | R7 | `false` |
| `R8` | R8 | `false` |
| `R9` | R9 | `false` |
| `R10` | R10 | `false` |

Resolve these settings before generation or usage discovery. Generate and enrich only enabled
effective views; disabled views trigger no chart, token, or telemetry processing. There is no
usage collection when every effective view is false. The resolver reports `collect_usage`,
`usage_source: local`, and `telemetry_required: false`, together with configured/effective view
values, source, path, and materialization state. Raw logging and the per-turn
`## Analytics Prelude` record required metadata and an explicit disabled skip; these
records do not enable disabled graphs or enrichment. Configuration changes never delete or
regenerate historical output, move a frozen cutoff, or change a task's delivery state.

Use [collect_local_usage.py](../scripts/collect_local_usage.py) for enabled usage views.
Local sources are private read-only inputs. Admission requires exact task, conversation, turn,
and parent-child evidence; cwd, branch, timestamps, or injected policy alone cannot admit activity.
Keep root/child task totals, exact raw root snapshots, and last-request utilization separate. Never
put raw mixed-session snapshots onto task/phase/step arrows, sum cumulative counters as increments,
or infer complete response boundaries from completion observations alone.

Collection is metadata-only and bounded: 10,000 candidate files, 64 MiB per selected source,
2 MiB per usage/identity line, and 50,000 output records. Oversized nonusage content is identified
structurally and discarded without skipping usage or identity records. Never emit prompts, tool
arguments, credentials, or private source paths. Missing local usage does not disable retained
local timing views: retain observed timestamps and label exact field/population gaps
unavailable rather than zero or an estimate. Usable attributable records preclude claiming wholly
unavailable enrichment.

Sequence enrichment uses [enrich_timing_sequence.py](../scripts/enrich_timing_sequence.py) after
preparation. Its labeled observed-window totals group already-admitted task responses; they never
relax admission or assert strict phase attribution. Mode notes do not enable the optional per-mode
view. The [processor](analysis-processing.md) owns mapping, reconciliation and compact rendering.

Timing analysis performs no AgentO11y discovery, diagnostics, login, or telemetry queries;
local usage requires no telemetry tenant, context, or credentials. This path does not install
telemetry tools, initiate authentication, or change credentials. This does not affect unrelated
uses of these tools or their standalone utilities' security requirements; required unrelated
prerequisites retain their gates.

## Init Diagnostics

Init validates configuration read-only after the waiting editor opens; no telemetry diagnostics,
transcript discovery, token collection, graph generation, turn logging, or settings writes occur.
Invalid policy blocks identity resolution. Preserve required prerequisite gates and finish or
terminate every task-owned job before returning.

## Authorized Toggle

Only an explicit user choice authorizes persisting settings changes. Reuse existing session
authority; otherwise leave configuration unchanged.

For an authorized settings edit, validate the complete current configuration first; never silently
repair an invalid configuration. If absent, use the exclusive stock materialization and read-back
procedure above. Require a regular file rather than writing through a symlink. To apply the
requested two-view selection, use the resolver's `--apply-two-view-selection` operation: preserve
`Enabled` and every unrelated byte, including the legacy AgentO11y field. Preserve an explicit
`false` for either retained view; add missing retained flags as `true`, and add or set every other
view flag to `false`. This operation never re-enables a user-disabled master or retained view.

```bash
python3 -B "$SKILL_ROOT/scripts/resolve_timing_analysis_config.py" \
  --config "$HOME/.config/agent-task/timing-analysis.md" --apply-two-view-selection
```

Compare the current bytes with the validated input at the write boundary and stop on concurrent
change. Write the validated candidate atomically, then read back and validate the complete file
and exact selected values before treating the edit as applied. Repeating the operation is
idempotent. It does not authorize later automatic migrations or weaken any other gate.
