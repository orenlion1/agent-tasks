---
name: open-edit-close-execute
description: "Open an existing TASK, PROMPT, INTENT, or other input for editing, wait for close and supplied checks, then execute its saved requirements within caller authorization. Use for `open task`, `open TASK`, `open TASK.md`, `edit task`, `edit TASK`, and `edit TASK.md`, or the same workflow for another input file."
metadata:
  version: "0.2.38"
---

# Open/Edit/Close/Execute

Use the [canonical editor and execution contract](references/open-edit-close-execute.md) to open
an existing input, wait for editing to finish, and automatically process the saved requirements.
Ordinary `agent-skills` discovery and host skill invocation remain supported; explicit invocation
and all six TASK aliases enter this same contract. Keep automatic discovery enabled.

Take the supplied input path or the unambiguous active input from the caller's context. Clarify a
missing or competing target before opening anything. TASK, PROMPT, INTENT, and arbitrary input
labels use the same procedure; no label selects a lifecycle or grants authority. The aliases name
an operation, not a literal slash-separated path. This skill does not create or rename the input.

After the editor/check barrier succeeds, continue directly into the caller-authorized processing
of the saved requirements. Do not stop with readiness alone or request a redundant instruction to
continue. A caller can supply its own continuation, such as the remaining initialization procedure;
that continuation retains its scope and gates. No Agent Tasks lifecycle, Jira, or sibling skill is
required. Prerequisites exist only when supplied by the caller. Copy this complete runtime folder
so both local references remain available.
