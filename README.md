# agent-tasks — the Agentic Development Lifecycle

**Ship agent-written code you can vouch for.**

Agent Skills makes the agent capable. **agent-tasks makes the work follow your standards.**

Route a defect or enhancement through durable artifacts, tickets, and resume evidence.

[`agent-task`](skills/agent-task/SKILL.md) applies
[`agent-skills`](https://github.com/addyosmani/agent-skills) workflows; customize prerequisites.
Independent [`workflow-artifact-naming`](skills/workflow-artifact-naming/SKILL.md) places workflow documents/assets.
[`open-edit-close-execute`](skills/open-edit-close-execute/SKILL.md) edits inputs and executes
authorized requirements after editor/check completion.

Supports Codex, Claude Code, GitHub Copilot, and OpenCode.

## How a task flows

This diagram shows a simplified example of the task lifecycle.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/diagrams/HOW-A-TASK-FLOWS-dark.png">
  <img alt="agent-task lifecycle (init, spec, plan, ship) routing to agent-skills engineering workflows" src="docs/diagrams/HOW-A-TASK-FLOWS-light.png">
</picture>

Each stage leaves durable evidence. See the [delivery routing diagram](docs/diagrams/TASK-FLOW-DIAGRAM.md).

## Quick Start

Default bug tracker: `To Do` → `In Progress` → `In Review` → `Done`; `Blocked` records external dependencies.

Installation requires repository read access; private forks or mirrors need matching credentials.
Prefer native plugins:

Codex (CI baseline 0.153.4; validated 0.162.1):

```sh
codex plugin marketplace add addyosmani/agent-skills
codex plugin add agent-skills@agent-skills
codex plugin marketplace add orenlion1/agent-tasks
codex plugin add agent-tasks@agent-tasks
```

Claude Code (CI baseline 2.1.263; validated 2.1.296):

```sh
claude plugin marketplace add addyosmani/agent-skills
claude plugin install agent-skills@addy-agent-skills
claude plugin marketplace add orenlion1/agent-tasks
claude plugin install agent-tasks@agent-tasks
```

OpenCode (requires V2):

```sh
npx skills add addyosmani/agent-skills --skill '*' --global --agent opencode --yes
opencode plugin add github:orenlion1/agent-tasks
```

Codex uses `$agent-tasks:<skill>`; Claude uses `/agent-tasks:<skill>`.
Version history: [skills guide](skills/README.md) and
[validation report](docs/reports/VALIDATION-workflow-artifact-naming.md).

## Refresh plugins

See [versioning and release guide](VERSIONING.md).

Upgrade Codex:

```sh
codex plugin marketplace upgrade agent-skills
codex plugin marketplace upgrade agent-tasks
```

Update Claude Code:

```sh
claude plugin update agent-skills@addy-agent-skills
claude plugin update agent-tasks@agent-tasks
```

Update OpenCode V2:

```sh
npx skills add addyosmani/agent-skills --skill '*' --global --agent opencode --yes
opencode plugin update github:orenlion1/agent-tasks
```

Restart and verify contents; versions alone cannot prove adoption.

## FAQ

### Why does Codex marketplace upgrade time out?

For `git clone marketplace source timed out after 30s`, retry once, then:

```sh
codex -c 'marketplaces.agent-tasks.sparse_paths=[".agents/plugins","plugin"]' plugin marketplace upgrade agent-tasks
```

This temporary override fetches metadata and the complete plugin. Persist under the existing
`[marketplaces.agent-tasks]` in `~/.codex/config.toml`, preserving other settings:

```toml
sparse_paths = [".agents/plugins", "plugin"]
```

Restart and verify contents ([guide](VERSIONING.md)).

Still failing? Check network/proxy settings and repository credentials; report `codex --version`
and the exact error. `fatal: early EOF` alone has other possible causes.

## How the native plugin is packaged

Codex/Claude install the allowlisted skill runtime distribution under `plugin/`; snapshots keep
`agent-task` self-contained. CI verifies pristine reinstalls and excludes repository-only maintenance files.
OpenCode 1.18 uses the per-skill fallback.

## Per-skill fallback

The [skills CLI](https://github.com/vercel-labs/skills#available-options) copies skills, without native commands/hooks.
See the [upstream portability caveat](https://github.com/addyosmani/agent-skills#quick-start) for shared checklists.
Requires Node.js 22.20+; independent naming needs Python 3.8+.

Codex:

```sh
npx skills add addyosmani/agent-skills --skill '*' --global --agent codex --yes
npx skills add orenlion1/agent-tasks --skill agent-task workflow-artifact-naming open-edit-close-execute --global --agent codex --yes --copy
npx skills list --global --agent codex
```

GitHub Copilot:

```sh
npx skills add addyosmani/agent-skills --skill '*' --global --agent github-copilot --yes
npx skills add orenlion1/agent-tasks --skill agent-task workflow-artifact-naming open-edit-close-execute --global --agent github-copilot --yes --copy
npx skills list --global --agent github-copilot
```

Claude Code:

```sh
npx skills add addyosmani/agent-skills --skill '*' --global --agent claude-code --yes
npx skills add orenlion1/agent-tasks --skill agent-task workflow-artifact-naming open-edit-close-execute --global --agent claude-code --yes --copy
npx skills list --global --agent claude-code
```

OpenCode stable:

```sh
npx skills add addyosmani/agent-skills --skill '*' --global --agent opencode --yes
npx skills add orenlion1/agent-tasks --skill agent-task workflow-artifact-naming open-edit-close-execute --global --agent opencode --yes --copy
npx skills list --global --agent opencode
```

Pin existing `agent-tasks` to `0.2.36`:

```sh
npx skills add orenlion1/agent-tasks@0.2.36 --skill agent-task workflow-artifact-naming open-edit-close-execute --global --agent codex --yes --copy
```

Restart; `agent-task init` verifies prerequisites; naming runs independently.

## Open/edit/close/execute

Use `$open-edit-close-execute` with an existing TASK, PROMPT, INTENT, or arbitrary input file.
After closure/checks, automatically process saved requirements within caller authorization.
Never execute while the editor remains open.
See [installation and aliases](skills/README.md#copy-or-use-open-edit-close-execute).

## Workflow artifact names and locations

Copy the complete `skills/workflow-artifact-naming/` folder, including helper modes, into the
target's supported discovery directory. See [copy/configuration instructions](skills/README.md#copy-or-configure-workflow-artifact-naming)
and the [canonical contract](skills/workflow-artifact-naming/references/workflow-artifact-naming.md).
Optional target-root `workflow-artifact-naming.json` supports sibling locations:

```json
{
  "schema": "workflow-artifact-naming/v1",
  "locations": {"LOG": "../logs", "SPEC": "../specs"}
}
```

Precedence: explicit destination directory, configured type directory, default shown below.
Relative paths resolve from the target repository. Copy/install/update/reinit preserve user
configuration bytes; invalid settings block resolution. Ownership, collision, symlink and write
authority checks still apply.

## Customize prerequisites

The first `init` copies [stock prerequisites](skills/agent-task/assets/prerequisites.md) to
persistent `~/.config/agent-task/prerequisites.md` when absent.

Edit that persistent file for your tools/checks; it survives updates.

## Customize ticket statuses

`~/.config/agent-task/ticket-statuses.md` is seeded from the
[stock file](skills/agent-task/assets/ticket-statuses.md) when absent; never overwritten. New files map
`pull-request-opened` to `In Review` with `Required: true`; `Pull Request` is configurable. An
existing persistent file with `Required: false` stays optional. To migrate, edit only the
`pull-request-opened` block and set `Target` to `In Review` and `Required` to `true`. See
[configuration contract](skills/agent-task/references/ticket-statuses.md).

## Customize completion reports

Reports default to enabled; disable with `Enabled: false` in
`~/.config/agent-task/completion-report.md`. [Configuration contract](skills/agent-task/references/completion-report.md).

## Code review policy

Agent Tasks reviews locally and follows repository CI, branch protection, and pull-request review
rules. It neither manages Copilot review requests nor requires a submitted Copilot review.
Existing `~/.config/agent-task/review-surfaces.md` files are ignored; repository policy controls
automatic or required review.

## Repository log-only updates

This source repository permits authorized standalone task-log/assets delivery through protected
merges, preserving history, frozen analytics and required gates. See
[AGENTS.md](AGENTS.md) and [CLAUDE.md](CLAUDE.md).

## Run the workflow

Provide requirements or copy the [task template](skills/agent-task/assets/TASK.md).
Standalone Codex: `$agent-task`; native plugin: `$agent-tasks:agent-task`:

```text
Use $agent-task init
```

`init` opens a draft; save/close it to validate prerequisites and create the feature checkout/task
record. IDE acceptance/read-back limits: [skills guide](skills/README.md).
Continue:

```text
Use $agent-task build-all
```

`build-all` continues through remaining modes; individual modes:

| Mode | What it does |
| --- | --- |
| `init` | Create/resume the task and feature checkout |
| `spec` | Specify the confirmed task for implementation |
| `plan` | Order specification work; synchronize bug-tracking tickets |
| `ship` | Complete tickets, protected merge, configured deployment, live verification, and closure |
| `build-all` | Run `spec`, `plan`, and `ship` continuously |
| `timing-analysis` | Report on an existing log without delivery |

Resume by invoking the same mode.

Analyze a log:

```text
Use $agent-task in timing-analysis mode for logs/LOG-simplify-modes.md
```

The [processor](skills/agent-task/references/analysis-processing.md) renders compact Gantt and milestone
sequence views with durations and local mode token observations. It preserves frozen reports/assets
and cutoffs. Standalone analysis permits local writes only.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/diagrams/TASK-FLOW-DIAGRAM-dark.png">
  <img alt="Delivery lifecycle routing to the agent-skills platform" src="docs/diagrams/TASK-FLOW-DIAGRAM-light.png">
</picture>

## Understand the outputs

Unconfigured artifact defaults:

| Output | Purpose |
| --- | --- |
| `docs/tasks/TASK-{slug}.md` | Requirements, identity, initialization evidence, and current handoff |
| `docs/specs/SPEC-{slug}.md` | Behavior and acceptance criteria |
| `docs/plans/PLAN-{slug}.md` | Ordered work, bug-tracking inventory, status, and delivery evidence |
| `docs/reports/REPORT-{slug}.md` | Verified completion summary |
| `logs/LOG-{slug}.md` | User-visible feedback and the engineering skills invoked for the task |
| Bug-tracking issues | Team-visible work items that move through the default lifecycle |

Record code, tests, review, pull request, merge, and deployment evidence at effective locations.

## Turn logging

`spec`, `plan`, `ship`, and `build-all` log feedback/skills to `logs/LOG-{slug}.md`;
shipping updates bug-tracking tickets. [Logging contract](skills/agent-task/references/turn-logging.md).

`## Timing Analysis` is enabled by default after every planned ticket completes. Render-tested
End-to-end Gantt timeline and Evidence-driven sequence use explicit timestamps; elapsed intervals
are distinct from runtime, with unobserved gaps labeled. Other views default disabled.

`~/.config/agent-task/timing-analysis.md` is created exclusively at closure/standalone entry, then
read back; existing settings are never overwritten. Disable:

```markdown
# Timing Analysis

Schema: `agent-task-timing-analysis/v1`

- **Enabled:** `false`
```

Re-enable by changing only:

```markdown
- **Enabled:** `true`
```
Raw logging and the per-turn `## Analytics Prelude` continue. [Local usage](skills/agent-task/scripts/collect_local_usage.py)
requires task/turn proof and no telemetry authentication. [Configuration policy](skills/agent-task/references/timing-analysis.md)
defines effective flags, legacy compatibility, invalid-setting gates, and authorized edits.
Historical reports/cutoffs remain frozen.

## License

[MIT License](LICENSE).
