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
