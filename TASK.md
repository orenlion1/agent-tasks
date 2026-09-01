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

### Jira Project (Mandatory)

Enter project name

### Epic (Mandatory)

Enter a unique Epic name or an existing Epic ticket ID. This workflow breaks the task into incremental tickets; a unique Epic name makes the tickets related to this task easier to identify.

### Blocking Tickets (Optional)

Enter blocking ticket IDs, one per line, or `None`

### Initiative for Epic (Optional)
Entering the Initiative is appreciated.

### Target Quarter (Optional)

Default is current quarter, e.g. 26Q3, enter target quarter if known

### Release (Optional)

Enter release name

## Workflow Steps

1. `[Initialize defect/enhancement task]`

    1.1. Copy `~/dev/adlc/TASK.md` to `docs/task/TASK.md`.

    1.2. Complete the copied task file.

    1.3. Treat this as mechanical template normalization. Limit analysis to the copied task file's `# Task Title` and mandatory `Ticketing.Epic` values plus [TICKET-TABLE.md](~/dev/adlc/TICKET-TABLE.md) filename normalization rules; do not inspect application code, create an ADR, specification, or plan, or invoke the production-code lifecycle. Perform only repository checks required by higher-priority policy. Globally replace every `{epic-or-ticket-id}` and `{slug}` placeholder in the copied task file's contents. Derive `{epic-or-ticket-id}` from `Ticketing.Epic` and `{slug}` from `# Task Title`; normalize both per [TICKET-TABLE.md](~/dev/adlc/TICKET-TABLE.md). Rename `docs/task/TASK.md` to `docs/task/TASK-{epic-or-ticket-id}-{slug}.md` using the resolved values. Verify neither placeholder remains in the renamed file's path or contents. Report only the resolved task path and verification result unless required metadata is missing or conflicts.

    1.4. Prompt: `commit and push`

2. `[Create specification]`

    2.1. Prompt (optional): `/clear`

    2.2. Prompt: Create `docs/specs/SPEC-{epic-or-ticket-id}-{slug}.md` as a requirements seed from `docs/task/TASK-{epic-or-ticket-id}-{slug}.md`; derive `{epic-or-ticket-id}` from its mandatory `Ticketing.Epic` value. Copy only the exact, unchanged block from `## Problem` through `### Release (Optional)`, including the Release heading and value. Do not analyze, rewrite, or add an H1 or specification content; Step 2.3 prepends the specification.

    2.3. Prompt: Invoke `$agent-skills:using-agent-skills` to route specification creation from the requirements already copied into the file. Prepend the generated specification to that file, preserving the copied requirements unchanged at the end for reference.

    2.4. Prompt: `commit and push`

3. `[Create plan and tickets]`

    3.1. Prompt (optional): `/clear`

    3.2. Prompt: Invoke `$agent-skills:using-agent-skills` to route implementation planning. Read the Step 2 specification at `docs/specs/SPEC-{epic-or-ticket-id}-{slug}.md` and create `docs/plans/PLAN-{epic-or-ticket-id}-{slug}.md` from it; derive `{epic-or-ticket-id}` from the specification's mandatory `Ticketing.Epic` value. Create or update Jira Epics and tickets per [TICKET-TABLE.md](~/dev/adlc/TICKET-TABLE.md).

    3.3. Prompt: `commit and push`

4. `[Implement plan]`

    4.1. Prompt (optional): `/clear`

    4.2. Prompt: Invoke `$agent-skills:using-agent-skills` to route implementation of the Step 3 plan. Read and implement `docs/plans/PLAN-{epic-or-ticket-id}-{slug}.md`; follow [RUN-PLAN.md](~/dev/adlc/RUN-PLAN.md) for its identity-matched Ticket Inventory.

    4.3. Prompt: `Push, merge PRs, and ship`

5. `[Verify deployment]`
