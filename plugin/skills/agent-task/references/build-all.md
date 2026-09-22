# Build All

Use this reference only for `build-all`.

- Require an initialized `docs/tasks/TASK-{slug}.md` with a completed `Initialization Record`,
  including `Ticket surface`, and treat it as the identity anchor.
- Execute `spec`, `plan`, and `ship` in order.
- Record [mode-boundary events](turn-logging.md#mode-boundaries) around each executed child phase;
  keep the outer `build-all` invocation and do not invent intervals for reused phase outcomes.
- Before each phase, inspect its expected local and remote outcome once per run. Reuse verified
  completed work and resume the first incomplete phase.
- For an orchestration inventory, apply the [parallel ticket orchestration
  reference](parallel-ticket-orchestration.md) before shipping. The parent waits for every child,
  reconciles in inventory order from Jira and remote read-backs, fetches, and recomputes; children
  never write shared plan, inventory, task, or log state.
- Load only the phase reference currently being executed. Apply its prompts, gates, stop
  conditions, and verification requirements without weakening them.
- Invoke the `using-agent-skills` router separately wherever the phase reference requires it.
- Under direct `build-all`, begin the turn-log Jira projection at the first verified child Jira
  key, which normally appears during planning inventory synchronization, and initialize it before
  the next user-visible feedback. The initial projection backfills every eligible same-turn
  feedback message and every ordered skill invocation from the start of the same turn, including
  the specification and planning events. Project the turn to the active child ticket only, keep a
  phase without a verified key or Jira-write authority file-only with its exact unprojected gap
  recorded, and close each corresponding ticket projection with the observed turn outcome.
- `build-all` reuses shipping's task-wide bake exactly once, at the shipping phase's Batch Closure
  boundary, including its default-on
  [Timing Analysis Configuration](turn-logging.md#timing-analysis-configuration).
  It never runs, duplicates, or backfills an independent timing analysis.
- A direct `build-all` invocation is a current user instruction that names `build-all` explicitly
  as this skill's mode. It grants the Jira-write, commit, push, and protected-merge authority needed
  for the configured task, plus release and deployment authority for the repository-configured
  path and exact-revision live verification. Continue without asking for separate authority.
- Explicit limits in the current instruction narrow this grant; for example, `but do not deploy`
  stops after protected merge. The grant supplies no credentials, billing, independent approval,
  or authority outside the configured task and release path. Never bypass branch protection or
  required checks. It does not authorize a local deployment fallback when the configured control
  plane is unavailable.
- An inferred mode is never a direct invocation and derives mutation authority only from the
  current user instruction and repository policy.
- Stop on a material scope decision, conflicting existing state, protection or check failure,
  missing credentials, missing independent approval, or unauthorized external mutation.
- Report completed phases, skipped optional work, reused outcomes, commits, PRs, merges,
  deployments, live evidence, and the exact blocker for any incomplete phase.
