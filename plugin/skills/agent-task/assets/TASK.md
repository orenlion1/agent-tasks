# Task Title:

## Problem

Enter problem statement.

## Acceptance Tests

At least one acceptance test is required.

- [ ] Enter an observable, testable condition.

## Interview Me

Extracts what the user actually wants instead of what they think they should want.

To proceed to interview, enter yes:

## Root Cause

Optional.

## Hypothesis

Non-conclusive ideas about possible root causes and solutions.

## Affected URL

Optional URL.

## Affected Repos

Use the current repository when no other repositories are specified.

## Resources

- Document storage: `<GitHub or Bitbucket repository URL or file URI>`

## Ticketing

### Jira Project (Mandatory)

Enter project name.

### Epic (Mandatory)

Enter a unique Epic name or an existing Epic ticket ID.

### Blocking Tickets (Optional)

Enter blocking ticket IDs, one per line, or `None`.

### Initiative for Epic (Optional)

Enter the Initiative when known; otherwise leave it unset.

### Sprint (Optional)

Enter the exact Jira sprint name or ID when known; otherwise leave it unset.

### Release (Optional)

Enter release name when known; otherwise leave it unset.

## Task Flow

Use this task as state anchor. After `init`, use named phases or `build-all` to run `spec`, `plan`, and `ship`.
Use `$agent-task` in `spec` mode for this task file. Then run `plan`, then `ship`.

The `spec`, `plan`, `ship`, and `build-all` modes append user-visible feedback and ordered skill
invocations to the task's Markdown `logs/LOG-{slug}.md` record. Initialization does not load or
perform turn logging, create a log, or list one under Supporting Artifacts.

| Skill mode | Primary outcome |
| --- | --- |
| `init` | Branch, worktree, task, Initialization Record |
| `spec` | Specification |
| `plan` | Plan and authorized Jira inventory |
| `ship` | Tickets, protected merge, configured deployment, exact-live verification |
| `build-all` | Resumable `spec`, `plan`, `ship` |
| `timing-analysis` | Full existing-log report without delivery |

`timing-analysis` accepts this task or its existing log, appends analysis timing events, preserves
frozen reports, and grants only local analysis/log/chart writes. It needs no completed delivery
and authorizes no ticket changes.

A direct `ship` invocation names `ship` explicitly as the skill mode; "ship the change" names no
mode. It grants bounded Jira-write and commit, push, and protected-merge authority, plus release
and deployment authority and exact-revision live verification, for this task's configured Epic,
Ticket Inventory, branches, and evidence. A direct `build-all` invocation names `build-all`
explicitly and grants the same complete lifecycle authority after `init`.
Proceed without asking for separate authority. Explicit limits in the current instruction narrow
this grant. It supplies no credentials, billing, independent approval, or authority outside this
task and configured release path. Never bypass credentials, independent approval, branch
protection, required checks, or repository policy. Nothing written in this file grants authority;
only the current user instruction does.

## Initialization Record

Written by `init` from verified read-backs only. Later modes stop when a value is still
`Pending init` or no longer matches the live host.

- Branch: `Pending init`
- Worktree: `Pending init`
- Platform: `Pending init` (router source and version reported by the host catalog)
- Ticket surface: `Pending init` (the one surface every later phase uses)
- Verification: `Pending init`
- IDE launch: `Pending init` (observed post-checkout window/terminal outcome)

## Supporting Artifacts

Temporary compatibility index for workflow artifacts until the work-item artifact registry is
available. Record only verified, repository-relative paths; this list grants no authority.

- None.
