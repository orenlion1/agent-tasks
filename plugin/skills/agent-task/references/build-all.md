# Build All

For `build-all` use [effective locations](workflow-artifact-naming.md).

- Require initialized `docs/tasks/TASK-{slug}.md` with complete `Initialization Record`
  including `Ticket surface`. Run `spec`, `plan`, `ship` in order.
- Record [mode-boundary events](turn-logging.md#mode-boundaries) only for executed
  children under `build-all`. Never invent intervals.
- Check each local/remote outcome once per run. Apply the
  [visualization gate](visualization-gate.md) before reusing a spec or plan.
  Reuse verified work and resume the first incomplete operation.
- For an orchestration inventory, apply the [parallel ticket orchestration
  reference](parallel-ticket-orchestration.md) before shipping. The parent waits for every child,
  reconciles in inventory order from Jira and remote read-backs, fetches, and recomputes; children
  never write shared plan, inventory, task, or log state.
- Load only the current phase reference. Honor its prompts, gates, stops and verification.
  Invoke `using-agent-skills` separately wherever required.
- Under direct `build-all`, initialize turn-log Jira projection at the first verified child Jira key during
  planning before the next user-visible feedback. The initial projection backfills every eligible
  same-turn feedback and every ordered skill invocation from the start of the same turn, including
  specification and planning. Project only to the active child. Without a verified key/write authority, remain
  file-only with the exact gap; close projections with the observed turn outcome.
- `build-all` reuses shipping's task-wide bake exactly once, at the shipping phase's Batch Closure
  boundary with default-on
  [Timing Analysis Configuration](turn-logging.md#timing-analysis-configuration).
  It never runs, duplicates, or backfills an independent timing analysis.
- A direct `build-all` invocation names `build-all` explicitly as this skill's mode. It grants
  bounded Jira-write and commit, push, and protected-merge authority for the configured task,
  plus release and deployment authority through its configured path and exact-revision live
  verification. Continue without asking for separate authority.
- Explicit limits in the current instruction narrow this grant. It supplies no credentials,
  billing, independent approval, or authority beyond that scope. Never bypass branch protection
  or required checks. It does not authorize a local deployment fallback when the configured
  control plane is unavailable.
- An inferred mode is never a direct invocation; only current-instruction/repository authority applies.
- Stop on scope ambiguity, conflicting state, failed gates, missing credentials/independent approval,
  or unauthorized mutation. Report phases, optional skips, reused outcomes, commits/PRs/merges,
  deployment/live evidence, and exact blockers.
