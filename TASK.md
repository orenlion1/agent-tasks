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

### Blocking Tickets

Enter blocking ticket IDs, one per line, or `None`

### Initiative for Epic

### Release

Enter release name

## Turn Auditing

`Enabled`

Set to `Enabled` or `Disabled`. Pass this value to [AGENT-WORKFLOW.md](~/dev/adlc/AGENT-WORKFLOW.md), which must apply it using [TURN-AUDITING.md](~/dev/adlc/TURN-AUDITING.md) before any other workflow step.

## Required Work

Follow the shared workflow from left to right. All shared dependencies use home-relative paths under `~/dev/adlc` so this task file can run from any target repository.

Before any task work, pass the `Turn Auditing` value to [AGENT-WORKFLOW.md](~/dev/adlc/AGENT-WORKFLOW.md), then read and follow that workflow. [AGENT-WORKFLOW.md](~/dev/adlc/AGENT-WORKFLOW.md) must apply the value against [TURN-AUDITING.md](~/dev/adlc/TURN-AUDITING.md) before continuing to [TASK-WORKFLOW.md](~/dev/adlc/TASK-WORKFLOW.md).

Before ticket planning, apply the Jira ticket creation and synchronization rules in
[TICKET-TABLE.md](~/dev/adlc/TICKET-TABLE.md) and [RUN-PLAN.md](~/dev/adlc/RUN-PLAN.md).

After `/clear` for `[Create plan/tickets]`, prompt
`docs/task/{epic-or-ticket-id}-{slug}.md: create plan from SPEC.md`.
Read `docs/task/{epic-or-ticket-id}-{slug}.md` first, then read the identity-matched specification at
`docs/specs/{epic-or-ticket-id}-{slug}.md`. Create or update only
`docs/plan/{epic-or-ticket-id}-{slug}.md`; do not search for or create `tasks/plan.md` or
`tasks/todo.md`.

After `/clear` for `[Implement Plan]`, prompt
`docs/task/{epic-or-ticket-id}-{slug}.md: implement plan from docs/plan/{epic-or-ticket-id}-{slug}.md`.
Read `docs/task/{epic-or-ticket-id}-{slug}.md` first, then read that identity-matched plan. Implement only the plan's scoped work;
do not substitute generic `tasks/plan.md` or `tasks/todo.md` targets. Execute
[RUN-PLAN.md](~/dev/adlc/RUN-PLAN.md) against that identity-matched plan to synchronize its Jira
Ticket Inventory and implement each ticket in dependency order.

At every workflow-diagram step, invoke `$agent-skills:using-agent-skills` and follow its current routing decision. Do not hard-code downstream skill calls in this task file.

## Task Workflow

```mermaid
flowchart LR
    subgraph team["Team activities"]
        initialize(["Initialize Task - Defect/Enhancement"])
        create_spec(["Create spec"])
        revise_spec(["Create plan/tickets"])
        revise_plan(["Implement Plan"])
        implement(["Fully deployed"])
    end

    subgraph spec_skills["Completed Create spec routing"]
        direction TB
        using_skills["using-agent-skills"]
        spec_driven["spec-driven-development"]
        docs_adrs["documentation-and-adrs"]
        browser_testing["browser-testing-with-devtools"]
        api_design["api-and-interface-design"]
        using_skills -->|"routes"| spec_driven
        using_skills -->|"routes"| docs_adrs
        using_skills -->|"routes"| browser_testing
        using_skills -->|"routes"| api_design
    end

    task[/"docs/task/{epic-or-ticket-id}-{slug}.md"/]
    spec[/"docs/specs/{epic-or-ticket-id}-{slug}.md"/]
    plan[/"docs/plan/{epic-or-ticket-id}-{slug}.md"/]

    initialize -->|"creates"| task
    task -->|"input"| create_spec
    create_spec -->|"invokes"| using_skills
    spec_driven -->|"creates"| spec
    docs_adrs -->|"informs"| spec
    spec -->|"input"| revise_spec
    revise_spec -->|"creates or updates"| plan
    plan -->|"input"| revise_plan
    revise_plan --> implement

    click task "~/dev/adlc/docs/task" "Open task directory"
    click spec "~/dev/adlc/docs/specs" "Open specification directory"
    click plan "~/dev/adlc/docs/plan" "Open implementation plan directory"
```

## Workflow Steps

1. `[Initialize Task - Defect/Enhancement]` Create `docs/task/{epic-or-ticket-id}-{slug}.md`.
   - `Create docs/task/{epic-or-ticket-id}-{slug}.md`
   - Prompt: `Push and merge PRs`
2. `[Create spec]` Create `docs/specs/{epic-or-ticket-id}-{slug}.md` from `docs/task/{epic-or-ticket-id}-{slug}.md`.
   - Prompt:`/clear`
   - Prompt:`docs/task/{epic-or-ticket-id}-{slug}.md: create spec`
   - Prompt: `Push and merge PRs`
3. `[Create plan/tickets]` Create or update `docs/plan/{epic-or-ticket-id}-{slug}.md` from the specification.
   - Prompt:`/clear`
   - Prompt: `docs/task/{epic-or-ticket-id}-{slug}.md: create plan from SPEC.md`
   - Prompt: `Push and merge PRs`
4. `[Implement Plan]` Implement the plan.
   - Prompt:`/clear`
   - Prompt: `docs/task/{epic-or-ticket-id}-{slug}.md: implement plan from docs/plan/{epic-or-ticket-id}-{slug}.md`
   - Execute [RUN-PLAN.md](~/dev/adlc/RUN-PLAN.md) for the identity-matched plan's Ticket Inventory.
   - Prompt: `Push and merge PRs`
5. `[Fully deployed]`

Source: [TASK-FLOW-DIAGRAM.md](~/dev/adlc/TASK-FLOW-DIAGRAM.md)
