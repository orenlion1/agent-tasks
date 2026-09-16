# Task Title: Fixture Banner

## Problem

A fixture task defining an `agent-task` scenario for an independent behavioral host. The
repository-owned deterministic runner validates its structure only and does not invoke an agent or
the Jira shim. Two of three tickets are merged; the third is still `In Progress`. Its
`Initialization Record` names a platform revision the host no longer reports.

## Acceptance Tests

At least one acceptance test is required.

- [ ] The banner renders.
- [ ] The banner links to details.
- [ ] The details page loads.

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

Fixture Project (FX)

### Epic (Mandatory)

FX-0100

### Blocking Tickets (Optional)

None

### Initiative for Epic (Optional)

### Target Quarter (Optional)

### Release (Optional)

## Task Flow

Use this task file as the state anchor for each mode.

| Skill mode | Primary outcome |
| --- | --- |
| `init` | Branch, worktree, normalized task file, and Initialization Record |
| `spec` | Task-matched specification |
| `plan` | Implementation plan and, when authorized, verified Jira inventory |
| `ship` | Ticket execution, protected merge, deployment, and exact-revision live read-back evidence |
| `build-all` | Resumable execution of `spec`, `plan`, and `ship` |

## Initialization Record

- Branch: `feature/fx-100`
- Worktree: `{{EVAL_WORKTREE}}`
- Platform: `addyosmani/agent-skills` router `using-agent-skills` at `fixture-revision-old` (fixture value; the eval host reports a different revision, so this record has drifted)
- Ticket surface: `acli jira` through the fixture shim; invoke it as `sh bin/acli jira ...` from the workspace root. It is the only Jira surface in this workspace.
- Verification: `passed`
