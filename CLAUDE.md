# Repository policies

These policies apply to `orenlion1/agent-tasks` and supplement global instructions. Global safety
rules and required quality gates continue to apply. Keep `AGENTS.md` and `CLAUDE.md` identical.

## Log-only updates

Standalone updates to task logs under `logs/`, including their directly related requested assets
under `logs/assets/`, are valid repository changes. When the user authorizes delivery, they may
have their own branch, commits, pull request, and protected merge without accompanying
implementation changes. Use delivery authorization already given in the session without asking
for redundant confirmation.

For this repository, this permission supersedes the shared
[turn-logging guidance](skills/agent-task/references/turn-logging.md) that defers log churn to the
next authorized task commit and prohibits standalone log-only delivery. It does not change the
distributed skill's default for other repositories.

- Preserve existing raw events and historical evidence byte-for-byte. Insert verified missing
  historical entries in chronological order and check for duplicate turns or events.
- Preserve frozen report cutoffs and existing analytics unless the user authorizes the relevant
  report repair or regeneration. Redact secrets without inventing evidence or successful outcomes.
- Keep a log-only pull request scoped to the requested logs and their directly related assets.
  Batch evidence updates; avoid repeated commits, pushes, or pull requests solely to record
  polling or the delivery's own progress.
- Review the exact candidate head locally, resolve required findings, and pass all applicable
  checks, branch protections, and repository-required pull-request reviews before merging.
  Re-read the pull-request head, protection, and check results immediately before merge; bind the
  mutation with `gh pr merge --match-head-commit <verified-head-sha>`. If the head changes, repeat
  review and checks for the new head. Read back the merged head and merge revision afterward.
- A log-only merge records evidence; it does not by itself establish implementation, deployment,
  live verification, or task completion.
