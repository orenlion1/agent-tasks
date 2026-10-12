# Initialization

Paths: apply [effective locations](workflow-artifact-naming.md); literals below show defaults.

Use this reference only for `init`.

## Draft the Task

- Begin with only the minimal local safety inspection needed to find the repository root, inspect
  dirty state, and detect an existing draft or hydrated task.
- Before title resolution, run the local helper with `--repository-root "$TARGET_REPOSITORY_ROOT" --locations` and select its TASK directory. For a new task, create `docs/tasks/TASK.md` (the default draft path) from `assets/TASK.md` before resolving task identity.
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

After the waiting editor opener starts, also resolve the timing configuration read-only using
[timing-analysis.md](timing-analysis.md), concurrently with the configured prerequisite preflight.
This validates settings only: init runs no timing telemetry diagnostics, local transcript discovery,
token collection, or graph generation. Required checks continue using existing persistent prerequisite
configurations; no hidden stock blocks are added or executed. `Configuration` remains the only
source of configured prerequisite blocks. This validation does not load or perform turn logging
and does not create or change settings. Join its job with the editor and preflights before Resolve
Identity. An invalid timing policy blocks identity resolution. Preserve every required configured
prerequisite gate.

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

Run `scripts/resolve_task_names.sh` from this skill with `--title`, `--epic`, `--repository`, and `--repository-root` set to the verified target root. Python 3.8+ is required by its packaged local helper. Existing callers may omit the new optional root argument, which defaults to the caller working directory; the required arguments, JSON schema and branch/worktree identities remain unchanged.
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
- Render all artifact references in the task template from the effective TASK/SPEC/PLAN/REPORT/LOG locations, including Task Flow commands, headers, logs and links; do not leave default literals when configuration overrides them.
- Replace every remaining template placeholder in the task checkout, including `{slug}` and
  `{epic-or-ticket-id}`, with the values produced by Resolve Identity. Perform these replacements
  only after the checkout is on the resolved feature branch.
- Do not copy instructional placeholder text into completed fields.
- Preserve the template's `Task Flow` guidance. Do not append legacy workflow prompts or
  repository-specific commands.
- Fill the template's `Initialization Record` from verified read-backs only: the branch, worktree,
  platform source and version, ticket surface, core verification result, and the optional IDE launch
  result. Record the `IDE launch` outcome separately from `Verification`: `Verification: passed`
  records core initialization, not readiness in a new IDE window. For a new checkout, keep
  `Verification: Pending init` and `IDE launch: Pending init` until the branch, worktree, normalized
  task, and post-checkout launch outcome have been observed. Write `Verification: passed` after the
  core checkout and task read-backs succeed, then persist the observed IDE launch as `passed`,
  `failed`, or `unavailable`. An unavailable or failed IDE launch does not block core initialization;
  preserve the task and worktree, record the exact redacted outcome, and never claim
  `ready_in_new_window=true` from a failed launch. Later modes stop when a core value is missing or
  no longer matches the live host.
- If the target exists, compare identity and content before editing. Resume compatible work and
  stop on a conflict.

### Open the New IDE Window (Optional)

After `Create the Task` establishes a new task checkout, read back the resolved feature branch,
worktree path, checkout, and normalized task path. On failure, preserve the task and worktree,
report the exact checkout failure, and stop before opening a window. Use the host path API once to
canonicalize the resolved worktree as `<canonical-worktree>`, an existing absolute directory.
Use this exact path for launch, task, sentinel, cwd read-back, and result.

- Copy the parent environment to a child; remove `NO_COLOR` from the child before passing it to
  `code --new-window`. Preserve the parent; do not set `NO_COLOR=0` or force `TERM`.
  Shell-only: run launch in a child process. POSIX: `env -u NO_COLOR code ...`;
  PowerShell: `pwsh -Command '$env:NO_COLOR=$null; code ...'`;
  cmd: `cmd /C "set NO_COLOR=& code ..."`.
- Pass `<canonical-worktree>` as an argument value via the configured IDE integration, not by
  interpolating it into shell text. For VS Code, invoke the argument vector
  `code ["--new-window", <canonical-worktree>]` (displayed as `code --new-window "<worktree>"`);
  shell-only integrations use documented platform-correct escaping. The draft editor remains
  `code --reuse-window --wait "<file>"`; the new-window request must not replace its wait gate.
  Any configured IDE uses its documented equivalent.
- A configured IDE launch is supported without a documented read-back provider. Read-back is optional
  and does not gate IDE launch. A successful launch operation is sufficient to report
  `ready_in_new_window=true`. `ready_in_new_window=true` means the launch request was accepted, not
  that window, terminal, sentinel, or cwd were independently read back. When no documented terminal
  launch operation or read-back capability exists, launch only the IDE window; do not create temporary
  launch files.
- When a documented terminal launch operation and read-back capability both exist, make the VS Code
  terminal launch executable before opening the new window. If no compatible `.vscode/tasks.json` and
  `.vscode/settings.json` already exist, create those files as task-owned temporary launch files
  without overwriting any pre-existing `.vscode` entry. The temporary task is labeled
  `agent-task-open-terminal`, uses `type: shell`,
  `options.cwd` exactly `<canonical-worktree>`, and sets
  `options.env.AGENT_TASK_WORKTREE` to that same canonical value. It also uses
  `presentation.panel: new`, `presentation.close: false`, and `runOptions.runOn: folderOpen`; the
  temporary settings set `task.allowAutomaticTasks` to `on`. Its host-specific interactive-shell
  command must contain no raw worktree path: compare the canonical `pwd -P` result with the quoted
  environment value `$AGENT_TASK_WORKTREE` (or the platform equivalent), emit
  `agent-task-terminal-ready:$AGENT_TASK_WORKTREE` using the same quoted value, and then keep that
  shell interactive. Cover shell-metacharacter worktree paths. Use a pre-existing task only after
  reading back that it meets the same environment, escaping, and read-back contract. Do not invent
  or pass an undocumented CLI option to `code`.
- When both the documented terminal launch operation and read-back capability exist, wait through the
  documented provider/API channel until the new window, task start, terminal-ready sentinel, and
  terminal cwd all read back; compare the cwd with the same `<canonical-worktree>`. A successful
  process spawn without an immediate launch error is sufficient when no read-back capability exists.
  Remove only task-owned temporary launch files after the outcome is observed; never alter pre-existing
  `.vscode` files.
- On a successful launch operation without read-back, report exactly
  `branch=<branch>; worktree=<worktree>; ide_launch=passed; ready_in_new_window=true`. When exact
  provider read-backs are available, report
  `branch=<branch>; worktree=<worktree>; ide_window=passed; terminal=passed; ide_launch=passed` and
  set `ready_in_new_window=true`. Neither result claims terminal or cwd read-back when it was not
  observed. The result is still recorded separately from core verification.
- On an IDE launch-operation failure, preserve the created task and worktree and report exactly
  `branch=<branch>; worktree=<worktree>; ide_launch=failed; error=<exact-redacted-error>; ready_in_new_window=false`.
  An optional terminal or read-back failure after the IDE launch request is accepted does not revoke
  `ide_launch=passed`; record that optional failure separately with the same redaction boundary.
  Report the exact redacted launch error: before reporting it, redact credentials, token-like values, environment assignments,
  personal/customer data, and paths outside the exact worktree from provider diagnostics while
  preserving the provider, operation, exit/status, and sanitized message exactly. If safe redaction
  cannot be verified, use `error=launch-failure-diagnostics-withheld`. Never emit raw stderr;
  never claim that the user is ready in the new window after an IDE or terminal launch failure.
- An unavailable or failed IDE launch is terminal for the launch attempt, not for `init`. Record the
  non-passed `IDE launch` outcome separately in the `Initialization Record`, continue to `Verify`,
  and allow core initialization to report `Verification: passed` when its checkout/task checks
  succeed. A successful launch request may report `ready_in_new_window=true` without read-back;
  an unavailable or failed launch must not. This does not block core initialization.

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
- Do not run Open the New IDE Window during re-initialization; it must not create an additional IDE
  window for an already hydrated task.
- Report each rewritten value as `old -> new`, naming the field. A later phase that stopped on
  drift resumes from its first incomplete operation after this branch completes; nothing in this
  branch grants that phase any authority.

## Verify

- Gate this section's core readiness checks on the branch, worktree, task, and persisted core record:
  enter when the observed launch result is recorded separately and
  `Initialization Record.Verification: passed` confirms core initialization verification. The
  `IDE launch` field may be `passed`, `failed`, or `unavailable`; a passed value records accepted IDE
  launch, while
  `ready_in_new_window=true` still does not claim independent window, terminal, sentinel, or cwd
  read-back.
- If the post-checkout IDE/terminal launch failed or was unavailable, preserve and report the exact
  launch outcome, continue the remaining core verification, and report `verification=passed` only
  after core initialization checks succeed and only for the core initialization result. An
  unavailable or failed IDE launch does not block core initialization. A failed launch must never
  claim or retain `ready_in_new_window=true`; a successful launch request may claim it without
  independent read-back.
- Confirm the branch, worktree, and task path match the resolver output.
- Confirm mandatory fields and at least one acceptance test are complete.
- Confirm no unresolved instructional placeholder remains, including `Pending init` values in the
  `Initialization Record`.
- For a new task, confirm the IDE launch operation before reporting core readiness. Independent
  window, terminal, sentinel, and cwd read-back is optional and does not gate launch readiness.
- Confirm the `Task Flow` guidance remains present and names each supported lifecycle mode.
- Confirm the task checkout is on the resolved feature branch and report that it is ready for `spec`,
  including the exact next invocation: `Use $agent-task in spec mode for <task-path>.`
- Report `Resolved: branch=<branch>; worktree=<path>; task=<path>; verification=passed;
  ide_launch=<passed|failed|unavailable>; ready_in_new_window=<true|false>`.
