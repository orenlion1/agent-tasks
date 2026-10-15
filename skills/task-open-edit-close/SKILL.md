---
name: task-open-edit-close
description: Open an existing TASK in a waiting editor and check caller-supplied dependencies before returning readiness. Use for `open task`, `open TASK`, `open TASK.md`, `edit task`, `edit TASK`, and `edit TASK.md`; this does not initialize or ship a task.
metadata:
  version: "0.2.34"
---

# TASK Open/Edit/Close

Use the [canonical editor contract](references/task-open-edit-close.md) for an existing TASK.
Ordinary `agent-skills` discovery and host skill invocation remain supported; explicit invocation
and all six aliases enter this same contract. Keep automatic discovery enabled.

Take the supplied TASK path or the unambiguous active TASK from the caller's context. Clarify a
missing or competing target before opening anything. The aliases name an operation, not a literal
slash-separated path. This skill does not create, rename, hydrate, or select a new task.

Return the saved TASK and verified readiness after the editor/check barrier. No Agent Tasks
lifecycle, Jira, or sibling skill is required. Prerequisites exist only when the caller supplies
them. Copy this complete runtime folder so both local references remain available.
