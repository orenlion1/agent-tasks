# Task Workflow

For each numbered step, explicitly invoke `$agent-skills:using-agent-skills` and ask it to route that step's work. Follow the current routing decision, and do not treat one step's routing as satisfying another step.

When a task arrives in a `prompt.txt` file, invoke `$agent-skills:using-agent-skills` to route the document conversion, then convert it to Markdown before analysis while preserving its meaning.

1. Invoke `$agent-skills:using-agent-skills` to route specification work; investigate the task and create a repository-local specification under `docs/specs`. Derive a filesystem-safe `{epic-or-ticket-id}` from the required `TASK.md` `Ticketing.Epic` value and include it in the filename: `docs/specs/{epic-or-ticket-id}-{slug}.md`.
2. Invoke `$agent-skills:using-agent-skills` to route implementation-planning work. After `/clear`, prompt `TASK.md: create plan from SPEC.md`; read `TASK.md` first, then the identity-matched specification at `docs/specs/{epic-or-ticket-id}-{slug}.md`, and create or update only `docs/plan/{epic-or-ticket-id}-{slug}.md`, using the same identity prefix. Do not search for or create `tasks/plan.md` or `tasks/todo.md`.
3. Invoke `$agent-skills:using-agent-skills` to route ticket-planning work; read and apply the
   planning-only Jira rules in [TICKET-TABLE.md](~/dev/adlc/TICKET-TABLE.md), run
   `python3 ~/dev/adlc/tests/test_jira_sync_contract.py`, then use the
   [TICKET-TABLE.md](~/dev/adlc/TICKET-TABLE.md) template to append or update the `## Ticket
   Inventory` section in `docs/plan/{epic-or-ticket-id}-{slug}.md`. Initialize planned rows with
   `Jira Key: Pending Jira sync` and `Status: To Do`; when separate execution/synchronization
   authority is present, replace those placeholders only with live read-back Jira IDs and statuses
   and persist the verified evidence in the same plan. This planning step never authorizes Jira
   creation or transitions.
4. Invoke `$agent-skills:using-agent-skills` to route implementation work. After `/clear`, prompt
   `TASK.md: implement plan from docs/plan/{epic-or-ticket-id}-{slug}.md`; read `TASK.md` first,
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

    click task "~/dev/adlc/TASK.md" "Open TASK.md"
    click spec "~/dev/adlc/docs/specs" "Open specification directory"
    click plan "~/dev/adlc/docs/plan" "Open implementation plan directory"
```

Source: [TASK-FLOW-DIAGRAM.md](~/dev/adlc/TASK-FLOW-DIAGRAM.md)
