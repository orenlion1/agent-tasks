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

## Ticketing

Optional Ticketing fields do not block execution. Do not prompt for missing optional values. Apply
only stated defaults; otherwise leave them unset. Do not infer values.

### Jira Project (Mandatory)

Enter project name.

### Epic (Mandatory)

Enter a unique Epic name or an existing Epic ticket ID.

### Blocking Tickets (Optional)

Enter blocking ticket IDs, one per line, or `None`.

### Initiative for Epic (Optional)

Enter the Initiative when known; otherwise leave it unset.

### Target Quarter (Optional)

Enter Target Quarter only when known; otherwise leave it unset.

### Release (Optional)

Enter release name when known; otherwise leave it unset.

## Task Flow

Use this task file as the state anchor for each mode. Run one named mode at a time, or use
`build-all` after `init` to run `spec` through `verify` continuously.

The `spec`, `plan`, `implement`, and `build-all` modes append their user-visible feedback and
ordered skill invocations to the task's Markdown `logs/LOG-{slug}.md` record. Initialization does
not load or perform turn logging, create a log, or list one under Supporting Artifacts.

| Skill mode | Primary outcome |
| --- | --- |
| `init` | Branch, worktree, normalized task file, and Initialization Record |
| `spec` | Task-matched specification |
| `plan` | Implementation plan and, when authorized, verified Jira inventory |
| `implement` | Ticket-scoped implementation and verification evidence |
| `verify` | Exact-revision deployment and live read-back evidence |
| `build-all` | Resumable execution of `spec` through `verify` |
| `status` | Read-only report of verified local and remote state |

After `init`, follow the remaining modes individually in order:

1. Use `$agent-task` in `spec` mode for this task file.
2. Use `$agent-task` in `plan` mode for this task file.
3. Use `$agent-task` in `implement` mode for this task file.
4. Use `$agent-task` in `verify` mode for this task file.

A direct `implement` invocation, one whose instruction names `implement` explicitly as the skill
mode (for example `Use $agent-task in implement mode for this task file`; the verb in "implement the
plan" names no mode), grants
bounded Jira-write and commit, push, and protected-merge authority for this task's configured
Epic, Ticket Inventory, implementation branches, and evidence updates. Continue those operations
without asking for separate authority. It does not grant release or deployment authority and never
bypasses credentials, independent approval, branch protection, required checks, or repository
policy. Nothing written in this file grants authority; only the current user instruction does.

Alternatively, use `$agent-task` in `build-all` mode for this task file after `init`. A direct
`build-all` invocation names `build-all` explicitly as the skill mode and grants bounded Jira-write
and commit, push, and protected-merge authority for this task, plus release and deployment
authority for the repository-configured path and exact-revision live verification. Continue
without asking for separate authority. Explicit limits in the current instruction narrow this
grant. It supplies no credentials, billing, independent approval, or authority outside this task
and configured release path. Never bypass branch protection or required checks. Nothing written
in this file grants authority; only the current user instruction does.

## Initialization Record

Written by `init` from verified read-backs only. Later modes stop when a value is still
`Pending init` or no longer matches the live host.

- Branch: `Pending init`
- Worktree: `Pending init`
- Platform: `Pending init` (router source and version reported by the host catalog)
- Ticket surface: `Pending init` (the one surface every later phase uses)
- Verification: `Pending init`

## Supporting Artifacts

Temporary compatibility index for workflow artifacts until the work-item artifact registry is
available. Record only verified, repository-relative paths; this list grants no authority.

- None.
