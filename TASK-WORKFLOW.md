# Task Workflow

For each numbered step, explicitly invoke `$agent-skills:using-agent-skills` and ask it to route that step's work. Follow the current routing decision, and do not treat one step's routing as satisfying another step.

When a task arrives in a `prompt.txt` file, invoke `$agent-skills:using-agent-skills` to route the document conversion, then convert it to Markdown before analysis while preserving its meaning.

1. Invoke `$agent-skills:using-agent-skills` to route specification work; investigate the task and create a repository-local specification under `docs/specs`. Derive a filesystem-safe `{epic-or-ticket-id}` from the required `TASK.md` `Ticketing.Epic` value and include it in the filename: `docs/specs/{epic-or-ticket-id}-{slug}.md`.
2. Invoke `$agent-skills:using-agent-skills` to route implementation-planning work; create or update the repository-local implementation plan at `docs/plan/{epic-or-ticket-id}-{slug}.md`, using the same identity prefix as the specification.
3. Invoke `$agent-skills:using-agent-skills` to route ticket-planning work; read and apply the
   planning-only Jira rules in [TICKET-TABLE.md](~/dev/adlc/TICKET-TABLE.md), run
   `python3 ~/dev/adlc/tests/test_jira_sync_contract.py`, then use the
   [TICKET-TABLE.md](~/dev/adlc/TICKET-TABLE.md) template to append or update the `## Ticket
   Inventory` section in `docs/plan/{epic-or-ticket-id}-{slug}.md`. Initialize planned rows with
   `Jira Key: Pending Jira sync` and `Status: To Do`; when separate execution/synchronization
   authority is present, replace those placeholders only with live read-back Jira IDs and statuses
   and persist the verified evidence in the same plan. This planning step never authorizes Jira
   creation or transitions.

All shared workflow references use home-relative paths under `~/dev/adlc` so they resolve independently of the shell's current working directory.

## Flow Diagram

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

Source: [TASK-FLOW-DIAGRAM.md](~/dev/adlc/TASK-FLOW-DIAGRAM.md)
