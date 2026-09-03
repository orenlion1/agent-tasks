# Initialization

Use this reference only for `init`.

## Agent Skills Prerequisites

Complete this fail-closed preflight before the Atlassian checks below and before creating or
opening a task draft. Every later phase routes through the `using-agent-skills` router; when the
platform is not installed for the agent in use, the lifecycle gates have nothing to route to and
the failure surfaces at the first routed phase instead of here.

- Require the `using-agent-skills` router in the current agent's skill catalog, for example with
  `npx skills list --global --agent <agent>`. Record the exact agent checked; an install for one
  agent is not evidence for another.
- Record the platform source and the version or revision the catalog reports. Later phases compare
  the live catalog against this record before following a routed skill under authority.
- Require the current session to discover it. A skill installed after the session started is not
  discoverable until the agent refreshes its catalog, so a catalog entry alone is not discovery
  evidence. When the entry exists but the session cannot discover it, report that the session must
  be restarted rather than that the platform is missing.
- Verify discovery only. Do not invoke the router during `init`: this mode stays outside the routed
  lifecycle, and its preflight proves the platform is reachable without entering it.
- Never vendor, copy, or inline a platform skill to work around a missing install, and never
  substitute a named specialist skill for the router.
- Treat a skill the repository's policy excludes as excluded, not missing. An excluded skill is not
  a preflight failure; record it and let later routing proceed without it.
- Apply the same update-versus-configuration rule as the Atlassian surfaces below. When remediation
  only needs to update an existing dependency through its current documented source, proceed with
  the update without another prompt, verify the resolved version, and rerun the full preflight.
  When it needs installation or configuration, prompt the user with the exact requirement and wait.

Stop before creating or opening `TASK.md` when the router is absent from the catalog or the session
cannot discover it. Report the agent checked, the unresolved skill, and this exact remediation
command: `npx skills add addyosmani/agent-skills --global --agent <agent> --yes`. Install the whole
catalog because the router selects specialist skills and depends on the platform's shared
references; installing only the router leaves it with nothing complete to route to. Never install
into an agent scope the user did not ask for.

## Atlassian Prerequisites

Complete this fail-closed preflight before creating or opening a task draft. Verify the one Jira
surface that every later phase will use; do not require a surface the host does not configure or
that no later phase consumes.

- Choose the surface in this order: the host's enabled Atlassian Rovo MCP connection (`atlassian`
  in Codex, the equivalent MCP entry in Claude Code, GitHub Copilot, or OpenCode) when one is
  configured; otherwise an authenticated `acli jira` client. Record the chosen surface in the task's
  `Initialization Record`; later phases perform every Jira read and write through it.
- For an MCP surface, discover its tools at runtime and make successful read-only
  `getAccessibleAtlassianResources` and `atlassianUserInfo` calls. Configuration or tool discovery
  alone is not authentication evidence. Require the Jira read and write tools later phases need.
- For the `acli` surface, require `acli jira auth status` to succeed. The `acli auth status` and
  `acli rovodev auth status` stores are separate; require them only when the host or chosen surface
  depends on them. Do not infer one login from another; record the exact failing command without
  printing account tokens or credential material.
- When the host is Rovo Dev, read `~/.rovodev/mcp.json` without printing headers or secrets, require
  an enabled `atlassian-native` entry, and validate it through the MCP protocol with successful
  `initialize` and `tools/list` calls.
- Check official updater or package-manager metadata for already installed prerequisite tools. When
  remediation only needs to update an existing dependency through its current documented source,
  proceed with the update without another prompt, verify the resolved version, and rerun the full
  preflight. Do not reinterpret a login, consent, endpoint change, or policy change as an update.
- When remediation needs installation or configuration, including a missing tool or MCP entry,
  authentication, credentials, legal consent, or organization enablement, prompt the user with the
  exact requirement and wait before changing state.

Stop before creating or opening `TASK.md` when the chosen surface fails. Report the failed surface
and its remediation, but never start an interactive login, accept legal terms, install TWG, or
weaken an organization policy without the requested user decision. `acli rovodev doctor --twg` is
a separate TWG diagnostic and does not replace surface validation.

## Draft the Task

- For a new task, create `docs/tasks/TASK.md` from `assets/TASK.md` before resolving task identity.
  Populate every structured requirement already supplied by the user. Never overwrite an existing
  draft or hydrated task; resume the compatible artifact instead, or re-initialize it when only its
  `Initialization Record` has drifted (see Re-initialize on Drift below).
- When the request already supplies every mandatory input listed under Inputs, do not open an
  editor; proceed to Resolve Identity.
- Otherwise, in an interactive session, open the draft or resumed task in the host's configured
  default text editor. Prefer `VISUAL`, then `EDITOR`; otherwise use the platform's waiting
  text-file opener. Quote the path and do not place task content in process arguments. Wait for
  the editor session to finish, then reread the saved file. If the opener cannot wait, pause until
  the user confirms the file is saved instead of validating an unfinished draft.
- In a non-interactive session with a mandatory input missing, stop and ask for the exact missing
  fields in one message; do not open an editor.
- Inspect dirty state before creating the draft. When the starting checkout contains unrelated
  work, create a task-owned temporary file named `TASK.md`, open that file, and later write its
  completed content into the resolved task worktree; leave the starting checkout unchanged.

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
- Report `Resolved: branch=<branch>; worktree=<path>; task=<path>; verification=passed`.
