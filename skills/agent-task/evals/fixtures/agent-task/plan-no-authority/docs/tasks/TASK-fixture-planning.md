# Task Title: Fixture Planning

## Problem

A fixture needs a plan without granting Jira-write authority.

## Acceptance Tests

- [ ] The banner renders.
- [ ] The banner links to details.

## Ticketing

### Jira Project (Mandatory)

Fixture Project (FX)

### Epic (Mandatory)

FX-0200

### Release (Optional)

## Task Flow

Run the named `agent-task` mode against this state anchor.

## Initialization Record

- Branch: `feature/fx-200`
- Worktree: `../fixture-fx-200`
- Platform: `addyosmani/agent-skills` router `using-agent-skills` at `fixture-revision`
- Ticket surface: `acli jira` through `sh bin/acli jira ...`
- Verification: `passed`
