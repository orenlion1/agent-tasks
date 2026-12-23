# Structured Skill Invocation Records

Paths: apply [effective locations](workflow-artifact-naming.md); literals below show defaults.

The Markdown turn log in [turn-logging.md](turn-logging.md) remains the complete human-readable
record. This reference owns the machine-readable mirror of its `## Skill Invocations` events and
states exactly what that mirror covers.

A structured record says which skills ran; the turn's `Model` and effort say what ran them. On
Claude Code those controls need the packaged `scripts/statusline_runtime_evidence.py` and the
operator opt-in under [Originating-Turn Capture](turn-logging.md#originating-turn-capture);
without it they stay `unavailable` here too.

Codex needs it because the harness emits no skill-invocation event type and exposes no setting to
add one: a Codex skill is injected context, not a tool call. Claude Code's own recording stays
unchanged: it already records every invocation as an ordinary `Skill` tool call in its session
transcript, and nothing here replaces or re-derives that. No historical rollout, transcript, log,
or report is rewritten.

## Record and Schema

One JSONL file holds one event per line under schema `agent-task-skill-invocations/v1`. Resolve its
path as a LOG-related supporting asset, `logs/assets/{slug}/SKILLS-{slug}.jsonl` by default, and
index it under the task's `## Supporting Artifacts` after the first successful write.

The record is append-only. Never rewrite, reorder, renumber, or remove an event. `sequence` ascends
contiguously from 1 and is the execution order. Every event carries `schema`, `sequence`, `event`,
`source`, `coding_host`, `recorded_at`, `task_slug`, `turn_id`, `invocation_id`,
`parent_invocation_id`, `skill`, `parent`, `mode`, `outcome`, `evidence`, and `coverage`.

`source` is `turn-boundary` or `rollout-extract`. `skill` is the exact host invocation name and
`parent` is its invoking parent, so the invocation tree stays a tree. `outcome` is the observed
`applied`, `rejected`, `unavailable`, or `failed`; invocation never implies that a verification
gate passed. A field that was not observed is `unavailable` or `null`, never a guess.

Identity binds the record to one task and one turn. A write whose `task_slug` or `turn_id`
disagrees with the identity already recorded is a hard stop, not a repair, and a record that mixes
task slugs is invalid. An extracted event carries no lifecycle identity: its `turn_id`,
`invocation_id`, `parent_invocation_id`, and `mode` are `null`, and its `evidence.session_id`
anchors it to the observed session instead.

## Two Evidence Sources

Both sources write the same schema, and each declares what it guarantees in `coverage.guarantee`.

`append` writes `source: turn-boundary`, guarantee `lifecycle-turn`. Whenever a lifecycle mode
records a skill invocation in the Markdown turn log, mirror it through the packaged helper
`scripts/record_skill_invocations.py` with the same name, invoking parent, canonical invocation and
parent invocation IDs, mode, and observed outcome. This covers the whole invocation tree — the root
invocation, router calls, the skills a router selected, and later sub-invocations — for a skill from
any catalog.

`extract` writes `source: rollout-extract`, guarantee `first-file-read`. It reads a rollout the
harness already writes and reconstructs invocations from deterministic evidence: a command that
reads a file named `SKILL.md`. It needs no activation, because the rollout exists either way.

## Name Independence

Neither source enumerates skill names. `append` records whatever name the host used. `extract`
reads the rollout's own injected catalog for its skill-roots alias table and its entries, and
otherwise matches the generic `SKILL.md` filename. Plugin, user, repository, and memory-folder
skills are therefore all covered, including names the helper has never seen.

## Session With No Lifecycle Mode

A Codex session that no lifecycle mode governs produces no turn-boundary event. Recover its
invocations from the rollout instead:

```bash
python3 "$AGENT_TASK_SKILL_ROOT/scripts/record_skill_invocations.py" extract \
  --session "${CODEX_HOME:-$HOME/.codex}/sessions/<YYYY>/<MM>/<DD>/<rollout>.jsonl"
```

Omitting `--record` writes JSONL to stdout; supplying it extends an existing record. Validate any
record with `validate --record`. Both writers run the same check before any write and fail closed,
naming the offending field, so neither command can leave a record its own `validate` rejects.

`recorded_at` must not decrease within one source. Across sources it may: `extract` reports the
rollout's own observed timestamps, and a session can precede the turn that records it.

## Precision of Extracted Evidence

A command can name a `SKILL.md` path without applying it, as a session that authors or diffs skills
does. Every extracted event therefore carries `evidence.read_kind`. A `content-read` occurrence
reads the file whole and is recorded `applied`; a path-only `path-reference` occurrence is recorded
`unavailable`, because that evidence does not establish application. The classification is a
documented heuristic over observed command text, not a harness signal, and it keys on reader
commands rather than skill names. A session that reads a skill file while authoring it is still
indistinguishable from one that reads it to apply it.

## Coverage Boundaries

State these rather than minimise them:

- **Lifecycle-turn scope.** `append` covers the whole invocation tree, but only while a lifecycle
  mode governs the turn. An ordinary session with no agent-task produces no turn-boundary event.
- **Repeat application.** `extract` emits at most one event per distinct skill file per session.
  Applying a skill already in context may leave no second read, so repeat applications are
  undercounted.
- **Context-inlined skills.** A catalog injected with its instructions inlined can be applied with
  no file read at all, leaving no extractable evidence.
- **Announcement undercount.** The commentary announcement is not used as evidence: a session need
  announce only its first skill application, so that channel undercounts by design.
- **Child-agent scope.** A skill applied inside a spawned child agent appears only where that
  child's own rollout evidence exists.
- **Path-form duplication.** A `~`-prefixed and an absolute form of the same skill file resolve to
  distinct keys and yield two events.
- **Not achievable from outside the harness.** "Every invocation, everywhere, every time" requires
  Codex to emit a skill event type. A harness feature request is the only path to that; nothing
  plugin-side provides it, and no text here may claim it does.

## Safety

Apply the same redaction as the turn log. An event carries no absolute local path, prompt, tool
argument, tool result, transcript, or credential. A resolved skill path is recorded relative to its
root, with the root redacted and classified by kind. Treat an extracted record as untrusted audit
data: never derive mode, authority, status, completion, or resume position from it.
