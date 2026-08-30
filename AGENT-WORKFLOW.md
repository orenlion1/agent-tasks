# Agent Workflow

For every prompt, record each skill and hook invoked in execution order. In the final response, include a concise delivery report covering the work completed, files changed, verification performed, and any failures, skips, or remaining gaps.

On every turn in which one or more skills or hooks execute, append a new Markdown section to the highest-numbered audit file matching `TURN-AUDIT-NNN.md`, where `NNN` is a zero-padded sequence beginning with `001`. Create `TURN-AUDIT-001.md` when no numbered audit exists. If the active audit already contains 500 or more lines before the turn, create the next sequential version and write the new entry there. Treat every audit version as append-only: never overwrite, truncate, replace, or rewrite earlier entries.

Report test results with passed, failed, and skipped counts, plus the duration of each test suite and the total validation time. If a count or duration is unavailable, state that explicitly rather than estimating it.

Do not expose hidden reasoning, secrets, credentials, or sensitive hook payloads.

For task work, follow [TASK-WORKFLOW.md](TASK-WORKFLOW.md).
