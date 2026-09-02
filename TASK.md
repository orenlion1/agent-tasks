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

Optional Ticketing fields do not block execution. Do not prompt for missing optional values. Apply only stated defaults; otherwise leave them unset. Do not infer values.

### Jira Project (Mandatory)

Enter project name

### Epic (Mandatory)

Enter a unique Epic name or an existing Epic ticket ID. This workflow breaks the task into incremental tickets; a unique Epic name makes the tickets related to this task easier to identify.

### Blocking Tickets (Optional)

Enter blocking ticket IDs, one per line, or `None`

### Initiative for Epic (Optional)
Entering the Initiative is appreciated.

### Target Quarter (Optional)

Enter Target Quarter only when known; otherwise leave it unset.

### Release (Optional)

Enter release name

## Workflow Steps

1. `[Initialize defect/enhancement task]`

    1.1. Copy `~/dev/agent-tasks/TASK.md` to `docs/tasks/TASK.md`.

    1.2. Complete the copied task file.

    1.3. Prompt: Read and execute [INIT-WORKFLOW.md](~/dev/agent-tasks/INIT-WORKFLOW.md) to create the task checkout and normalize `docs/tasks/TASK.md`.

    1.4. Prompt: `commit and push` every file created or updated for this task so far, including its artifacts under `docs/tasks/`, `docs/specs/`, and `docs/plans/`.

Cue: `build_all`

Prompt: Read and execute [BUILD-ALL-WORKFLOW.md](~/dev/agent-tasks/BUILD-ALL-WORKFLOW.md), using this hydrated task file as its input.

2. `[Create specification]`

    2.1. Prompt (optional): `/clear`

    2.2. Prompt: Read and execute [SPEC-WORKFLOW.md](~/dev/agent-tasks/SPEC-WORKFLOW.md), using `docs/tasks/TASK-{slug}.md` as its invoking hydrated task file.

    2.3. Prompt: `commit and push` every file created or updated for this task so far, including its artifacts under `docs/tasks/`, `docs/specs/`, and `docs/plans/`.

3. `[Create plan and tickets]`

    3.1. Prompt (optional): `/clear`

    3.2. Prompt: Invoke `$agent-skills:using-agent-skills` to route implementation planning. Read the Step 2 specification at `docs/specs/SPEC-{slug}.md` and create `docs/plans/PLAN-{slug}.md` from it. Create or update Jira Epics and tickets per [TICKET-WORKFLOW.md](~/dev/agent-tasks/TICKET-WORKFLOW.md).

    3.3. Prompt: `commit and push` every file created or updated for this task so far, including its artifacts under `docs/tasks/`, `docs/specs/`, and `docs/plans/`.

4. `[Implement plan]`

    4.1. Prompt (optional): `/clear`

    4.2. Prompt: Invoke `$agent-skills:using-agent-skills` to route implementation of the Step 3 plan. Read and implement `docs/plans/PLAN-{slug}.md`; follow [PLAN-WORKFLOW.md](~/dev/agent-tasks/PLAN-WORKFLOW.md) for its task-matched Ticket Inventory.

    4.3. Prompt: `Push, merge PRs, and ship`

5. `[Verify deployment]`
