# Task Workflow

For each numbered step, explicitly invoke `$agent-skills:using-agent-skills` and ask it to route that step's work. Follow the current routing decision, and do not treat one step's routing as satisfying another step.

When a task arrives in a `prompt.txt` file, invoke `$agent-skills:using-agent-skills` to route the document conversion, then convert it to Markdown before analysis while preserving its meaning.

1. Invoke `$agent-skills:using-agent-skills` to route specification work; investigate the task and create a repository-local specification under `docs/specs`.
2. Invoke `$agent-skills:using-agent-skills` to route implementation-planning work; create a repository-local implementation plan.
3. Invoke `$agent-skills:using-agent-skills` to route ticket-planning work; read and apply the
   planning-only path in [ACTION_ITEMS-jira.md](~/dev/adlc/ACTION_ITEMS-jira.md), run
   `python3 ~/dev/adlc/tests/test_jira_sync_contract.py`, then populate the shared
   [TICKET-TABLE.md](~/dev/adlc/TICKET-TABLE.md) artifact. This planning step never authorizes Jira
   creation or transitions.

All shared workflow references use home-relative paths under `~/dev/adlc` so they resolve independently of the shell's current working directory.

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
