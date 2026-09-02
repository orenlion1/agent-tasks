# Task Title:

## Problem

Enter problem statement.

## Acceptance Tests

At least one acceptance test is required.

- [ ] Enter an observable, testable condition.

## Root Cause

Optional.

## Hypothesis

Non-conclusive ideas about possible root causes and solutions.

## Affected URL

Optional URL.

## Affected Repos

Use the current repository when no other repositories are specified.

## Ticketing

Optional Ticketing fields do not block execution. Do not prompt for missing optional values. Apply only stated defaults; otherwise leave them unset. Do not infer values.

### Jira Project (Mandatory)

Enter project name

### Epic (Mandatory)

Enter a unique Epic name or an existing Epic ticket ID. This workflow breaks the task into incremental tickets; a unique Epic name makes the tickets related to this task easier to identify.

### Blocking Tickets (Optional)

Enter blocking ticket IDs, one per line, or `None`

### Initiative for Epic (Optional)
Entering the Initiative is appreciated.

### Target Quarter (Optional)

Enter Target Quarter only when known; otherwise leave it unset.

### Release (Optional)

Enter release name

## Workflow Steps

1. `[Initialize defect/enhancement task]`

    1.1. Copy `~/dev/adlc/TASK.md` to `docs/tasks/TASK.md`.

    1.2. Complete the copied task file.

    1.3. **Create the task checkout and normalize the copied template.** Perform only these
    mechanical actions:

    - **Resolve names**

        - Require completed `# Task Title` and `Ticketing.Epic` values.
        - Define `normalize(value)` by lowercasing the value, replacing each run of characters
          outside `a-z` and `0-9` with one hyphen, and trimming leading and trailing hyphens.
        - Resolve each value independently:
            - `<repository>`: basename of the verified repository root.
            - `{slug}`: `normalize(# Task Title)`.
            - `{epic-or-ticket-id}`: `normalize(Ticketing.Epic)`.
        - Stop if either normalized metadata value is empty.
        - Identical `{slug}` and `{epic-or-ticket-id}` values are valid; do not report an
          assumption or identity conflict.
        - Examples: `Load--Search / Recommendations` becomes `load-search-recommendations`;
          `SAMPLE-0623` becomes `adlc-123`; `!!!` is invalid because it normalizes to an empty value.
        - Resolve the task resources:
            - Branch: `feature/{epic-or-ticket-id}`
            - Sibling worktree: `../<repository>-{epic-or-ticket-id}`
            - Task file: `docs/tasks/TASK-{slug}.md`

    - **Establish the task checkout**

        - Inspect the repository, branch, worktrees, and dirty state. Fetch `origin`.
        - Reuse an existing local or remote task branch without resetting or overwriting it.
          Otherwise, create it from current `origin/main`.
        - If the starting checkout has unrelated dirty work, use the resolved sibling worktree.
          Carry over only `docs/tasks/TASK.md`; leave the starting checkout untouched.
        - Otherwise, switch in place while preserving `docs/tasks/TASK.md`.

    - **Normalize the task file**

        - In the task checkout, replace every `{epic-or-ticket-id}` and `{slug}` placeholder.
        - Rename `docs/tasks/TASK.md` to the resolved task-file path.

    - **Protect scope**

        - Do not inspect application code or invoke the production-code lifecycle.
        - Do not create an ADR, specification, or plan.
        - Do not commit, push, merge, reset, overwrite, or modify unrelated files.
        - Stop and report the exact conflict when:
            - Required metadata or `origin/main` is unavailable.
            - The task checkout cannot be established safely.
            - Existing task-branch work conflicts with the source or target task path.

    - **Verify and report**

        - Confirm neither placeholder remains in the task-file path or contents.
        - On success, report exactly: `Resolved: branch=<branch>; worktree=<path>; task=<path>;
          verification=passed`
        - Provide additional explanation only when a stop condition occurs.

    1.4. Prompt: `commit and push` every file created or updated for this task so far, including its artifacts under `docs/tasks/`, `docs/specs/`, and `docs/plans/`.

Cue: `build_all`

**Optional build-all shortcut (alternative to manual Steps 2 through 5):** When prompted with `build_all`, run Steps 2 through 5 in `docs/tasks/TASK-{slug}.md` as one continuous workflow, in order, exactly once, skipping only substeps explicitly marked optional. Use either this shortcut or run Steps 2 through 5 manually, not both. Preserve every required prompt, gate, stop condition, and verification requirement.

2. `[Create specification]`

    2.1. Prompt (optional): `/clear`

    2.2. Prompt: Create `docs/specs/SPEC-{slug}.md` as a requirements seed from `docs/tasks/TASK-{slug}.md`. Copy only the exact, unchanged block from `## Problem` through `### Release (Optional)`, including the Release heading and value. Do not analyze, rewrite, or add an H1 or specification content; Step 2.3 prepends the specification.

    2.3. Prompt: Invoke `$agent-skills:using-agent-skills` to route specification creation from the requirements already copied into the file. Prepend the generated specification to that file, preserving the copied requirements unchanged at the end for reference.

    2.4. Prompt: `commit and push` every file created or updated for this task so far, including its artifacts under `docs/tasks/`, `docs/specs/`, and `docs/plans/`.

3. `[Create plan and tickets]`

    3.1. Prompt (optional): `/clear`

    3.2. Prompt: Invoke `$agent-skills:using-agent-skills` to route implementation planning. Read the Step 2 specification at `docs/specs/SPEC-{slug}.md` and create `docs/plans/PLAN-{slug}.md` from it. Create or update Jira Epics and tickets per [TICKET-WORKFLOW.md](~/dev/adlc/TICKET-WORKFLOW.md).

    3.3. Prompt: `commit and push` every file created or updated for this task so far, including its artifacts under `docs/tasks/`, `docs/specs/`, and `docs/plans/`.

4. `[Implement plan]`

    4.1. Prompt (optional): `/clear`

    4.2. Prompt: Invoke `$agent-skills:using-agent-skills` to route implementation of the Step 3 plan. Read and implement `docs/plans/PLAN-{slug}.md`; follow [PLAN-WORKFLOW.md](~/dev/adlc/PLAN-WORKFLOW.md) for its task-matched Ticket Inventory.

    4.3. Prompt: `Push, merge PRs, and ship`

5. `[Verify deployment]`
