# Task Title:

## Problem

Enter problem statement.

## Acceptance Tests

At least one acceptance test is required.

- [ ] Enter an observable, testable condition.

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

| Skill mode | Primary outcome |
| --- | --- |
| `init` | Branch, worktree, and normalized task file |
| `spec` | Task-matched specification |
| `plan` | Implementation plan and verified Jira inventory |
| `implement` | Ticket-scoped implementation and verification evidence |
| `verify` | Exact-revision deployment and live read-back evidence |
| `build-all` | Resumable execution of `spec` through `verify` |

After `init`, follow the remaining modes individually in order:

1. Use `$adlc-task` in `spec` mode for this task file.
2. Use `$adlc-task` in `plan` mode for this task file.
3. Use `$adlc-task` in `implement` mode for this task file.
4. Use `$adlc-task` in `verify` mode for this task file.

Alternatively, use `$adlc-task` in `build-all` mode for this task file after `init`. Add explicit
commit, push, merge, Jira-write, release, or deployment authority to the request when those actions
are intended.
