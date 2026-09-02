# Initialization

Use this reference only for `init`.

## Draft the Task

- For a new task, create `docs/tasks/TASK.md` from `assets/TASK.md` before resolving task identity.
  Populate any structured requirements already supplied by the user. Never overwrite an existing
  draft or hydrated task; resume the compatible artifact instead.
- Open the draft or resumed task in the host's configured default text editor. Prefer `VISUAL`,
  then `EDITOR`; otherwise use the platform's default text-file editor (`open -W -t` on macOS or
  the equivalent waiting opener). Quote the path and do not place task content in process arguments.
- Wait for the editor session to finish, then reread the saved file. If the platform opener cannot
  wait, pause until the user confirms the file is saved instead of validating an unfinished draft.
- Inspect dirty state before creating the draft. When the starting checkout contains unrelated
  work, create a task-owned temporary file named `TASK.md`, open that file, and later write its
  completed content into the resolved task worktree; leave the starting checkout unchanged.

## Inputs

- From the saved draft or resumed task, require a completed task title, problem, at least one
  observable acceptance test, Jira project, and Epic name or existing Epic ticket ID.
- Leave unstated optional values unset. Do not infer them.
- Resolve the verified repository-root basename.

## Resolve Identity

Run `scripts/resolve_task_names.py` from this skill with `--title`, `--epic`, `--repository`, and
`--check`. Read its JSON output:

- Branch: `feature/{epic-or-ticket-id}`
- Sibling worktree: `../<repository>-{epic-or-ticket-id}`
- Task: `docs/tasks/TASK-{slug}.md`

The title and Epic may normalize to the same value; that is valid. Stop if validation fails.

## Establish the Checkout

- Inspect the repository, upstream, worktrees, branch, dirty state, and locks. Fetch `origin`.
- Reuse a matching existing local or remote task branch without resetting it. Otherwise create the
  branch from current `origin/main`.
- If the starting checkout contains unrelated dirty work, create or reuse the resolved sibling
  worktree and leave the starting checkout untouched.
- Never stash, clean, reset, overwrite, rebase, or blanket-stage unrelated work.

## Create the Task

- Write the completed draft to the resolved task path in the task checkout. Remove a task-owned
  unslugged draft only after the resolved file has been reread and verified.
- Do not copy instructional placeholder text into completed fields.
- Preserve the template's `Task Flow` guidance. Do not append legacy workflow prompts or
  repository-specific commands.
- If the target exists, compare identity and content before editing. Resume compatible work and
  stop on a conflict.

## Verify

- Confirm the branch, worktree, and task path match the resolver output.
- Confirm mandatory fields and at least one acceptance test are complete.
- Confirm no unresolved instructional placeholder remains.
- Confirm the `Task Flow` guidance remains present and names each supported lifecycle mode.
- Report `Resolved: branch=<branch>; worktree=<path>; task=<path>; verification=passed`.
