# Turn Auditing

## Switch

Read the `Turn Auditing` switch passed by the invoking task file. Accept `Enabled` or `Disabled`, and default to `Enabled` when the switch is absent.

## Enabled

On every turn in which one or more skills or hooks execute, append a new Markdown section to the highest-numbered audit file matching `TURN-AUDIT-NNN.md`, where `NNN` is a zero-padded sequence beginning with `001`.

### Immediate Initialization

As soon as `Enabled` is known, resolve the active audit file and create or append the turn's in-progress entry before task investigation, repository mutation, or any later workflow step. Do not defer audit-file creation until validation, result drafting, or turn completion.

If a skill or hook executed before the switch could be read, initialize the audit immediately after resolving `Enabled` and include that earlier invocation in execution order. Continue the task only after the audit entry exists.

The initial entry may contain pending delivery and verification fields. Append actual progress, failures, corrections, the result summary, and the final result as they become available; never delay initialization merely to make the first entry complete.

- Create `TURN-AUDIT-001.md` when no numbered audit exists.
- If the active audit already contains 2000 or more lines before the turn, create the next sequential version and write the new entry there.
- Treat every audit version as append-only: never overwrite, truncate, replace, or rewrite earlier entries.
- Record the request, invoked skills and hooks in execution order, delivery details, verification evidence, failures, discarded attempts, unrun checks, and remaining gaps.

### Result Summary

Draft the user-facing response before sending it. Append a `### Result Summary` subsection containing its opening outcome summary verbatim, preserving wording, filenames, counts, and status. The summary must be concise and independently understandable. Delivery notes or a paraphrased `Final Result` do not satisfy this requirement.

If the response changes after the summary is recorded, append a `### Result Summary Correction` containing the replacement text; never rewrite the earlier summary.

### Final Result

Before sending the user-facing response, append a `### Final Result` subsection to that turn's audit entry. Record the same substantive outcome delivered to the user, including:

- Work completed and files changed
- Verification commands or suites, with passed, failed, and skipped counts and durations
- Failures, discarded attempts, unrun checks, and remaining gaps
- Final Git state, including whether changes are unstaged, staged, committed, pushed, or merged

Write the final result after validation so it contains actual outcomes rather than planned work. Do not leave material results only in the user-facing response. If a later check changes the result, append a correction to the same audit entry; never rewrite an earlier audit record.

## Disabled

Do not create or modify any `TURN-AUDIT-NNN.md` file. Continue recording invoked skills and hooks for the final response required by `AGENT-WORKFLOW.md`.
