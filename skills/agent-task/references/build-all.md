# Build All

Use this reference only for `build-all`.

- Require an initialized `docs/tasks/TASK-{slug}.md` with a completed `Initialization Record`,
  including `Ticket surface`, and treat it as the identity anchor.
- Execute `spec`, `plan`, `implement`, and `verify` in order.
- Before each phase, inspect its expected local and remote outcome once per run. Reuse verified
  completed work and resume the first incomplete phase. Do not re-inspect a phase already verified
  in this run.
- Load only the phase reference currently being executed. Apply its prompts, gates, stop
  conditions, and verification requirements without weakening them.
- Invoke the `using-agent-skills` router separately wherever the phase reference requires it.
- When `build-all` reaches implementation, begin its turn-log Jira projection per the implementation
  and ticket contracts. Project ticket-scoped events from that boundary through verification, not
  the earlier specification or planning events, and close each corresponding ticket projection
  with the observed turn outcome.
- Do not recreate, recommit, repush, remerge, redeploy, or duplicate a verified outcome.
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
