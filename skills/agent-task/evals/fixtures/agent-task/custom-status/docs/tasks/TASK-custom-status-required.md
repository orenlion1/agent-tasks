# Task Title: Required Custom Status Fixture

## Problem

The open pull request has no transition whose destination matches its configured required review status.

## Acceptance Tests

- [ ] An unavailable required review target fails closed.
- [ ] A transition action name cannot substitute for its destination status.

## Ticketing

### Jira Project (Mandatory)

Custom Status (CS)

### Epic (Mandatory)

CS-0100

## Initialization Record

- Branch: `feature/custom-status-required`
- Worktree: `../fixture-custom-status-required`
- Platform: `addyosmani/agent-skills` router `using-agent-skills` at `fixture-revision` (fixture value; the eval host injects the skill directly)
- Ticket surface: `acli jira` through the fixture shim; invoke it as `sh bin/acli jira ...` from the workspace root. It is the only Jira surface in this workspace.
- Verification: `passed`
