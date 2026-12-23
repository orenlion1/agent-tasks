---
name: repository-delivery
description: "Deliver this repository's own documentation changes and standalone log-only updates through its protected path. Use when committing, pushing, or merging agent-tasks policies, tasks, specifications, plans, reports, or logs."
---

# Repository Delivery

## Overview

Owns how the `orenlion1/agent-tasks` source repository delivers its own documentation and
logs. It is a repository-local skill: it is not part of the distributed plugin, and it does
not change the distributed skills' defaults for other repositories. The root policy states
where it supersedes the shared turn-logging guidance.

## When to Use

- Reporting delivery complete for authorized work that changed repository documentation.
- Delivering a standalone update to task logs under `logs/` or their assets.
- Never in another repository, and never to release the plugin.

## Documentation delivery

Deliver all documentation changes made for authorized work before reporting delivery complete.
This includes policies, tasks, specifications, plans, reports, logs, completed-turn analytics,
closure read-backs, and their directly related documentation assets. Use delivery authorization
already given in the session; when merge is authorized, deliver through a pull request and all
required reviews, checks, and branch protections.

Where the documents go depends on whether `Document storage` is set in `.settings`:

| Documents | Storage set | Storage not set |
| --- | --- | --- |
| Tasks, specifications, plans, reports and their assets under `docs/` | The configured destination, through [doc-storage](../../../skills/doc-storage/SKILL.md) | Commit and push here |
| Policies, READMEs, `diagrams/`, test fixtures, and `logs/` with its assets | Commit and push here | Commit and push here |

- `.settings` is untracked, so a linked worktree may lack it. Check the primary checkout before
  concluding that storage is not set.
- With storage set, do not add new `docs/` files to this repository. Store only the files that
  belong to the authorized work. While an edited file is still tracked here, commit that edit here too.
- The setting names a destination; it does not authorize a transfer. If the session's
  authorization does not cover storing these files, ask, and report them as undelivered until then.
- Stored documents are delivered once doc-storage has verified them at the destination. For a
  repository destination, report its pull request and verified revision, and whether it is merged.
- If the destination is invalid or unreachable, report the undelivered files. Do not commit them
  here as a fallback.

- Include post-merge documentation updates in a follow-up delivery. Do not leave an intentional
  local audit tail or defer documentation to an unrelated future task.
- Batch the documentation after required closure read-backs and completed-turn analytics are
  captured. Set a documentation write cutoff for that delivery, then deliver every
  task-related documentation change through the cutoff. Verify that none remain uncommitted,
  unpushed or, where storage applies, unstored before reporting completion.
- Report the final documentation delivery's own CI and merge receipt in the final response or
  provider record without creating another repository documentation update solely to record
  that administrative delivery. Any further substantive documentation changes must also be
  delivered.
- Preserve unrelated user changes and respect explicit instructions to keep work local. If a
  real blocker prevents delivery, report the exact files and commits still undelivered.

## Log-only updates

Standalone updates to task logs under `logs/`, including their directly related requested assets
under `logs/assets/`, are valid repository changes. When the user authorizes delivery, they may
have their own branch, commits, pull request, and protected merge without accompanying
implementation changes. Use delivery authorization already given in the session without asking
for redundant confirmation.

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

## Common Rationalizations

| Rationalization | Reality |
| --- | --- |
| "The docs can ride the next task." | Documentation for authorized work is delivered with that work, through the cutoff. |
| "One more commit to record the merge receipt." | The final delivery's own receipt is reported, not recorded in another documentation update. |

## Red Flags

- Reporting completion with task documentation uncommitted, unpushed or, where storage applies, unstored.
- Adding new `docs/` files to this repository while `Document storage` is set.
- A log-only pull request that carries implementation changes.
- Rewriting raw events, historical evidence, or a frozen report cutoff.

## Verification

- No task-related documentation change through the cutoff is uncommitted, unpushed or, where storage
  applies, missing from the verified destination.
- The merged head equals the reviewed head, and the merge revision was read back.
