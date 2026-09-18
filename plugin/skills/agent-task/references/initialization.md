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
  when the request already supplies every mandatory input. Prefer `VISUAL`, then `EDITOR`. When
  the selected command's executable is VS Code's `code`, normalize its window and wait flags and
  launch it as `code --reuse-window --wait "<file>"`; preserve other configured flags while ensuring
  exactly one `--reuse-window` and one `--wait`. For every other configured editor, use the selected
  command as the waiting editor. When neither variable is configured, use the platform's waiting
  text-file opener (`open -W -t` on macOS or the equivalent). Quote the path and do not place task
  content in process arguments.
- Launch the waiting editor in a tracked asynchronous job or tool session. As soon as the opener
  starts, resolve the configured prerequisite blocks and run eligible prerequisite blocks
  concurrently with the editor session; do not synchronously wait for the editor before starting
  them. Retain handles for every task-owned job. Preflight output must not modify the open draft or
  expose credentials.
- Wait for both the editor and every concurrent preflight to finish before Resolve Identity. If the
  editor finishes first, reread the saved file and await the preflights. If the preflights finish
  first, await the editor. If the opener cannot report completion, pause until the user confirms
  the file is saved. If a required configured preflight fails or timing policy is invalid, preserve
  the saved draft and stop before identity resolution, checkout changes, or placeholder replacement.
  The optional AgentO11y diagnostic is exempt from the stop-on-preflight-failure rule.
  Join or terminate every task-owned
  job before returning. No task-owned background process may survive `init`.

## Prerequisite Preflight

As soon as the editor opener is running, call the generic procedure in
[prerequisites.md](prerequisites.md) with these inputs:

- **Configuration:** `~/.config/agent-task/prerequisites.md`
- **Stock:** [../assets/prerequisites.md](../assets/prerequisites.md)
- **Ready anchor:** `editor-open`
- **Required outputs:** `platform-source`, `platform-version`, `ticket-surface`

`Configuration` is the only prerequisite source to execute. `Stock` may only create it when no
filesystem entry exists at that path. Do not invoke the router during prerequisite execution;
prerequisites verify its discovery only. Retain each preflight handle so the editor and all
configured checks can be joined before Resolve Identity. A configuration error is a failed
preflight.

After the waiting editor opener starts, also resolve policy and run the optional Init Diagnostics
in [timing-analysis.md](timing-analysis.md), concurrently with the configured prerequisite preflight.
This phase-specific diagnostic applies to existing persistent prerequisite configurations without
adding or executing hidden stock blocks; `Configuration` remains the only source of configured
prerequisite blocks. It does not load or perform turn logging. Join its job with the editor and
preflights before Resolve Identity. An invalid timing policy blocks identity resolution; an
unresolved optional telemetry problem only records degraded capability. Preserve every required
configured prerequisite gate.

## Inputs

- From the saved draft or resumed task, require a completed task title, problem, at least one
  observable acceptance test, Jira project, and Epic name or existing Epic ticket ID.
- Leave unstated optional values unset. Do not infer them.
- Resolve the verified repository-root basename.

## Optional Intent Interview

Apply this section only to a new task after both the waiting editor and every prerequisite preflight
have finished successfully. Re-initialization never enters this section.

1. Read only the saved response following the template's literal
   `To proceed to interview, enter yes:` prompt. Trim surrounding whitespace and compare the
   complete response case-insensitively with exactly `yes`, `proceed`, and `interview me`. Case
   variants such as `YES`, `Proceed`, and `INTERVIEW ME` are affirmative. Do not use substring or
   fuzzy matching.
2. For a blank, negative, or unrecognized response, do not invoke an interview skill or change the
   Problem or Acceptance Tests. Every other value preserves the existing task content and
   continues normal initialization.
3. For an affirmative response, invoke `using-agent-skills` and route to `interview-me`. Conduct
   the routed interview one question at a time until the user explicitly confirms its intent
   summary. Do not invoke `interview-me` directly or treat an unconfirmed summary as output.
4. After confirmation, prepare one complete additive update without writing the draft yet:
   - Preserve the original `## Problem` content byte-for-byte and append a
     `### Confirmed Intent` subsection with concise `Outcome`, `User`, `Why now`, `Success`,
     `Constraint`, and `Out of scope` list items in the form `- Outcome: <confirmed text>`.
   - Preserve every existing acceptance-test item. Append only new, non-duplicate acceptance-test
     checklist items. Compare checklist text case-insensitively after trimming and collapsing
     whitespace; ignore the checkbox marker when detecting duplicates.
5. Write the complete update through a task-owned temporary file in the draft's directory, reread
   and verify it, then atomically replace the saved draft. Never leave a partially merged
   interview result.
6. If routing, interviewing, explicit confirmation, staging, writing, or verification fails,
   preserve the saved draft and stop before Resolve Identity. Otherwise continue to Resolve
   Identity with the verified merged draft.

## Resolve Identity

Run `scripts/resolve_task_names.sh` from this skill with `--title`, `--epic`, and `--repository`.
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
- Never evaluate or invoke the optional intent interview during re-initialization, and never change
  the Problem or Acceptance Tests.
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
