# Task Flow Diagram

```mermaid
flowchart LR
    subgraph team["Team activities"]
        initialize(["Initialize Task - Defect/Enhancement"])
        create_spec(["Create spec"])
        revise_spec(["Revise spec"])
        revise_plan(["Revise plan and tickets"])
        implement(["Implement plan"])
    end

    task[/"TASK.md"/]
    spec[/"docs/specs/{epic-or-ticket-id}-{slug}.md"/]
    plan[/"docs/plan/{epic-or-ticket-id}-{slug}.md"/]

    initialize -->|"creates"| task
    task -->|"input"| create_spec
    create_spec -->|"creates"| spec
    spec -->|"input"| revise_spec
    revise_spec -->|"creates or updates"| plan
    plan -->|"input"| revise_plan
    revise_plan --> implement

    click task "~/dev/adlc/TASK.md" "Open TASK.md"
    click spec "~/dev/adlc/docs/specs" "Open specification directory"
    click plan "~/dev/adlc/docs/plan" "Open implementation plan directory"
```

Bracketed entries in `diagram.txt` are team activities. Follow the workflow from left to right;
the specification and plan filenames embed the Epic name or ticket ID as defined in
[TICKET-TABLE.md](~/dev/adlc/TICKET-TABLE.md).
