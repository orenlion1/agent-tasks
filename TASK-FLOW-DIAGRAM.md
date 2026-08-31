### Task Workflow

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
   - Prompt: `docs/task/{epic-or-ticket-id}-{slug}.md: create plan from SPEC.md`
   - Prompt: `Push and merge PRs`
4. `[Implement Plan]` Implement the plan.
   - Prompt:`/clear`
   - Prompt: `docs/task/{epic-or-ticket-id}-{slug}.md: implement plan from docs/plan/{epic-or-ticket-id}-{slug}.md`
   - Prompt: `Push and merge PRs`
5. `[Fully deployed]`

## Push and Merge Workflow

```mermaid
flowchart LR
    subgraph axis_review["5 Axis code review"]
        direction LR
        correctness["correctness"] --> readability["readability"]
        readability --> architecture["architecture"]
        architecture --> security["security"]
        security --> performance["performance"]
    end

    subgraph merge_path[" "]
        direction LR
        push_merge(["Push and Merge"])
        using_skills["using-agent-skills"]
        code_review["code-review-and-quality"]
        git_workflow["git-workflow-and-versioning"]
        push_merge -->|"invokes"| using_skills
        using_skills -->|"routes"| code_review
        code_review -->|"routes"| git_workflow
    end

    code_review -->|"invokes"| correctness
```
