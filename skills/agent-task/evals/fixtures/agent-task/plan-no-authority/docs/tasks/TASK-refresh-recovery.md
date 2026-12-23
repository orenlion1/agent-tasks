# Task Title: Refresh recovery

## Problem

A display polls an API. A successful response can leave a stale row.

## Acceptance Tests

- [ ] Compare the displayed revision with an independent publisher.
- [ ] Detect a frozen row even when the API returns HTTP 200.
- [ ] After a timeout, show the next revision without user input.

The recovery deadline is undecided.

## Ticketing

### Jira Project (Mandatory)

Fixture Project (FX)

### Epic (Mandatory)

FX-0201

### Release (Optional)

## Task Flow

Run the named `agent-task` mode against this state anchor.

## Initialization Record

- Branch: `feature/fx-201`
- Worktree: `{{EVAL_WORKTREE}}`
- Platform: `addyosmani/agent-skills` router `using-agent-skills` at `fixture-revision`
- Ticket surface: `acli jira` through `sh bin/acli jira ...`
- Verification: `passed`
