# Build All

Use this reference only for `build-all`.

- Require an initialized `docs/tasks/TASK-{slug}.md` with a completed `Initialization Record` and
  treat it as the identity anchor.
- Execute `spec`, `plan`, `implement`, and `verify` in order.
- Before each phase, inspect its expected local and remote outcome once per run. Reuse verified
  completed work and resume the first incomplete phase. Do not re-inspect a phase already verified
  in this run.
- Load only the phase reference currently being executed. Apply its prompts, gates, stop
  conditions, and verification requirements without weakening them.
- Invoke the `using-agent-skills` router separately wherever the phase reference requires it.
- Do not recreate, recommit, repush, remerge, redeploy, or duplicate a verified outcome.
- Continue without intermediate confirmation only for actions authorized by the current user
  instruction and repository policy. `build-all` never carries the direct `implement` grant: when
  the instruction does not name commit, push, merge, or Jira-write authority, stop at the first
  operation that needs it and report the exact authority missing.
- Release and deployment authority must be explicit in the current instruction. `ship` is an
  accepted explicit form of release and deployment authority; it authorizes only the repository's
  configured release and deployment path and does not bypass any gate or protection.
- Stop on a material scope decision, conflicting existing state, protection or check failure,
  missing credentials, missing independent approval, or unauthorized external mutation.
- Report completed phases, skipped optional work, reused outcomes, commits, PRs, merges,
  deployments, live evidence, and the exact blocker for any incomplete phase.
