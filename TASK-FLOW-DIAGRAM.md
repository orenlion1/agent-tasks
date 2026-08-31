# Task Flow Diagram

```mermaid
flowchart LR
    subgraph team["Team activities"]
        initialize(["Initialize Task - Defect/Enhancement"])
        create_spec(["Create spec"])
        revise_spec(["Create plan/tickets"])
        revise_plan(["Implement Plan"])
        implement(["Fully deployed"])
    end

    subgraph spec_skills["Skill calls"]
        direction TB
        spec_driven["spec-driven-development"]
        docs_adrs["documentation-and-adrs"]
        spec_driven -->|"using-agent-skills<br/>routes"| docs_adrs
    end

    task[/"TASK.md"/]
    spec[/"docs/specs/{epic-or-ticket-id}-{slug}.md"/]
    plan[/"docs/plan/{epic-or-ticket-id}-{slug}.md"/]

    initialize -->|"creates"| task
    task -->|"input"| create_spec
    create_spec -->|"using-agent-skills<br/>routes"| spec_skills
    spec_skills -->|"creates"| spec
    spec -->|"input"| revise_spec
    revise_spec -->|"creates or updates"| plan
    plan -->|"input"| revise_plan
    revise_plan --> implement

    click task "~/dev/adlc/TASK.md" "Open TASK.md"
    click spec "~/dev/adlc/docs/specs" "Open specification directory"
    click plan "~/dev/adlc/docs/plan" "Open implementation plan directory"
```

## Workflow Steps

1. `[Initialize Task - Defect/Enhancement]` Create `docs/task/TASK.md`.
   - `Create TASK.md`
   - Prompt: `Push and merge PRs`
2. `[Create spec]` Create `docs/specs/{epic-or-ticket-id}-{slug}.md` from `docs/task/TASK.md`.
   - Prompt:`/clear`
   - Prompt:`TASK.md: create spec`
   - Prompt: `Push and merge PRs`
3. `[Create plan/tickets]` Create or update `docs/plan/{epic-or-ticket-id}-{slug}.md` from the specification.
   - Prompt:`/clear`
   - Prompt: `SPEC.md: create plan`
   - Prompt: `Push and merge PRs`
4. `[Implement Plan]` Implement the plan.
   - Prompt:`/clear`
   - Prompt: `PLAN.md: implement plan`
   - Prompt: `Push and merge PRs`
5. `[Fully deployed]`
