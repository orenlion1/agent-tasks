# Prompt

For every prompt, record each skill and hook invoked in execution order. In the final response, include a concise delivery report covering the work completed, files changed, verification performed, and any failures, skips, or remaining gaps.

On every turn in which one or more skills or hooks execute, append a new Markdown section to `TURN-AUDIT.md` containing the turn identifier or timestamp, each skill and hook in execution order, and its sanitized output or outcome. Create `TURN-AUDIT.md` if it does not exist. Treat it as an append-only log: never overwrite, truncate, replace, or rewrite earlier entries.

Report test results with passed, failed, and skipped counts, plus the duration of each test suite and the total validation time. If a count or duration is unavailable, state that explicitly rather than estimating it.

Do not expose hidden reasoning, secrets, credentials, or sensitive hook payloads.
