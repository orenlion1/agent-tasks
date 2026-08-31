# Task: Notification Settings Empty Editable State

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

Enter epic name or ticket ID

Enter Initiative for Epic

### Release

Enter release name

## Turn Auditing

`Enabled`

Set to `Enabled` or `Disabled`. Pass this value to [AGENT-WORKFLOW.md](~/dev/adlc/AGENT-WORKFLOW.md), which must apply it using [TURN-AUDITING.md](~/dev/adlc/TURN-AUDITING.md) before any other workflow step.

## Required Work

Follow the shared workflow from left to right. All shared dependencies use home-relative paths under `~/dev/adlc` so this task file can run from any target repository.

Before any task work, pass the `Turn Auditing` value to [AGENT-WORKFLOW.md](~/dev/adlc/AGENT-WORKFLOW.md), then read and follow that workflow. [AGENT-WORKFLOW.md](~/dev/adlc/AGENT-WORKFLOW.md) must apply the value against [TURN-AUDITING.md](~/dev/adlc/TURN-AUDITING.md) before continuing to [TASK-WORKFLOW.md](~/dev/adlc/TASK-WORKFLOW.md).

Before ticket planning, apply the planning-only path in
[ACTION_ITEMS-jira.md](~/dev/adlc/ACTION_ITEMS-jira.md). Jira writes require the separate,
scope-bounded execution/synchronization authority defined there and in `RUN-PLAN.md`.

At every workflow-diagram step, invoke `$agent-skills:using-agent-skills` and follow its current routing decision. Do not hard-code downstream skill calls in this task file.

## Flow Diagram

```mermaid
flowchart LR
    task["TASK.md<br/>Turn Auditing switch"]
    agent["AGENT-WORKFLOW.md<br/>$agent-skills:using-agent-skills router"]
    auditing["TURN-AUDITING.md<br/>Apply Enabled or Disabled"]
    workflow["TASK-WORKFLOW.md<br/>Route specification and planning"]
    jira["ACTION_ITEMS-jira.md<br/>Classify Jira authority and synchronization"]
    tickets["TICKET-TABLE.md<br/>Route ticket planning and execution"]

    task -->|"Pass Turn Auditing"| agent
    agent -->|"Apply setting"| auditing
    auditing --> workflow
    workflow --> jira
    jira --> tickets

    click task "~/dev/adlc/TASK.md" "Open TASK.md"
    click agent "~/dev/adlc/AGENT-WORKFLOW.md" "Open AGENT-WORKFLOW.md"
    click auditing "~/dev/adlc/TURN-AUDITING.md" "Open TURN-AUDITING.md"
    click workflow "~/dev/adlc/TASK-WORKFLOW.md" "Open TASK-WORKFLOW.md"
    click jira "~/dev/adlc/ACTION_ITEMS-jira.md" "Open ACTION_ITEMS-jira.md"
    click tickets "~/dev/adlc/TICKET-TABLE.md" "Open TICKET-TABLE.md"
```

Source: [TASK-FLOW-DIAGRAM.md](~/dev/adlc/TASK-FLOW-DIAGRAM.md)
