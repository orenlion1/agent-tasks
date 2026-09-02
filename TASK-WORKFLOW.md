# Task Workflow

For each numbered step, explicitly invoke `$agent-skills:using-agent-skills` and ask it to route that step's work. Follow the current routing decision, and do not treat one step's routing as satisfying another step.

When a task arrives in a `TASK.md` file, invoke `$agent-skills:using-agent-skills` to route the document conversion, then convert it to Markdown before analysis while preserving its meaning.

1. Invoke `$agent-skills:using-agent-skills` to route specification work; investigate the task and create a repository-local specification under `docs/specs`. Derive a filesystem-safe `{epic-or-ticket-id}` from the required `TASK.md` `Ticketing.Epic` value and include it in the filename: `docs/specs/SPEC-{epic-or-ticket-id}-{slug}.md`.
2. Invoke `$agent-skills:using-agent-skills` to route implementation-planning work. Optionally run `/clear`, then prompt `docs/tasks/TASK-{epic-or-ticket-id}-{slug}.md: create plan from SPEC.md`; read `docs/tasks/TASK-{epic-or-ticket-id}-{slug}.md` first, then the identity-matched specification at `docs/specs/SPEC-{epic-or-ticket-id}-{slug}.md`, and create or update only `docs/plans/PLAN-{epic-or-ticket-id}-{slug}.md`, using the same identity prefix. Do not search for or create `tasks/plan.md` or `tasks/todo.md`.
3. Invoke `$agent-skills:using-agent-skills` to route ticket-planning work; read and apply the Jira
   ticket creation and synchronization rules in [TICKET-WORKFLOW.md](~/dev/adlc/TICKET-WORKFLOW.md) and
   [PLAN-WORKFLOW.md](~/dev/adlc/PLAN-WORKFLOW.md), run
   `python3 ~/dev/adlc/tests/test_jira_sync_contract.py`, then use the
   [TICKET-WORKFLOW.md](~/dev/adlc/TICKET-WORKFLOW.md) template to append or update the `## Ticket
   Inventory` section in `docs/plans/PLAN-{epic-or-ticket-id}-{slug}.md`. Create or modify the corresponding
   Jira tickets as needed, persist live read-back Jira IDs and statuses, and record the verified
   evidence in the same plan.
4. Invoke `$agent-skills:using-agent-skills` to route implementation work. Optionally run `/clear`, then prompt
   `docs/tasks/TASK-{epic-or-ticket-id}-{slug}.md: implement plan from docs/plans/PLAN-{epic-or-ticket-id}-{slug}.md`; read `docs/tasks/TASK-{epic-or-ticket-id}-{slug}.md` first,
   then read that identity-matched plan and implement only its scoped work. Do not substitute
   generic `tasks/plan.md` or `tasks/todo.md` targets.

All shared workflow references use home-relative paths under `~/dev/adlc` so they resolve independently of the shell's current working directory.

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

    task[/"TASK.md"/]
    spec[/"docs/specs/SPEC-{epic-or-ticket-id}-{slug}.md"/]
    plan[/"docs/plans/PLAN-{epic-or-ticket-id}-{slug}.md"/]

    initialize -->|"creates"| task
    task -->|"input"| create_spec
    create_spec -->|"invokes"| using_skills
    spec_driven -->|"creates"| spec
    docs_adrs -->|"informs"| spec
    spec -->|"input"| revise_spec
    revise_spec -->|"creates or updates"| plan
    plan -->|"input"| revise_plan
    revise_plan --> implement

    click task "~/dev/adlc/TASK.md" "Open TASK.md"
    click spec "~/dev/adlc/docs/specs" "Open specification directory"
    click plan "~/dev/adlc/docs/plans" "Open implementation plan directory"
```

Source: [TASK-FLOW-DIAGRAM.md](~/dev/adlc/docs/diagrams/TASK-FLOW-DIAGRAM.md)
