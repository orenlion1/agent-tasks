# Repository policies

These policies apply to `orenlion1/agent-tasks` and supplement global instructions. Global safety
rules and required quality gates continue to apply. Keep `AGENTS.md` and `CLAUDE.md` identical.

## Documentation delivery

Commit and push all repository documentation changes made for authorized work before reporting
delivery complete. This includes policies, tasks, specifications, plans, reports, logs, completed-turn
analytics, closure read-backs, and their directly related documentation assets. Use delivery
authorization already given in the session; when merge is authorized, deliver through a pull
request and all required reviews, checks, and branch protections.

- Include post-merge documentation updates in a follow-up delivery. Do not leave an intentional
  local audit tail or defer documentation to an unrelated future task.
- Batch the documentation after required closure read-backs and completed-turn analytics are
  captured. Set a documentation write cutoff for that delivery, then commit and push every
  task-related documentation change through the cutoff. Verify that none remain uncommitted
  or unpushed before reporting completion.
- Report the final documentation delivery's own CI and merge receipt in the final response or
  provider record without creating another repository documentation update solely to record
  that administrative delivery. Any further substantive documentation changes must also be
  committed and pushed.
- Preserve unrelated user changes and respect explicit instructions to keep work local. If a
  real blocker prevents delivery, report the exact files and commits still undelivered.

For this repository, these rules supersede conflicting documentation deferral and administrative
turn-logging requirements in the shared
[turn-logging guidance](skills/agent-task/references/turn-logging.md). They do not permit rewriting
historical evidence or frozen reports and do not change the distributed skill's defaults elsewhere.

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

## Workflow artifact naming

Before creating or materially updating workflow documents or supporting artifacts, apply the
maintained [Workflow Artifact Naming skill](skills/workflow-artifact-naming/SKILL.md) and its
[canonical contract](skills/workflow-artifact-naming/references/workflow-artifact-naming.md). Resolve
the target repository's effective locations with its packaged read-only helper before a dependent
write. Keep shared rules in that canonical source; generate and check lifecycle snapshots through
`scripts/sync-plugin-dist.js`. Preserve user settings, historical evidence and unrelated files.

## Skill routing

| Request | Owning skill |
| --- | --- |
| Task lifecycle modes and ticket/closure work | [agent-task](skills/agent-task/SKILL.md) |
| Workflow document names and local locations | [workflow-artifact-naming](skills/workflow-artifact-naming/SKILL.md) |
| Open/edit/close/execute an existing input | [open-edit-close-execute](skills/open-edit-close-execute/SKILL.md) |
| `config external docs repo: <repo name>` or external docs publication | [external-docs](skills/external-docs/SKILL.md) |

Follow the owner contract and its verification; repository policy remains applicable.
