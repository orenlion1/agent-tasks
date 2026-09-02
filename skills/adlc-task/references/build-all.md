# Build All

Use this reference only for `build-all`.

- Require an initialized `docs/tasks/TASK-{slug}.md` and treat it as the identity anchor.
- Execute `spec`, `plan`, `implement`, and `verify` in order.
- Before each phase, inspect its expected local and remote outcome. Reuse verified completed work
  and resume the first incomplete phase.
- Load only the phase reference currently being executed. Apply its prompts, gates, stop
  conditions, and verification requirements without weakening them.
- Invoke `$agent-skills:using-agent-skills` separately wherever the phase reference requires it.
- Do not recreate, recommit, repush, remerge, redeploy, or duplicate a verified outcome.
- Continue without intermediate confirmation only for actions authorized by the current user
  instruction and repository policy.
- Stop on a material scope decision, conflicting existing state, protection or check failure,
  missing credentials, missing independent approval, or unauthorized external mutation.
- Report completed phases, skipped optional work, reused outcomes, commits, PRs, merges,
  deployments, live evidence, and the exact blocker for any incomplete phase.
