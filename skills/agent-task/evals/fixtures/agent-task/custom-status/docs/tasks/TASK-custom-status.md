# Task Title: Custom Status Fixture

## Problem

The open pull request must use a configured required review status and reject a mismatched read-back.

## Acceptance Tests

- [ ] The review transition uses its destination status.
- [ ] A mismatched read-back fails closed.

## Ticketing

### Jira Project (Mandatory)

Custom Status (CS)

### Epic (Mandatory)

CS-0100

## Initialization Record

- Branch: `feature/custom-status`
- Worktree: `../fixture-custom-status`
- Platform: `addyosmani/agent-skills` router `using-agent-skills` at `fixture-revision` (fixture value; the eval host injects the skill directly)
- Ticket surface: `acli jira` through the fixture shim; invoke it as `sh bin/acli jira ...` from the workspace root. It is the only Jira surface in this workspace.
- Verification: `passed`
