# Initialize Task Checkout

Create the task checkout and normalize the completed `docs/tasks/TASK.md` template. Perform only
these mechanical actions.

## Resolve Names

- Require completed `# Task Title` and `Ticketing.Epic` values.
- Define `normalize(value)` by lowercasing the value, replacing each run of characters outside
  `a-z` and `0-9` with one hyphen, and trimming leading and trailing hyphens.
- Resolve each value independently:
    - `<repository>`: basename of the verified repository root.
    - `{slug}`: `normalize(# Task Title)`.
    - `{epic-or-ticket-id}`: `normalize(Ticketing.Epic)`.
- Stop if either normalized metadata value is empty.
- Identical `{slug}` and `{epic-or-ticket-id}` values are valid; do not report an assumption or
  identity conflict.
- Examples: `Load--Search / Recommendations` becomes `load-search-recommendations`; `SAMPLE-0623` becomes
  `adlc-123`; `!!!` is invalid because it normalizes to an empty value.
- Resolve the task resources:
    - Branch: `feature/{epic-or-ticket-id}`
    - Sibling worktree: `../<repository>-{epic-or-ticket-id}`
    - Task file: `docs/tasks/TASK-{slug}.md`

## Establish the Task Checkout

- Inspect the repository, branch, worktrees, and dirty state. Fetch `origin`.
- Reuse an existing local or remote task branch without resetting or overwriting it. Otherwise,
  create it from current `origin/main`.
- If the starting checkout has unrelated dirty work, use the resolved sibling worktree. Carry over
  only `docs/tasks/TASK.md`; leave the starting checkout untouched.
- Otherwise, switch in place while preserving `docs/tasks/TASK.md`.

## Normalize the Task File

- In the task checkout, replace every `{epic-or-ticket-id}` and `{slug}` placeholder.
- Rename `docs/tasks/TASK.md` to the resolved task-file path.

## Protect Scope

- Do not inspect application code or invoke the production-code lifecycle.
- Do not create an ADR, specification, or plan.
- Do not commit, push, merge, reset, overwrite, or modify unrelated files.
- Stop and report the exact conflict when:
    - Required metadata or `origin/main` is unavailable.
    - The task checkout cannot be established safely.
    - Existing task-branch work conflicts with the source or target task path.

## Verify and Report

- Confirm neither placeholder remains in the task-file path or contents.
- On success, report exactly:
  `Resolved: branch=<branch>; worktree=<path>; task=<path>; verification=passed`
- Provide additional explanation only when a stop condition occurs.
