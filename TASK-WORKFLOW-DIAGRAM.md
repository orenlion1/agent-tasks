# Task Workflow Diagram

```mermaid
flowchart LR
    task["TASK.md<br/>Turn Auditing switch"]
    agent["AGENT-WORKFLOW.md<br/>$agent-skills:using-agent-skills router"]
    auditing["TURN-AUDITING.md<br/>Apply Enabled or Disabled"]
    workflow["TASK-WORKFLOW.md<br/>Route specification and planning"]
    tickets["TICKET-TABLE.md<br/>Route ticket planning and execution"]

    task -->|"Pass Turn Auditing"| agent
    agent -->|"Apply setting"| auditing
    auditing --> workflow
    workflow --> tickets

    click task "~/dev/adlc/TASK.md" "Open TASK.md"
    click agent "~/dev/adlc/AGENT-WORKFLOW.md" "Open AGENT-WORKFLOW.md"
    click auditing "~/dev/adlc/TURN-AUDITING.md" "Open TURN-AUDITING.md"
    click workflow "~/dev/adlc/TASK-WORKFLOW.md" "Open TASK-WORKFLOW.md"
    click tickets "~/dev/adlc/TICKET-TABLE.md" "Open TICKET-TABLE.md"
```

Follow the workflow from left to right. Every file target uses a home-relative path under `~/dev/adlc`.
