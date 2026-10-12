# agent-tasks — the Agentic Development Lifecycle

**Ship agent-written code you can vouch for.**

Agent Skills makes the agent capable. **agent-tasks makes the work follow your standards.**

Use `agent-task` to route a defect or enhancement through durable artifacts, tickets, and resume evidence.

[`agent-skills`](https://github.com/addyosmani/agent-skills) supplies the engineering workflows.
[`agent-task`](skills/agent-task/SKILL.md) applies them to one task; you can customize prerequisites.
Independent [`workflow-artifact-naming`](skills/workflow-artifact-naming/SKILL.md) places workflow
documents/assets without starting a lifecycle.

The workflow adds prerequisite checks, feature checkouts, bug-tracking transitions, durable
resume evidence, and explicit invocation boundaries.

It supports Codex, Claude Code, GitHub Copilot, and OpenCode.

## How a task flows

```mermaid
flowchart LR
    subgraph lifecycle["agent-task lifecycle (this repo)"]
        init --> spec --> plan --> ship
    end
    subgraph library["agent-skills (addyosmani)"]
        s1[spec-driven-development]
        s2[planning-and-task-breakdown]
        s3[test-driven-development]
        s4[code-review-and-quality]
    end
    spec -.->|routes| s1
    plan -.->|routes| s2
    ship -.->|routes| s3
    ship -.->|routes| s4
```

Each stage leaves durable evidence. See the [delivery routing diagram](docs/diagrams/TASK-FLOW-DIAGRAM.md).

## Quick Start

The default bug tracker uses `To Do` → `In Progress` → `In Review` → `Done`; `Blocked` records an
external dependency.

Installation requires repository read access; private forks or mirrors need matching credentials.
Prefer a supported host's native plugin:

Codex (CI baseline 0.153.4; current validation uses 0.162.1):

```sh
codex plugin marketplace add orenlion1/agent-tasks
codex plugin add agent-tasks@agent-tasks
```

Claude Code (CI baseline 2.1.263; current validation uses 2.1.296):

```sh
claude plugin marketplace add orenlion1/agent-tasks
claude plugin install agent-tasks@agent-tasks
```

OpenCode (requires V2):

```sh
opencode plugin add github:orenlion1/agent-tasks
```

Metadata remains `0.2.30`; its earlier tag contains `agent-task` alone. The default branch
packages both skills. Native Codex uses `$agent-tasks:agent-task` or
`$agent-tasks:workflow-artifact-naming`; Claude uses `/agent-tasks:agent-task` or
`/agent-tasks:workflow-artifact-naming`. See the [skills guide](skills/README.md) and current
[validation report](docs/reports/VALIDATION-workflow-artifact-naming.md).

After completing release steps 1–6 in the
[versioning and release guide](VERSIONING.md), refresh installed native plugins and read back the
released version:

Upgrade Codex:

```sh
codex plugin marketplace upgrade agent-tasks
```

Update Claude Code:

```sh
claude plugin update agent-tasks@agent-tasks
```

Start a new session and verify both installed skill entries/content; unchanged version alone
does not establish adoption.

## How the native plugin is packaged

Codex and Claude install a dedicated 39-file runtime distribution under `plugin/` from both
skills. Checked naming snapshots keep `agent-task` self-contained. CI excludes
repository-only maintenance files and verifies a pristine reinstall. OpenCode 1.18 uses the per-skill fallback.

## Per-skill fallback

The [skills CLI](https://github.com/vercel-labs/skills#available-options) selects either skill.
Naming needs Python 3.8+, with no TASK, lifecycle, Jira, OAuth, or telemetry prerequisites.

Codex:

```sh
npx skills add orenlion1/agent-tasks --skill agent-task --global --agent codex --yes
npx skills add orenlion1/agent-tasks --skill workflow-artifact-naming --global --agent codex --yes --copy
npx skills list --global --agent codex
```

GitHub Copilot:

```sh
npx skills add orenlion1/agent-tasks --skill agent-task --global --agent github-copilot --yes
npx skills add orenlion1/agent-tasks --skill workflow-artifact-naming --global --agent github-copilot --yes --copy
npx skills list --global --agent github-copilot
```

Claude Code:

```sh
npx skills add orenlion1/agent-tasks --skill agent-task --global --agent claude-code --yes
npx skills add orenlion1/agent-tasks --skill workflow-artifact-naming --global --agent claude-code --yes --copy
npx skills list --global --agent claude-code
```

OpenCode stable:

```sh
npx skills add orenlion1/agent-tasks --skill agent-task --global --agent opencode --yes
npx skills add orenlion1/agent-tasks --skill workflow-artifact-naming --global --agent opencode --yes --copy
npx skills list --global --agent opencode
```

The existing `agent-task` release can be pinned:

```sh
npx skills add orenlion1/agent-tasks@0.2.30 --skill agent-task --global --agent codex --yes
```

Start a new session. `agent-task init` verifies its Agent Skills prerequisites. Naming runs
independently as standalone Codex `$workflow-artifact-naming`; install it from the default branch
or a verified containing revision, since tag `0.2.30` lacks it.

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

Agent Tasks performs its local quality review and follows the repository's CI checks, branch
protection, and pull-request review rules for merge. It does not manage Copilot review requests or
require a submitted Copilot review. Existing `~/.config/agent-task/review-surfaces.md` files are
ignored; repository policy controls any automatic or required review.

## Repository log-only updates

This source repository permits authorized standalone task-log/assets delivery through protected
merges, preserving history, frozen analytics and required gates. See
[AGENTS.md](AGENTS.md) and [CLAUDE.md](CLAUDE.md).

## Run the workflow

Start with your requirements or copy the [task template](skills/agent-task/assets/TASK.md), then
ask the agent. These examples use standalone Codex `$agent-task`; for its native plugin,
substitute `$agent-tasks:agent-task`:

```text
Use $agent-task init
```

`init` opens a draft; save and close it to validate prerequisites and create the feature checkout
and task record. Configured IDE launch records acceptance, with availability/read-back limits in
the [skills guide](skills/README.md).
The shortest complete route is:

```text
Use $agent-task build-all
```

`build-all` runs the remaining lifecycle continuously, or invoke one mode at a time:

| Mode | What it does |
| --- | --- |
| `init` | Create or resume the task and its feature checkout |
| `spec` | Turn the confirmed task into an implementable specification |
| `plan` | Break the specification into ordered work and synchronize bug-tracking tickets |
| `ship` | Complete planned tickets, protected merge, configured deployment, live verification, and closure |
| `build-all` | Run `spec`, `plan`, and `ship` without stopping between modes |
| `timing-analysis` | Full report on an existing log, without running delivery |

Resume by invoking the same mode.

Analyze a log:

```text
Use $agent-task in timing-analysis mode for logs/LOG-simplify-modes.md
```

The [processor](skills/agent-task/references/analysis-processing.md) preserves frozen reports/assets
and its cutoff. Standalone analysis permits local writes only.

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

Applicable code, tests, review, pull request, merge, and deployment evidence is recorded;
configured targets use effective locations.

## Turn logging

`spec`, `plan`, `ship`, and `build-all` log feedback/skills to `logs/LOG-{slug}.md`;
shipping updates bug-tracking tickets.

`## Timing Analysis` is enabled by default after every planned ticket completes. It precedes raw
turns and preserves them byte-for-byte. Its render-tested Gantt uses explicit timestamps;
elapsed intervals are distinct from runtime, and unobserved gaps remain labeled. See
[Gantt](logs/LOG-discoverable-turn-log-and-ticket-schemas.md#end-to-end-gantt-timeline) and
[sequence](logs/LOG-simplify-ticket-headers.md#evidence-driven-sequence) examples.

Closure or standalone analysis creates `~/.config/agent-task/timing-analysis.md` if absent;
updates never overwrite it. To disable the bake:

```markdown
# Timing Analysis

Schema: `agent-task-timing-analysis/v1`

- **Enabled:** `false`
```

Re-enable with:

```markdown
- **Enabled:** `true`
```
Raw logging and the per-turn `## Analytics Prelude` continue with local views. Enrichment requires both
settings enabled and installed, configured agento11y/gcx; it adds per-mode model metrics and suggestions.
In that file, set or add this field to skip telemetry:

```markdown
- **AgentO11y Enabled:** `false`
```

Invalid configuration blocks closure.
[Configuration contract](skills/agent-task/references/turn-logging.md#timing-analysis-configuration).

## License

This project is available under the [MIT License](LICENSE).
