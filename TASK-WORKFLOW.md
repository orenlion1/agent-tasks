# Task Workflow

Follow [TASK-WORKFLOW-DIAGRAM.md](~/dev/adlc/TASK-WORKFLOW-DIAGRAM.md) for the shared execution order and dependency links.

For each numbered step, explicitly invoke `$agent-skills:using-agent-skills` and ask it to route that step's work. Follow the current routing decision, and do not treat one step's routing as satisfying another step.

When a task arrives in a `prompt.txt` file, invoke `$agent-skills:using-agent-skills` to route the document conversion, then convert it to Markdown before analysis while preserving its meaning.

1. Invoke `$agent-skills:using-agent-skills` to route specification work; investigate the task and create a repository-local specification under `docs/specs`.
2. Invoke `$agent-skills:using-agent-skills` to route implementation-planning work; create a repository-local implementation plan.
3. Invoke `$agent-skills:using-agent-skills` to route ticket-planning work; populate the shared [TICKET-TABLE.md](~/dev/adlc/TICKET-TABLE.md) artifact.

All shared workflow references use home-relative paths under `~/dev/adlc` so they resolve independently of the shell's current working directory.
