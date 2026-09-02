# Initialization

Use this reference only for `start`.

## Inputs

- Require a completed task title, problem, at least one observable acceptance test, Jira project,
  and Epic name or existing Epic ticket ID.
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

- Render `assets/TASK.md` to the resolved task path and populate it with the supplied values.
- Do not copy instructional placeholder text into completed fields.
- Do not append workflow prompts to the hydrated task; the skill owns orchestration.
- If the target exists, compare identity and content before editing. Resume compatible work and
  stop on a conflict.

## Verify

- Confirm the branch, worktree, and task path match the resolver output.
- Confirm mandatory fields and at least one acceptance test are complete.
- Confirm no unresolved instructional placeholder remains.
- Report `Resolved: branch=<branch>; worktree=<path>; task=<path>; verification=passed`.
