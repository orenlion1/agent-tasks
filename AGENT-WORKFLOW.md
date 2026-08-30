# Agent Workflow

Start every prompt with `$agent-skills:using-agent-skills` and follow its current routing.

For turn-audit switch behavior, file rotation, append-only logging, and final-result recording, read and follow [TURN-AUDITING.md](TURN-AUDITING.md) on every prompt.

In the final response, concisely report invoked skills and hooks, completed work, changed files, verification counts and durations, failures, skips, and remaining gaps. State unavailable values rather than estimating them.

Do not expose hidden reasoning, secrets, credentials, or sensitive hook payloads.

Before task work, read `Affected Repos` from [TASK.md](~/dev/adlc/TASK.md). For each listed repository, find and use an existing local clone; if none exists, clone it under `~/dev`. When no repository is listed, use the current repository.

For task work, follow [TASK-WORKFLOW.md](TASK-WORKFLOW.md).
