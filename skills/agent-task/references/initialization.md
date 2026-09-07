# Initialization

Use this reference only for `init`.

## Draft the Task

- Begin with only the minimal local safety inspection needed to find the repository root, inspect
  dirty state, and detect an existing draft or hydrated task. Do not wait for network, platform,
  or Jira checks before opening the editor.
- For a new task, create `docs/tasks/TASK.md` from `assets/TASK.md` before resolving task identity.
  Populate every structured requirement already supplied by the user. Never overwrite an existing
  draft or hydrated task; resume the compatible artifact instead, or re-initialize it when only its
  `Initialization Record` has drifted (see Re-initialize on Drift below).
- When the starting checkout contains unrelated work, create a task-owned temporary file named
  `TASK.md`, open that file, and later write its completed content into the resolved task worktree;
  leave the starting checkout unchanged.
- Always open the draft or resumed task in the host's configured default text editor, including
  when the request already supplies every mandatory input. Prefer `VISUAL`, then `EDITOR`;
  otherwise use the platform's waiting text-file opener (`open -W -t` on macOS or the equivalent).
  Quote the path and do not place task content in process arguments.
- Launch the waiting editor in a tracked asynchronous job or tool session. As soon as the opener
  starts, resolve the configured prerequisite blocks and run eligible prerequisite blocks
  concurrently with the editor session; do not synchronously wait for the editor before starting
  them. Retain handles for every task-owned job. Preflight output must not modify the open draft or
  expose credentials.
- Wait for both the editor and every concurrent preflight to finish before Resolve Identity. If the
  editor finishes first, reread the saved file and await the preflights. If the preflights finish
  first, await the editor. If the opener cannot report completion, pause until the user confirms
  the file is saved. If any preflight fails, preserve the saved draft and stop before identity
  resolution, checkout changes, or placeholder replacement. Join or terminate every task-owned
  job before returning. No task-owned background process may survive `init`.

## Prerequisite Preflight

As soon as the editor opener is running, call the generic procedure in
[prerequisites.md](prerequisites.md) with these inputs:

- **Configuration:** `~/.config/agent-task/prerequisites.md`
- **Stock:** [../assets/prerequisites.md](../assets/prerequisites.md)
- **Ready anchor:** `editor-open`
- **Required outputs:** `platform-source`, `platform-version`, `ticket-surface`

`Configuration` is the only prerequisite source to execute. `Stock` may only create it when no
filesystem entry exists at that path. Do not invoke the router during `init`; prerequisites verify
its discovery only. Retain each preflight handle so the editor and all configured checks can be
joined before Resolve Identity. A configuration error is a failed preflight.

## Inputs

- From the saved draft or resumed task, require a completed task title, problem, at least one
  observable acceptance test, Jira project, and Epic name or existing Epic ticket ID.
- Leave unstated optional values unset. Do not infer them.
- Resolve the verified repository-root basename.

## Resolve Identity

Run `scripts/resolve_task_names.py` from this skill with `--title`, `--epic`, and `--repository`.
The script only validates and prints; it never writes. Read its JSON output:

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
- Replace every remaining template placeholder in the task checkout, including `{slug}` and
  `{epic-or-ticket-id}`, with the values produced by Resolve Identity. Perform these replacements
  only after the checkout is on the resolved feature branch.
- Do not copy instructional placeholder text into completed fields.
- Preserve the template's `Task Flow` guidance. Do not append legacy workflow prompts or
  repository-specific commands.
- Fill the template's `Initialization Record` from verified read-backs only: the branch, worktree,
  platform source and version, ticket surface, and the verification result. Later modes stop when a
  value is missing or no longer matches the live host.
- If the target exists, compare identity and content before editing. Resume compatible work and
  stop on a conflict.

## Re-initialize on Drift

Re-initialization is the only recovery for a hydrated task whose `Initialization Record` no longer
matches the live host. It is a branch of `init`, selected when the request names `init` for an
existing hydrated task.

- Enter this branch only when the existing task's title, Epic, and resolved path match the
  request, every section other than the `Initialization Record` is complete, and the only
  mismatch is the record's platform or ticket-surface value against the live host. Any other
  difference is a conflict: stop and report it.
- Re-run every configured prerequisite preflight, including checks whose values have not changed.
- Rewrite only the drifted `Initialization Record` values from the new read-backs, and refresh the
  record's `Verification` result. For a legacy task, replace only the legacy `Jira surface` field
  with `Ticket surface` and the newly verified provider description. Leave every other section
  byte-identical; never regenerate the requirements, the `Task Flow` guidance, the specification,
  or the plan.
- Report each rewritten value as `old -> new`, naming the field. A later phase that stopped on
  drift resumes from its first incomplete operation after this branch completes; nothing in this
  branch grants that phase any authority.

## Verify

- Confirm the branch, worktree, and task path match the resolver output.
- Confirm mandatory fields and at least one acceptance test are complete.
- Confirm no unresolved instructional placeholder remains, including `Pending init` values in the
  `Initialization Record`.
- Confirm the `Task Flow` guidance remains present and names each supported lifecycle mode.
- Confirm the task checkout is on the resolved feature branch and report that it is ready for
  `spec`, including the exact next invocation: `Use $agent-task in spec mode for <task-path>.`
- Report `Resolved: branch=<branch>; worktree=<path>; task=<path>; verification=passed`.
