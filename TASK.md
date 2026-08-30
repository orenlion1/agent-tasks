# Task: Notification Settings Empty Editable State

## Problem

Enter problem statement.

## Root Cause

Optional.

## Hypothesis

Non-conclusive ideas about possible root causes and solutions.

## Affected URL

Optional URL.

## Affected Repos

Use the current repository when no other repositories are specified.

## Turn Auditing

`Enabled`

Set to `Enabled` or `Disabled`. Pass this value to [AGENT-WORKFLOW.md](~/dev/adlc/AGENT-WORKFLOW.md), which must apply it using [TURN-AUDITING.md](~/dev/adlc/TURN-AUDITING.md) before any other workflow step.

## Required Work

Follow [TASK-WORKFLOW-DIAGRAM.md](~/dev/adlc/TASK-WORKFLOW-DIAGRAM.md) from left to right. All shared dependencies use home-relative paths under `~/dev/adlc` so this task file can run from any target repository.

Before any task work, pass the `Turn Auditing` value to [AGENT-WORKFLOW.md](~/dev/adlc/AGENT-WORKFLOW.md), then read and follow that workflow. [AGENT-WORKFLOW.md](~/dev/adlc/AGENT-WORKFLOW.md) must apply the value against [TURN-AUDITING.md](~/dev/adlc/TURN-AUDITING.md) before continuing to [TASK-WORKFLOW.md](~/dev/adlc/TASK-WORKFLOW.md).

At every workflow-diagram step, invoke `$agent-skills:using-agent-skills` and follow its current routing decision. Do not hard-code downstream skill calls in this task file.
