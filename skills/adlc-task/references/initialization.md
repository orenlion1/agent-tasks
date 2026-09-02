# Initialization

Use this reference only for `init`.

## Atlassian Prerequisites

Complete this fail-closed preflight before creating or opening a task draft. Treat the agent host's
Rovo MCP, the `acli` Jira clients, and the Rovo Dev native MCP as separate authentication surfaces:

- Confirm the current agent host has an enabled Atlassian Rovo MCP connection (`atlassian` in
  Codex), discover its tools at runtime, and make successful read-only
  `getAccessibleAtlassianResources` and `atlassianUserInfo` calls. Configuration or tool discovery
  alone is not authentication evidence.
- Require `acli auth status`, `acli jira auth status`, and `acli rovodev auth status` to succeed.
  Do not infer one login from another; record the exact failing command without printing account
  tokens or credential material.
- Read `~/.rovodev/mcp.json` without printing headers or secrets. Require an enabled
  `atlassian-native` entry, then validate it through the MCP protocol with successful `initialize`
  and `tools/list` calls. Require Jira read and write tools needed by later task phases.
- Check official updater or package-manager metadata for already installed prerequisite tools. When
  remediation only needs to update an existing dependency through its current documented source,
  proceed with the update without another prompt, verify the resolved version, and rerun the full
  preflight. Do not reinterpret a login, consent, endpoint change, or policy change as an update.
- When remediation needs installation or configuration—including a missing tool or MCP entry,
  authentication, credentials, legal consent, or organization enablement—prompt the user with the
  exact requirement and wait before changing state.

Stop before creating or opening `TASK.md` when any required check fails. Report the failed surface
and its remediation, but never start an interactive login, accept legal terms, install TWG, or
weaken an organization policy without the requested user decision. `acli rovodev doctor --twg` is
a separate TWG diagnostic and does not replace either MCP validation or the three authentication
checks above.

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
