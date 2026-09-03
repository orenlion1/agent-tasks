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
  starts, run the Agent Skills and Atlassian preflights concurrently with the editor session; do
  not synchronously wait for the editor before starting them. Retain handles for every task-owned
  job. Preflight output must not modify the open draft or expose credentials.
- Wait for both the editor and every concurrent preflight to finish before Resolve Identity. If the
  editor finishes first, reread the saved file and await the preflights. If the preflights finish
  first, await the editor. If the opener cannot report completion, pause until the user confirms
  the file is saved. If any preflight fails, preserve the saved draft and stop before identity
  resolution, checkout changes, or placeholder replacement. Join or terminate every task-owned
  job before returning. No task-owned background process may survive `init`.

## Agent Skills Prerequisites

Start this fail-closed preflight as soon as the editor opener is running. It is independent of the
Atlassian preflight, so run both concurrently while the user edits the draft. Every later phase
routes through the `using-agent-skills` router; without the platform installed for the agent in
use, the lifecycle gates have nothing to route to.

- Require the `using-agent-skills` router in the current agent's skill catalog, for example with
  `npx skills list --global --agent <agent>`, and require the current session to discover it: a
  skill installed after the session started is not discoverable until the catalog refreshes, so
  report "restart the session" rather than "platform missing" in that case. Record the exact agent
  checked; an install for one agent is not evidence for another.
- Record the platform source and the version or revision the catalog reports. Later phases compare
  the live catalog against this record before following a routed skill under authority.
- Do not invoke the router during `init`; verify discovery only. Never vendor, copy, or inline a
  platform skill to work around a missing install, and never substitute a named specialist skill
  for the router. Treat a skill the repository's policy excludes as excluded, not missing.
- Remediate under the update-versus-configuration rule stated in the Atlassian section below.

Stop before resolving task identity when the router is absent from the catalog or the session
cannot discover it. Preserve the draft, report the agent checked, the unresolved skill, and this
exact remediation command: `npx skills add addyosmani/agent-skills --global --agent <agent> --yes`.
Install the whole catalog because the router selects specialist skills and depends on the
platform's shared references; installing only the router leaves it with nothing complete to route
to. Never install into an agent scope the user did not ask for.

## Atlassian Prerequisites

Start this fail-closed preflight alongside the Agent Skills preflight while the user edits the
draft. Verify the one Jira surface that every later phase will use; do not require a surface the
host does not configure or that no later phase consumes. Rovo Dev is the preferred surface: when
the host is Rovo Dev, its native Atlassian MCP entry is the surface, and the alternatives below
exist for other hosts.

- Choose the surface in this order. Record the chosen surface in the task's `Initialization Record`;
  later phases perform every Jira read and write through it.
  1. When the host is Rovo Dev: its `atlassian-native` MCP entry. Read `~/.rovodev/mcp.json`
     without printing headers or secrets and require the entry to be present and enabled.
  2. On any other host: the host's enabled Atlassian Rovo MCP connection (`atlassian` in Codex,
     the equivalent MCP entry in Claude Code, GitHub Copilot, or OpenCode).
  3. Otherwise: an authenticated `acli jira` client.
- For either MCP surface, validate it through the protocol with successful `initialize` and
  `tools/list` calls, then make successful read-only `getAccessibleAtlassianResources` and
  `atlassianUserInfo` calls. Configuration or tool discovery alone is not authentication
  evidence. Require the Jira read and write tools later phases need.
- For the `acli` surface, require `acli jira auth status` to succeed. The `acli auth status` and
  `acli rovodev auth status` stores are separate; require them only when the host or chosen surface
  depends on them. Do not infer one login from another; record the exact failing command without
  printing account tokens or credential material.
- Check official updater or package-manager metadata for already installed prerequisite tools. When
  remediation only needs to update an existing dependency through its current documented source,
  proceed with the update without another prompt, verify the resolved version, and rerun the full
  preflight. Do not reinterpret a login, consent, endpoint change, or policy change as an update.
- When remediation needs installation or configuration, including a missing tool or MCP entry,
  authentication, credentials, legal consent, or organization enablement, prompt the user with the
  exact requirement and wait before changing state.

Stop before resolving task identity when the chosen surface fails. Preserve the draft and report
the failed surface and its remediation, but never start an interactive login, accept legal terms,
or weaken an organization policy without the requested user decision. `acli rovodev doctor --twg`
diagnoses the Rovo Dev installation, not the Jira surface, and does not replace this validation.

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
  platform source and version, Jira surface, and the verification result. Later modes stop when a
  value is missing or no longer matches the live host.
- If the target exists, compare identity and content before editing. Resume compatible work and
  stop on a conflict.

## Re-initialize on Drift

Re-initialization is the only recovery for a hydrated task whose `Initialization Record` no longer
matches the live host. It is a branch of `init`, selected when the request names `init` for an
existing hydrated task.

- Enter this branch only when the existing task's title, Epic, and resolved path match the
  request, every section other than the `Initialization Record` is complete, and the only
  mismatch is the record's platform or Jira-surface value against the live host. Any other
  difference is a conflict: stop and report it.
- Re-run every Agent Skills and Atlassian preflight above, including checks whose values have not
  changed.
- Rewrite only the drifted `Initialization Record` values from the new read-backs, and refresh the
  record's `Verification` result. Leave every other section byte-identical; never regenerate the
  requirements, the `Task Flow` guidance, the specification, or the plan.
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
