# agent-tasks Skills

`agent-task` runs the lifecycle; each hydrated TASK remains its durable state anchor.
`workflow-artifact-naming` independently resolves workflow names and locations.
`open-edit-close-execute` independently edits an existing input file, waits for its editor and
supplied checks, then automatically processes its saved requirements within the caller's authorized
scope. TASK, PROMPT, INTENT, and arbitrary input labels follow the same procedure.

The native plugin on main contains five skills.

- [`agent-task`](agent-task/SKILL.md): initialize, specify, plan, ticket, and ship a task through
  the agent-tasks lifecycle, or run those phases continuously.
- [`workflow-artifact-naming`](workflow-artifact-naming/SKILL.md): name and place TASK, SPEC, PLAN,
  REPORT, LOG and supporting artifacts without initializing a task or accessing external services.
- [`open-edit-close-execute`](open-edit-close-execute/SKILL.md): edit an existing input in a waiting
  editor and automatically process its saved requirements after caller-supplied checks, within
  the caller's authorized scope and without requiring a lifecycle or Jira.
- [`doc-storage`](doc-storage/SKILL.md) archives selected documents, logs and assets and verifies
  the stored bytes and modes.
- [`config-manager`](config-manager/SKILL.md) manages the private profiles that select a store.

## Document storage

Install both complete folders side by side. The native plugin includes both as of `0.2.40`. For a
per-skill Codex install, run both commands and start a new session.

```bash
npx skills add orenlion1/agent-tasks@0.2.49 --skill config-manager --global --agent codex --yes --copy
npx skills add orenlion1/agent-tasks@0.2.49 --skill doc-storage --global --agent codex --yes --copy
```

Confirm that the new session lists both skills. Release `0.2.39` still uses `external-docs`.
The new helper leaves `~/.config/agent-task/external-docs.json` untouched and never reads it.
To reuse a destination, explicitly set its full URL in `.settings` or the chosen profile. Existing snapshots
stay where they are.

1. Check the host schema with Config Manager. Here [config-manager.json](../config-manager.json)
   selects the [task template](agent-task/assets/TASK.md). In other repositories, include
   ``- Document storage: `<GitHub or Bitbucket repository URL or file URI>` `` in the
   `## Resources` section of the [selected host template](config-manager/references/profile-store.md#receiving-repository-configuration).
2. Ask Config Manager to set `DOCUMENT_STORAGE` in the `default` group of `.settings`, which
   covers the whole workspace without an `.env` file, or in a named profile. Releases through
   `0.2.44` need a named profile. Use a credential-free
   GitHub or Bitbucket Cloud repository URL, or a file URI such as `file:///Volumes/TeamArchive`
   for an existing directory outside Git worktrees. Preview the change, check the effective
   value, and keep [.env and .settings](config-manager/references/split-settings.md) private
   and ignored. Configuration alone transfers nothing.
3. Request a snapshot with the exact saved files, linked assets and, if one selects the
   destination, the profile.
   Follow the [storage procedure](doc-storage/references/storage.md). For example, archiving
   `docs/tasks/TASK-demo.md` from `service` creates `service/docs/tasks/TASK-demo.md`. Releases
   through `0.2.44` also need a dated task name, which adds a folder. Include `--slug demo` only when the parent
   log, child logs and log assets are in scope. Keep working files and private history local.
4. Verify hashes and modes at the destination. Repository archives use a separate checkout
   and protected pull request. Follow the [Agent Tasks merge rules](agent-task/references/shipping.md)
   and verify the merged revision. Report source and archive outcomes separately.
   Page publication requires its own request.

## Native plugin installations

The repository is a native Codex and Claude Code marketplace and an OpenCode V2 package. These
unqualified commands follow each host's current/default source rather than pinning a release. The
package shapes follow the official [Codex plugin](https://developers.openai.com/plugins/build/plugins),
[Claude Code marketplace](https://code.claude.com/docs/en/plugin-marketplaces), and
[OpenCode V2 plugin](https://opencode.ai/v2/docs/build/plugins) contracts.
The native `plugin/` distribution contains the allowlisted runtime files and skill folders; tests,
evaluations, maintenance skills and user-owned `workflow-artifact-naming.json` are excluded.
Generated local reference/helper snapshots let `agent-task` work without its sibling skill.

Release `0.2.49` packages all five skills. Historical `0.2.36` packages the lifecycle, naming and input-editor skills. Historical release `0.2.35` packages `agent-task`,
`workflow-artifact-naming`, and the earlier `task-open-edit-close`; it does not contain
`open-edit-close-execute`. Historical tag `0.2.34` packages `agent-task` and
`workflow-artifact-naming`; `0.2.30` contains only `agent-task`. After refreshing a cached install,
verify all selected catalog entries and runtime contents; version equality alone cannot establish
adoption.

### Codex

```bash
codex plugin marketplace add orenlion1/agent-tasks
codex plugin add agent-tasks@agent-tasks
codex plugin list --json --marketplace agent-tasks
```

Check the JSON list for the source revision's version, `installed: true`, and `enabled: true`.
After installing a revision containing the renamed skill, confirm in a new session
`$agent-tasks:agent-task`, `$agent-tasks:workflow-artifact-naming`, and
`$agent-tasks:open-edit-close-execute` in the actual catalog. Refresh the Git marketplace, or remove
the installed copy, with:

```bash
codex plugin marketplace upgrade agent-tasks
codex plugin remove agent-tasks@agent-tasks
```

**Historical evidence:** Codex CLI 0.153.4 was exercised with an isolated `CODEX_HOME`: it added the repository as a local
marketplace, installed `agent-tasks@agent-tasks`, reported version `0.2.0`, and exposed the packaged
`skills/agent-task/SKILL.md`. Start a new session before checking `/skills`.
On 2026-10-12, Codex CLI 0.162.1 was validated against plugin version `0.2.30`: install, removal and
reinstall succeeded, the installed files matched the source, and the catalog exposed
`agent-tasks:agent-task` and `agent-tasks:workflow-artifact-naming`. No model was invoked.

Codex catalog file locations may use a short skill-root alias. Form the path by concatenating the
expanded alias root with the entire listed suffix verbatim. Because both the marketplace and plugin
are named `agent-tasks`, the resulting cache path contains `agent-tasks/agent-tasks`; never
deduplicate those segments.

### Claude Code

```bash
claude plugin marketplace add orenlion1/agent-tasks
claude plugin install agent-tasks@agent-tasks
claude plugin list --json
```

The JSON list reports the installed plugin version. Update or remove it with:

```bash
claude plugin update agent-tasks@agent-tasks
claude plugin uninstall agent-tasks@agent-tasks
```

**Historical evidence:** Claude Code 2.1.263 was exercised with an isolated `CLAUDE_CONFIG_DIR`:
marketplace add, user-scope install and JSON read-back succeeded at version `0.2.0`.
On 2026-10-12, Claude Code 2.1.296 was validated against plugin version `0.2.30`: install, uninstall
and reinstall succeeded, the installed files matched the source, and `plugin details` listed
`agent-task` and `workflow-artifact-naming`. In a new native-plugin session, use
`/agent-tasks:agent-task`, `/agent-tasks:workflow-artifact-naming`, or
`/agent-tasks:open-edit-close-execute`.

### OpenCode

OpenCode V2 can install the repository directly with its npm-compatible Git source syntax:

```bash
opencode plugin add github:orenlion1/agent-tasks
opencode plugin list
opencode plugin update agent-tasks
opencode plugin remove agent-tasks
```

`opencode-plugin.mjs` registers the packaged skill IDs with the V2 `ctx.skill.transform` API and
current `Skill.Info.path` field. V2 uses `@agent-task`, `@workflow-artifact-naming`, and
`@open-edit-close-execute` mentions.
These [plugin commands](https://opencode.ai/v2/docs/plugins#manage) require V2's `opencode` binary.
**Historical evidence:** OpenCode 1.18.27 stable and its [plugin contract](https://opencode.ai/docs/plugins/)
did not expose that V2 skill-registration API; the supported stable fallback is the per-skill `npx skills` route in
[Install in OpenCode](#install-in-opencode). V2 package checks used a mocked host contract
and an isolated packed-package load. Treat package checks and actual host discovery as separate
evidence. On 2026-10-12, `@opencode/cli` 2.0.27 installed plugin version `0.2.30` from a pinned Git
revision and discovered both skills it then packaged; no model was invoked.

## Install in Codex

Install the skill globally for Codex with the open `skills` CLI:

```bash
npx skills add orenlion1/agent-tasks --skill agent-task --global --agent codex --yes
npx skills add orenlion1/agent-tasks --skill workflow-artifact-naming --global --agent codex --yes --copy
npx skills add orenlion1/agent-tasks@0.2.49 --skill open-edit-close-execute --global --agent codex --yes --copy
```

To inspect the available skills before installing:

```bash
npx skills add orenlion1/agent-tasks --list
```

The installer discovers each selected `skills/<name>/SKILL.md` from the GitHub repository and installs it in
Codex's global skill scope. It does not depend on keeping a local clone at a fixed path.

Start a new Codex session after installation so its skill catalog is refreshed. Use `/skills` to
confirm selected entries, then invoke standalone `$agent-task`, `$workflow-artifact-naming`, or
`$open-edit-close-execute`.

### Verify the installation

Confirm that the CLI lists the skill in Codex's global scope:

```bash
npx skills list --global --agent codex
```

The output should show each selected skill. Confirm actual skill discovery in a new session with `/skills`.

## Install in Claude Code

Install the skill globally for Claude Code with the same `skills` CLI:

```bash
npx skills add orenlion1/agent-tasks --skill agent-task --global --agent claude-code --yes
npx skills add orenlion1/agent-tasks --skill workflow-artifact-naming --global --agent claude-code --yes --copy
npx skills add orenlion1/agent-tasks@0.2.49 --skill open-edit-close-execute --global --agent claude-code --yes --copy
```

The installer discovers each selected folder under `skills/` and places it in Claude Code's global
scope. Start a new session, then use standalone `/agent-task`, `/workflow-artifact-naming`, or
`/open-edit-close-execute`.

### Verify the installation

```bash
npx skills list --global --agent claude-code
```

The output should show each selected skill for Claude Code.

## Install in GitHub Copilot

Install the skill globally for GitHub Copilot with the same `skills` CLI:

```bash
npx skills add orenlion1/agent-tasks --skill agent-task --global --agent github-copilot --yes
npx skills add orenlion1/agent-tasks --skill workflow-artifact-naming --global --agent github-copilot --yes --copy
npx skills add orenlion1/agent-tasks@0.2.49 --skill open-edit-close-execute --global --agent github-copilot --yes --copy
```

The installer places the skill in GitHub Copilot's global skill scope. Start a new Copilot agent
session after installation so it discovers the skill.

### Verify the installation

```bash
npx skills list --global --agent github-copilot
```

The output should show each selected skill for GitHub Copilot.

## Install in OpenCode

Install the skill globally for OpenCode with the same `skills` CLI:

```bash
npx skills add orenlion1/agent-tasks --skill agent-task --global --agent opencode --yes
npx skills add orenlion1/agent-tasks --skill workflow-artifact-naming --global --agent opencode --yes --copy
npx skills add orenlion1/agent-tasks@0.2.49 --skill open-edit-close-execute --global --agent opencode --yes --copy
```

The installer places the skill in OpenCode's global skill scope. Start a new OpenCode session after
installation so it discovers the skill.

### Verify the installation

```bash
npx skills list --global --agent opencode
```

The output should show each selected skill for OpenCode.

## Copy or use open-edit-close-execute

Pin to `0.2.49` or a verified containing commit, choosing the required host. `main` can change at any time.
Historical release `0.2.35` contains `task-open-edit-close`, not `open-edit-close-execute`:

```bash
npx skills add orenlion1/agent-tasks@0.2.49 --skill open-edit-close-execute --global --agent codex --yes --copy
npx skills add orenlion1/agent-tasks@0.2.49 --skill open-edit-close-execute --global --agent claude-code --yes --copy
npx skills add orenlion1/agent-tasks@0.2.49 --skill open-edit-close-execute --global --agent github-copilot --yes --copy
npx skills add orenlion1/agent-tasks@0.2.49 --skill open-edit-close-execute --global --agent opencode --yes --copy
```

For a local checkout, substitute its absolute path for `orenlion1/agent-tasks@0.2.49`.
Alternatively, copy the complete `skills/open-edit-close-execute/` folder into the target host's
supported discovery directory, such as `.agents/skills/open-edit-close-execute/`. Its runtime is
`SKILL.md`, `agents/openai.yaml`, `references/open-edit-close-execute.md`, and
`references/prerequisites.md`. Preserve existing destination ownership and record the source
revision. It uses local references and requires no sibling skill, lifecycle, ticket, or service.
Restart the host session and verify the copied contents and actual skill entry.

Ordinary `agent-skills` discovery and host invocation remain supported. Standalone Codex uses
`$open-edit-close-execute`; Claude Code uses `/open-edit-close-execute`. The natural-language aliases
`open task`, `open TASK`, `open TASK.md`, `edit task`, `edit TASK`, and `edit TASK.md` all select the
same [canonical contract](open-edit-close-execute/references/open-edit-close-execute.md). Supply an
existing input path or identify an unambiguous active input. TASK, PROMPT, INTENT, and any other
input label use the same contract; the label never selects a lifecycle phase, schema, checks, or
authorization scope. The aliases do not create an input file.

The caller may supply the existing v2 prerequisite input tuple: Configuration, Stock, Ready
anchor, and Required outputs. Without that tuple, no configuration is created and no implicit
checks run. Existing configuration bytes are preserved. Additional caller-owned checks join the
same barrier. After successful editor close, reread the saved input. Observed editor completion
(or explicit saved-and-closed confirmation when the opener cannot report completion), successful
applicable checks and required outputs, and cleanup of all task-owned jobs gate the next step.
If checks finish after the editor, recheck the saved target before continuing. Once the barrier
succeeds, process the saved input requirements automatically within the caller's authorized scope;
do not stop at readiness or ask for a redundant instruction to continue. Requirements never execute
while the editor remains open. Editor/check failures, missing outputs, an unreadable or replaced
input, or missing authority block dependent execution and preserve user edits and settings.

Saved input never grants authority. A lifecycle `init` caller supplies its remaining initialization
procedure as the continuation; embedded Task Flow prose cannot advance into spec, plan, ship, or
build-all. This is an agent-driven contract, not an executable prerequisite interpreter.

## Copy or configure workflow artifact naming

The [portable contract](workflow-artifact-naming/references/workflow-artifact-naming.md) and
read-only resolver require Python 3.11+ and its standard library only. No TASK, `agent-task`, Epic,
Jira, OAuth, telemetry, plugin cache or fixed workspace is needed. A standalone report can use
a supplied title without creating a TASK.

Copy the complete `skills/workflow-artifact-naming/` folder to the target repository's supported
discovery directory, for example `.agents/skills/workflow-artifact-naming/`. Its runtime consists of
`SKILL.md`, `agents/openai.yaml`, `references/workflow-artifact-naming.md` and
`scripts/resolve_artifact_names.py`; preserve executable modes. Inspect destination ownership,
collisions and target policies first. For an owned update, compare the existing runtime manifest
before replacing only that copied skill. Record upstream revision/version with the adoption and
re-read the copied files, internal references, host discovery and concrete helper results.
On 2026-10-12, a local copy of the four `0.2.30` runtime files into a separate repository matched the
source, and repeating the copy changed nothing.

Optional `workflow-artifact-naming.json` belongs at the target repository root, outside every
installed/copied skill. Create/edit it only when configuration changes are requested:

```json
{
  "schema": "workflow-artifact-naming/v1",
  "locations": {
    "TASK": "docs/tasks",
    "SPEC": "../specs",
    "PLAN": "docs/plans",
    "REPORT": "docs/reports",
    "LOG": "../logs"
  }
}
```

Resolution uses **explicit destination > configured type directory > built-in default**. Absent
configuration/keys keep TASK `docs/tasks`, SPEC `docs/specs`, PLAN `docs/plans`, REPORT `docs/reports`
and LOG `logs`. For target `/workspace/service`, the example puts SPEC in `/workspace/specs` and
LOG in `/workspace/logs`; caller cwd and skill location do not affect resolution. Approved sibling
roots retain ownership, case-collision, symlink and write-authority checks. Child logs and LOG
assets use the same effective LOG root; indexes use verified repository-relative `../` paths,
and Markdown links are relative to their containing document.

Copy, install, update, reinstall and reinit preserve configuration bytes/effective choices, target
instructions, historical artifacts and unrelated work. Missing keys inherit without backfill;
malformed settings are preserved and block dependent work even with an explicit destination.
Do not install default configuration, migrate names or silently change an approved root.

From the copied skill folder, set `TARGET_REPOSITORY_ROOT` to the existing target's absolute path:

```bash
python3 scripts/resolve_artifact_names.py \
  --repository-root "$TARGET_REPOSITORY_ROOT" \
  --title 'Scheduled Maintenance' --type REPORT
python3 scripts/resolve_artifact_names.py \
  --repository-root "$TARGET_REPOSITORY_ROOT" --locations
```

The commands emit JSON paths/provenance and create no files or directories. Read-only resolution
is distinct from authorized artifact creation. Naming advice does not authorize writes or renames;
explicit renames require scoped ownership/collision/reference checks and preserve frozen evidence.

## Install or Refresh the Latest Skill

Installation copies `skills/agent-task` into the selected agent's skill directory. Run the ordinary
install command again whenever you want the current default-branch version or need to repair an
edited or incomplete copy:

```bash
npx skills add orenlion1/agent-tasks --skill agent-task --global --agent claude-code --yes
```

The installer replaces the installed directory instead of merging into it: the summary reports that
it `overwrites` that agent's copy, and a file that exists only in the installed copy does not
survive the replace. Substitute `codex`, `github-copilot`, or `opencode` for the agent you run —
one agent per command, and reinstalling one agent's copy leaves every other agent's copy untouched.
The prerequisite configuration lives at `~/.config/agent-task/prerequisites.md`, outside every
installed copy. The first `init` seeds a missing file from the packaged stock configuration.
Afterward it survives a reinstall: installing never overwrites, merges, or resets the persistent
configuration; it only refreshes the packaged stock file.
Likewise, none of the skills installs or resets target-owned `workflow-artifact-naming.json`. Select
`--skill workflow-artifact-naming --copy` to refresh that independent runtime, while preserving the
target configuration; installation of one skill does not require the other.

### Pin and identify a release

Append a Git tag to the repository source when you need a deterministic release instead of the
current default branch:

```bash
npx skills add orenlion1/agent-tasks@0.2.49 --skill agent-task --global --agent claude-code --yes
npx skills add orenlion1/agent-tasks@0.2.49 --skill workflow-artifact-naming --global --agent claude-code --yes --copy
npx skills add orenlion1/agent-tasks@0.2.49 --skill open-edit-close-execute --global --agent claude-code --yes --copy
```

The `agent-task` frontmatter carries `version: "0.2.49"`. On main, the other four skills
keep their upstream metadata under [the Workflow Skills lock](../policy/skill-sync/workflow-skills.json).
Confirm the lifecycle version by reading its `SKILL.md` at the installed path reported by `npx skills list`. The repository's
[`VERSIONING.md`](../VERSIONING.md) explains tag validation, the release gate, and which other host
installers can or cannot pin a ref.
Historical `0.2.35` includes `agent-task`, `workflow-artifact-naming`, and `task-open-edit-close`.
Install `open-edit-close-execute` from `@0.2.49`, `@main`, or a verified containing commit;
the renamed skill is absent from `0.2.35`. Historical `0.2.34` lacks the editor
skill, and the earlier `0.2.30` tag also lacks `workflow-artifact-naming`.
Confirm the selected tag and installed contents rather than inferring release identity from metadata.

### Install from a local clone

To install a clone's working tree, including changes that are not pushed yet, pass its absolute
path instead of the repository slug:

```bash
npx skills add /absolute/path/to/agent-tasks --skill agent-task --global --agent claude-code --yes
npx skills add /absolute/path/to/agent-tasks --skill workflow-artifact-naming --global --agent claude-code --yes --copy
```

`npx skills list --global --agent claude-code` then reports `Source: local` for `agent-task`. A
local-path install records no entry in the CLI's `~/.agents/.skill-lock.json`, so `npx skills
update` has no source to track it by and will not refresh it. Use this to try local edits, and
install from the published repository once those edits are merged.

### `update` does not repair a drifted copy

```bash
npx skills update agent-task --global --yes
```

`update` compares the source recorded at install time against the remote repository, not the
installed files against their source. When the remote has not changed it reports `All global skills
are up to date` and leaves an edited or partially written copy exactly as it is. Use `update` to
pick up new commits; use a reinstall to make an installed copy match its source again.

### Reset an installed copy

To remove the install before recreating it — for example when the agent still resolves a skill the
CLI no longer lists — remove it, then add it back:

```bash
npx skills remove agent-task --global --agent claude-code --yes
npx skills add orenlion1/agent-tasks --skill agent-task --global --agent claude-code --yes
```

### Verify the reinstall

List the install, then compare its contents against this repository's source from the repository
root:

```bash
npx skills list --global --agent claude-code
diff -r -x __pycache__ skills/agent-task ~/.claude/skills/agent-task \
  && echo "installed copy matches this repository"
```

`~/.claude/skills/agent-task` is Claude Code's install path; take the path for another agent from
its row in `npx skills list`. The `-x __pycache__` exclusion drops the byte-code directories that
running the skill-local test suite leaves in the source tree; the installed copy never carries
them. Comparing against a clone that is behind `main` proves only that the two agree, so fetch
first when the published source is what you mean to match. Start a new session afterwards: a
reinstalled skill is not in a running session's catalog until the agent refreshes it.

**Historical evidence:** the local-copy path and content comparison were exercised with `skills` CLI 1.5.25 against the
`codex` target on macOS. The same commands are documented for the other agents but were not
separately exercised.
The 2026-10-12 host and portable-copy validation covered plugin version `0.2.30`; historical receipts
do not establish the current three-skill install.

## Uninstall

Remove the global skill from a specific agent with its matching command:

```bash
# Codex
npx skills remove agent-task --global --agent codex --yes

# Claude Code
npx skills remove agent-task --global --agent claude-code --yes

# GitHub Copilot
npx skills remove agent-task --global --agent github-copilot --yes

# OpenCode
npx skills remove agent-task --global --agent opencode --yes
```

This removes the installed skill from the selected agent without deleting this repository's
`skills/agent-task` source directory. Restart the selected agent afterward so it refreshes its skill
catalog.

## How the router is invoked

Every routed phase invokes the `using-agent-skills` router through the host's own skill syntax:
`$agent-skills:using-agent-skills` in Codex and `/using-agent-skills` in Claude Code,
GitHub Copilot CLI, and OpenCode. The contracts name the router, not one host's syntax. `init` records the
platform source and version in the task's `Initialization Record`, and later phases compare the
live catalog against it before following a routed skill under mutation authority.

Each routing request names only the task, current phase, required outcome, artifact path, and
phase-specific boundary. It does not paste upstream workflow instructions or ask the router to
re-decide Agent Tasks authority. `build-all` issues a fresh request at each phase boundary instead
of carrying a stale routing decision forward.

Before accepting a new or resumed specification or plan, apply the
[visualization gate](agent-task/references/visualization-gate.md). For example, a retrying
checkout needs a diagram showing what the customer sees after a timeout and how recovery
is verified. A wording-only change can record why no diagram is needed.

## Configure Prerequisites

`~/.config/agent-task/prerequisites.md` is the only prerequisite source that `init` executes. When
no filesystem entry exists at that path, `init` copies the packaged
[`agent-task/assets/prerequisites.md`](agent-task/assets/prerequisites.md) stock configuration there
with a no-clobber write. Once the external file exists, edit it directly to add, remove, reorder, or
change checks; the installed stock file is no longer part of execution.

The file uses schema `agent-task-prerequisites/v2`. Each level-two `Prerequisite: <id>` block has a
stable prerequisite ID and declares `After`, `Provides`, and `Applies when`. `After` creates the
dependency graph, and independent eligible blocks run concurrently. The platform and Jira values
listed as required by initialization must retain one applicable provider. The top-level
[configuration example](../README.md#configure-initialization-prerequisites) is ready to append.

The generic [execution contract](agent-task/references/prerequisites.md) rejects an unknown schema,
duplicate or missing IDs, output conflicts, missing dependencies, applicability gaps, and cycles
before any check runs. Configuration can change checks but cannot grant authority, select another
lifecycle mode, or weaken repository or global policy.

The external file survives a reinstall and is never overwritten, merged, or reset. Reinstalling only
refreshes the packaged stock configuration, so an existing configuration does not receive new stock
checks implicitly; reconcile them manually only when you intend to change local policy.

The stock block ID `jira-surface` identifies the current Jira implementation. Its
`ticket-surface` output is the provider-neutral lifecycle capability, and successful initialization
records the chosen provider as `Ticket surface`. For an existing persistent block that still
provides `jira-surface`, change only its `Provides` value to `ticket-surface`, retain the
`jira-surface` ID, keep its Jira-specific body, and rerun `init`. The lifecycle never edits the
persistent file for you during installation or reinstall.

## Configure Ticket Statuses

`~/.config/agent-task/ticket-statuses.md` maps stable lifecycle event IDs to the exact status names
used by the configured ticket system. On the first planning or shipping operation, the lifecycle
copies the packaged [`agent-task/assets/ticket-statuses.md`](agent-task/assets/ticket-statuses.md)
stock file there with an exclusive no-clobber write. Edit only the persistent file afterward.

The stock mapping preserves `To Do`, `In Progress`, `Blocked`, `In Review`, and `Done`, with
`pull-request-opened` set to `Required: true`. A team whose review state is named `Pull Request`
can set that as the target. The event IDs and merge, deployment, authority, and read-back gates
remain fixed; the review target is evaluated when code review begins and after pull-request
read-back.

The persistent configuration is never overwritten, merged, reset, refreshed, or implicitly
migrated by installation, update, or reinstall. The generic
[`ticket-statuses.md`](agent-task/references/ticket-statuses.md) contract validates the entire file
before inventory or ticket mutation and fails closed on unknown schemas, missing events, invalid
fields, or unavailable required targets. An existing persistent file with `Required: false`
therefore stays optional. To adopt the new default, edit only the `pull-request-opened` block and
set `Target` to `In Review` and `Required` to `true`.

## Code Review Ownership

Agent Tasks performs local five-axis review and follows repository CI, branch protection, and
pull-request review rules. It does not dispatch Copilot review or impose a separate submitted-review
gate. Existing `~/.config/agent-task/review-surfaces.md` files are ignored and need no migration.

## Validate Playwright Readiness

**Mandatory frontend quality gate.** Initialization prepares the toolchain; implementation still
requires distinct frontend-unit and Playwright end-to-end layers, with both CI results
merge-blocking through the repository's normal controls. One layer never substitutes for the
other.

The stock `playwright` prerequisite applies only when the saved task changes a browser frontend
application or package. It requires that repository to declare its Playwright test dependency and
browser projects, then installs through the declared package manager and verifies the
repository-local runner and browser binaries. Configuration, scripts, and coverage remain work for
the implementation gate, allowing the task itself to introduce a repository's first suite.
Backend-only and documentation-only tasks record the block as not applicable and do not install
Playwright.

For an npm repository using all configured Playwright projects, the official baseline is:

```bash
npm ci
npx playwright install --with-deps
npx playwright --version
npx playwright install --list
```

Use the repository's package manager and only its configured browser projects when they differ.
The Playwright documentation covers [installation](https://playwright.dev/docs/intro),
[browser binaries](https://playwright.dev/docs/browsers), and
[continuous integration](https://playwright.dev/docs/ci). Existing persistent prerequisite
configurations do not receive this stock block automatically; reconcile
`~/.config/agent-task/prerequisites.md` deliberately when adopting the new gate.

## Migrate a legacy prerequisite configuration

The former `agent-task-prerequisites/v1` format represented only a user customization layer. An
existing v1 file remains untouched during installation, update, and reinstall, so `init` fails
closed on its unsupported schema instead of guessing how to reinterpret it.

Migrate manually: start a separate draft with the current
[`agent-task/assets/prerequisites.md`](agent-task/assets/prerequisites.md)
`agent-task-prerequisites/v2` stock configuration, carry forward the intended custom blocks without
the legacy layer or operation fields, validate IDs, dependencies, and required-output providers,
and replace the persistent file only when the draft is complete. The lifecycle never performs that
replacement for you.

## Validate Agent Skills Dependencies

The stock `agent-skills-platform` prerequisite requires the
[`agent-skills`](https://github.com/addyosmani/agent-skills) platform: every
lifecycle phase after `init` routes through the `using-agent-skills` router. As soon as `init`
opens `TASK.md`, it checks for that router concurrently with the Jira preflight. A missing platform
preserves the draft but blocks identity resolution, branch creation, and later routed phases.

Confirm the router is installed for the agent you use:

```bash
npx skills list --global --agent codex | grep using-agent-skills
```

Substitute `claude-code`, `github-copilot`, or `opencode` for the agent you run. An install for one
agent is not an install for another. If the router is missing, install the whole platform for that
agent:

```bash
npx skills add addyosmani/agent-skills --global --agent codex --yes
```

Install the whole catalog, not individual skills. The router selects among the other skills, so a
router installed alone has nothing to route to, and a per-skill install also omits the repository's
shared `references/` directory — which is where the Definition of Done that `using-agent-skills`
cites lives.

Start a new session afterwards. A skill installed after a session started is not discoverable until
the agent refreshes its catalog, so an entry that lists but does not resolve means restart the
session rather than reinstall the skill.

## Validate Atlassian Dependencies

The stock `jira-surface` prerequisite provides `ticket-surface`, verifies the one Jira surface
every later phase will use, and records the chosen provider as `Ticket surface` in the task's
`Initialization Record`. The check runs while the draft is open; a failure preserves that draft
but blocks identity resolution and checkout changes. Rovo Dev is the preferred surface. `init`
chooses, in order: on a Rovo Dev host, its native `atlassian-native` MCP entry; on
any other host, the enabled Atlassian Rovo MCP connection (`atlassian` in Codex, the equivalent MCP
entry in Claude Code, GitHub Copilot, or OpenCode); otherwise an authenticated `acli jira` client.
It does not require a surface the host does not configure.

Diagnose the surface you expect `init` to choose:

```bash
# Rovo Dev host (preferred)
jq -e '.mcpServers["atlassian-native"] | type == "object" and ((.disabled // false) == false)' \
  ~/.rovodev/mcp.json >/dev/null

# MCP connection on another host (Codex example)
codex mcp get atlassian

# acli surface
acli jira auth status
```

These commands prove configuration and CLI authentication, but configuration alone is not enough.
For either MCP surface the skill validates the protocol with `initialize` and `tools/list`, then
makes read-only `getAccessibleAtlassianResources` and `atlassianUserInfo` calls and requires the
Jira read and write tools later phases need. The `acli auth status` and `acli rovodev auth status`
stores are separate from `acli jira auth status` and are required only when the host or chosen
surface depends on them. Resolve a failed login interactively with the matching `acli ... auth
login` command; the skill reports the command but does not run it, accept legal terms, or change
organization policy. `acli rovodev doctor --twg` diagnoses the Rovo Dev installation, not the Jira
surface.

When official updater or package-manager metadata says to update an existing dependency, `init`
uses that dependency's current documented source and will proceed with the update without another
prompt. It verifies the resulting version and repeats the whole preflight. If remediation requires
installation or configuration — such as adding a missing command or MCP entry, authenticating,
supplying credentials, accepting legal terms, or enabling organization access — the skill must
prompt the user and wait. Login, consent, endpoint, and policy changes are configuration, not
updates.

## Lifecycle Modes

| Lifecycle stage | Skill mode | Primary outcome |
| --- | --- | --- |
| Initialize defect or enhancement | `init` | Branch, worktree, `docs/tasks/TASK-{slug}.md`, and its Initialization Record |
| Create specification | `spec` | `docs/specs/SPEC-{slug}.md` |
| Create plan and tickets | `plan` | `docs/plans/PLAN-{slug}.md` and, when authorized, verified Jira inventory |
| Ship the plan | `ship` | Ticket execution through protected merge, configured deployment, exact-revision live read-back, and Jira closure |
| `spec`, `plan`, and `ship` continuously | `build-all` | Resumable execution of `spec`, `plan`, and `ship` |
| Analyze an existing task log | `timing-analysis` | Shared full report and charts, independent of delivery |

The `spec`, `plan`, `ship`, and `build-all` modes append to the task's exact Markdown
`logs/LOG-{slug}.md` file. Each record contains all user-visible agent feedback and nested skill
invocations. Initialization does not create or update this log, keeping task setup independent of
the logging path.
The file excludes raw tool calls and results, hidden reasoning, and non-agent messages, and redacts
protected information. Starting at `ship`, or at the first verified child Jira key under a direct
`build-all` invocation, the same turn is projected to
one logical Jira comment per turn and corresponding ticket. It records a last-activity timestamp.
It also carries the exact resume invocation, letting Jira readers follow an active turn or recognize
that a stale In Progress turn may need to be resumed. See
[`references/turn-logging.md`](agent-task/references/turn-logging.md).

### 1. Initialize a task

Provide the mandatory task fields and any known optional fields:

```text
Use $agent-task in init mode.

Title: Scheduled Maintenance
Problem: Maintenance details are not visible to users.
Acceptance tests:
- Users can open the maintenance navigation item.
- Users can see the configured maintenance-window details.
Jira project: Example Project (DEMO)
Epic: Maintenance Window
Affected repositories: example-service
```

`init` prepopulates every supplied field, immediately opens `docs/tasks/TASK.md` in your configured
default editor, materializes the persistent prerequisite configuration when missing, and runs the
configured Agent Skills and Jira preflights concurrently while you edit. It waits
for both the editor and the checks, then rereads the saved draft, resolves the title slug and Epic
identifier independently, establishes the feature checkout, replaces template placeholders, writes
the normalized task artifact, and fills the Initialization Record from verified read-backs. The
record separates core `Verification` from the observed optional `IDE launch` outcome. After the
checkout is read back, the configured IDE integration opens a separate IDE window rooted at the
resolved feature worktree and opens a terminal in that same worktree when its documented terminal
operation is available. IDE launch support excludes IDE window/terminal read-back, including identity,
terminal start, readiness sentinel, and cwd: any
configured IDE (VS Code, Zed, Cursor, or another) may receive the launch request without a read-back
provider. Read-back is optional and does not gate IDE launch; an accepted launch records
`ide_launch=passed; ready_in_new_window=true`, which means the request was accepted rather than that
window or terminal details were independently read back. If the launch operation is unavailable or
fails, preserve the checkout and record `ide_launch=unavailable` or `ide_launch=failed` with
`ready_in_new_window=false`. The completion report includes the exact task path and `spec` invocation
so the next stage can start without reconstructing task identity.

### 2. Create the specification

```text
Use $agent-task in spec mode for docs/tasks/TASK-scheduled-maintenance.md.
```

### 3. Create the plan and Jira inventory

```text
Use $agent-task in plan mode for docs/tasks/TASK-scheduled-maintenance.md.
```

Planning does not imply Jira-write authority. Add that authority explicitly when Jira issues should
be created or updated:

```text
Use $agent-task in plan mode for docs/tasks/TASK-scheduled-maintenance.md. Create or update the Jira
Epic and child tickets, then persist verified read-back evidence in the plan.
```

### 4. Ship the plan

```text
Use $agent-task in ship mode for docs/tasks/TASK-scheduled-maintenance.md.
```

This mode follows the repository lifecycle ticket by ticket. Calling `ship` directly — naming the
mode in the instruction, as above — grants the bounded Jira-write, commit, push, protected-merge,
configured release and deployment, and exact-revision live-verification authority required for the
configured Epic, current Ticket Inventory, task-owned branches, and evidence updates. The skill
proceeds without asking for separate authority. A request that merely uses the verb ("ship the
change") names no mode; it is an inferred mode at most and grants nothing, and the skill says which
instruction would grant the authority before it stops. This does not bypass credentials, required
reviews, checks, branch protection, or repository policy; a merge requires a base branch with
protection or required checks.

As soon as the turn acts on a ticket, its live Jira projection starts In Progress and is refreshed
before each reader-visible status update. A normally completed, blocked, or degraded turn closes
the projection explicitly; an abruptly halted session leaves the last timestamp and resume command
visible instead of claiming a terminal outcome.

## Run the Continuous Flow

Use `build-all` after initialization to run specification through deployment verification in order:

```text
Use $agent-task in build-all mode for docs/tasks/TASK-scheduled-maintenance.md.
```

Calling `build-all` directly grants the bounded Jira-write, commit, push, protected-merge,
configured release and deployment, and exact-revision live-verification authority required to run
the complete lifecycle without another authority prompt. Explicit limits in the instruction narrow
that grant. For example, this request intentionally stops after protected merge:

```text
Use $agent-task in build-all mode for docs/tasks/TASK-scheduled-maintenance.md. Commit the focused
changes, push them, raise and merge the protected PR, but do not deploy.
```

Without such a limit, `build-all` continues through the repository-configured release path and live
read-back. It never supplies credentials, billing, independent approval, a protection bypass, or an
unapproved local deployment fallback.

The local turn log covers the complete `build-all` invocation. Its live Jira projection begins at
the first verified child Jira key, which normally appears during planning, and is initialized
before the next user-visible feedback. That initial projection backfills every eligible same-turn
feedback message and ordered skill invocation, including the specification and planning events,
and goes to the active child ticket only; parent-specific status or evidence events are projected
to the parent separately. A phase without a verified key or Jira-write authority stays file-only
and records the exact unprojected gap. A closing terminal summary supplements the event stream
rather than replacing earlier events.

Run the same complete report independently on an existing log or matching task:

```text
Use $agent-task in timing-analysis mode for logs/LOG-simplify-modes.md
Use $agent-task in timing-analysis mode for docs/tasks/TASK-scheduled-maintenance.md
```

Standalone needs no specification, plan, Jira inventory, or completed delivery. It grants local
analysis/log/chart writes and verified asset indexing in an existing matching task only. It never
starts delivery or grants ticket, commit, push, merge, release, or deployment authority. A direct log
can be analyzed without a task artifact; the report lists its verified assets. The
[standalone entry](agent-task/references/standalone-timing-analysis.md) and automatic closure call
one [full agent-executed processor](agent-task/references/analysis-processing.md), including the
selected Gantt/sequence views, local usage, and render/byte verification. The Python
chart renderer alone does not produce that full report. Ordinary reruns preserve frozen reports
and assets; an explicit user request can refresh derived presentation or enrichment while preserving
the original cutoff and raw bytes. New raw analysis invocation events still append.

Task-wide Timing Analysis is enabled by default. End-to-end Gantt timeline and Evidence-driven
sequence are the two default views; every other graph/analytic defaults disabled. Only once every planned ticket completes,
`ship` and `build-all` save one `## Timing Analysis` before the first raw `## Turn:` and its
analytics prelude. Existing reports move intact without duplication or recalculation; raw records
remain byte-for-byte unchanged. The Mermaid views use explicit timestamps, with elapsed time kept
distinct from tool runtime, unobserved gaps labeled, and every block render-tested before it lands.
The Gantt keeps separate observed lifecycle and ticket lanes, PR-open to merge or closure intervals,
Jira Done milestones, and the frozen cutoff, with exact endpoint sources beside the chart. Label every backfilled or estimated mode start as an
upper bound on duration.

At that Batch Closure boundary or standalone entry, the absent `~/.config/agent-task/timing-analysis.md` is seeded from
[`assets/timing-analysis.md`](agent-task/assets/timing-analysis.md) using an exclusive no-clobber
create and exact read-back. Existing user configuration is never overwritten by installation,
update, or reinstall. To disable the task-wide bake, edit the persistent file to contain:

```markdown
# Timing Analysis

Schema: `agent-task-timing-analysis/v1`

- **Enabled:** `false`
```

Before the first closure, create `~/.config/agent-task/` and the file with that complete example
if you want to opt out. To re-enable, change only the field to:

```markdown
- **Enabled:** `true`
```

`Enabled` does not disable raw turn logging or the per-turn `## Analytics Prelude`. A valid false
records an explicit bake skip; the prelude retains required metadata while all effective views
and usage collection are disabled. Changing the setting never removes an existing bake,
duplicates it, or reopens a completed task.

Use the shared [configuration resolver](agent-task/scripts/resolve_timing_analysis_config.py) for
task-wide, per-turn, automatic, and standalone selection. The two retained fields are:

```markdown
- **End-to-end Gantt timeline Enabled:** `true`
- **Evidence-driven sequence Enabled:** `true`
```

Stock explicitly disables Copilot Request-to-Review Latency, Review Feedback Loop, Timing Totals,
Per-Mode Model Usage, Skill Invocation Charts, and all R1–R10 prelude views. An existing explicit
view choice overrides its schema default; `Enabled: false` overrides every view. Disabled views
trigger no generation or enrichment. If every effective view is false, the resolver also disables
usage collection. The complete flag/default map lives in the
[timing policy](agent-task/references/timing-analysis.md).

Existing v1 files with only `Enabled`, or with an optional `AgentO11y Enabled` boolean, remain
valid byte-for-byte. Omitted view fields use schema defaults without layering stock over the file.
The legacy AgentO11y field is validated compatibility metadata; either boolean value has no timing
effect, and its absence resolves to null. Init and per-turn reads validate configuration without
creating it. Init performs no timing telemetry diagnostics, transcript discovery, or enrichment;
the editor and required configured prerequisites retain their existing gates.

An explicit user choice to apply the two-view selection uses the resolver's
`--apply-two-view-selection` operation. It preserves `Enabled`, the legacy field, unrelated bytes,
and an explicit false for either retained view; it adds missing retained flags as true and adds or
sets every other view false. It checks for concurrent changes, writes atomically, validates an
exact read-back, and is idempotent. Automatic reads, installations, and upgrades never apply this
edit. Invalid/unreadable policy blocks init before identity resolution and analytics/closure
without falling back to stock; raw logging continues.

Enabled usage comes from the metadata-only [local collector](agent-task/scripts/collect_local_usage.py)
for Codex and Claude Code. Private transcripts are read-only and need no AgentO11y/Grafana
authentication, network access, export tenant, or telemetry context. The collector admits exact
task/turn identities and positively proven parent-child activity; cwd, branch, time overlap, and
injected policy alone never admit a conversation. It deduplicates native responses and records
supported cache fields, counts, context utilization, source timestamps, and exclusions without
copying prompts, tool payloads, or private source paths.

Keep task-window aggregates, child totals, raw root-snapshot accuracy comparisons, and last-request
utilization distinct. Cached tokens remain a subset of input, and total reconciles input plus
output. Context percentages use their own same-record last counts and positive window, rather
than aggregate tokens. Phase/step usage needs proof that the full response belongs to that
observed workflow interval; a completion timestamp alone cannot supply its start. Preserve all
available supported fields and label exact missing or unattributable fields unavailable, never
zero or an estimate. Local timing still uses observed log/provider timestamps and does not infer
elapsed time or success from tokens. The report retains source population, analyzed interval,
frozen cutoff, and exclusions; ordinary reruns preserve historical reports and assets.

The sequence shows key milestones with elapsed gaps, mode durations and token enrichment from
[the packaged helper](agent-task/scripts/enrich_timing_sequence.py). Clearly labeled observed-window
totals use task-admitted response report times; strict attribution still requires complete joins.
Unrecorded init remains unavailable, residual usage remains unallocated, and context stays
non-additive. Full checkpoints and exhaustive sequence coverage remain linked evidence. The shared
presentation helper supplies compact responsive Gantt/sequence spacing; both themes are checked
for readable labels, note containment, title-to-bar gaps and bottom padding.

## Resume a Task

Each mode inspects its expected local and remote outcome once per run before mutation. Reissuing
the same mode resumes the first incomplete operation rather than intentionally duplicating
completed work.

An explicit named phase runs only that phase. For example, `spec` does not silently continue into
planning, and `ship` owns the remainder of the delivery lifecycle.

## Validate the Skill Source

From the repository root, run both suites:

```bash
python3 -m unittest discover -s tests -p "test_*.py"
python3 -m unittest discover -s skills/agent-task/tests -p "test_*.py"
```

Both use only Python's standard library. The skill-local suite also runs from a standalone install.
Where Anthropic's `skill-creator` plugin source is available, its structural validator can be run as
well. It needs PyYAML. Codex's bundled validator rejects the standard `compatibility` field:

```bash
python3 ~/.claude/plugins/marketplaces/claude-plugins-official/plugins/skill-creator/skills/skill-creator/scripts/quick_validate.py skills/agent-task
```

The local eval runner performs deterministic validation and dry-run checks only. It makes no
authentication-dependent model call and requires no account or credential. Use an explicit output
directory disjoint from the repository so private review evidence is not recreated here:

```bash
sh skills/agent-task/evals/run-local.sh --check --output-root /path/to/private/eval-evidence
sh skills/agent-task/evals/run-local.sh --output-root /path/to/private/eval-evidence
```

`--check` validates the local toolchain and exact harness pin without writing repository or evidence
files or contacting an external model. It may use a private temporary clone for remote preflight and
removes that workspace afterward. The runner treats the locally resolved Python, Git, and Node
installations as trusted prerequisites; it does not claim to defend against another process already
running as the same OS account. The former token-spending behavioral option has been removed. The
deterministic run validates schema, ranking, fixture structure, and the upstream dry-run plan; it
does not invoke an agent or any fixture provider shim. Provenance records matching initial and
final SHA-256 manifests of the exact repository inputs staged or executed by the run.

## Sources

- [Vercel Labs' skills CLI](https://github.com/vercel-labs/skills) documents repository discovery,
  selective `--skill` installation, `--copy`, agent targeting and listing.
- [Codex CLI commands](https://learn.chatgpt.com/docs/developer-commands?surface=cli#codex-plugin)
  document local/Git marketplace registration and native install/list operations.
- [Claude Code plugin commands](https://code.claude.com/docs/en/plugins/cli-reference)
  document local marketplace, scoped install and component inventory commands.
- [OpenCode V2 skill discovery](https://opencode.ai/v2/docs/skills/)
  documents exact skill IDs and `@skill-id` mentions.
- [Addy Osmani's Agent Skills](https://github.com/addyosmani/agent-skills#quick-start) demonstrates
  the repository-based installation flow used here.
- [Atlassian's Rovo MCP overview](https://support.atlassian.com/security-and-access-policies/docs/understand-atlassian-rovo-mcp-server/)
  explains the OAuth-backed server used by compatible AI clients.
- [Rovo Dev and MCP](https://support.atlassian.com/rovo/docs/rovo-dev-and-model-context-protocol-mcp/)
  distinguishes Rovo Dev's local client behavior and MCP connections.
- [Use Rovo Dev in the IDE](https://support.atlassian.com/rovo/docs/use-rovo-dev-in-the-ide/)
  documents `~/.rovodev/mcp.json` as the MCP configuration path.

## Checking requirement coverage

Read the task and current sources, including guidance added after planning. Keep a
versioned list of acceptance IDs for each source independently of the generated spec.
Run the [offline validator](agent-task/scripts/validate_traceability.py) from the
repository root. Its help describes the tables and the JSON input for ticket checks.

Follow requirements in linked sections before drafting criteria. Include the full
rendered HTML for each reviewed section in a private JSON snapshot, even for a
single source. For Markdown, export the rendered links, including reference links.
Use one stable name per section and one ID per obligation. This example links a
test plan to a required failure case in the same document.

```json
{
  "roots": ["plan@14"],
  "sections": {
    "plan@14": {
      "url": "https://example.org/tests#plan",
      "html": "Run the browser suite and include <a href='#cases'>candidate cases</a>."
    },
    "cases@14": {
      "url": "https://example.org/tests#cases",
      "html": "Deny storage before load and during refresh. <a href='/api'>API guide</a>",
      "context": {"/api": "API syntax only. The test conditions are specified here."}
    }
  }
}
```

Record the review file's SHA-256 as `Review SHA-256: HEX` under
`## Requirement coverage` before the table. Re-export from current inputs on
reuse. For older specs without a review, reconcile the spec before planning.
Review any changed links or text before refreshing digests. A missing required
source blocks the review. Never classify it as context just to pass the check.

```sh
python3 skills/agent-task/scripts/validate_traceability.py --help
python3 skills/agent-task/scripts/validate_traceability.py --spec "$spec" \
  --review "$review" --source plan@14=AC-01 --source cases@14=AC-02,AC-03
```

For planning, repeat with `--plan "$plan"`. A changed spec invalidates the previous
verification map until you review tests and dependencies and update the digest.
Use `--candidate` with proposed descriptions before authorized sync and `--readback`
with freshly retrieved Jira descriptions afterward. Check the meaning of the source
and the test yourself. Matching IDs alone cannot establish that a test proves the outcome.
