# agent-tasks — the Agentic Development Lifecycle

**Ship agent-written code you can vouch for.**

Agent Skills makes the agent capable. **agent-tasks makes the work follow your standards.**

Use `agent-task` to route a defect or enhancement through the lifecycle with consistent artifacts,
ticket transitions, and durable resume evidence.

[`agent-skills`](https://github.com/addyosmani/agent-skills) supplies the engineering workflows.
[`agent-task`](skills/agent-task/SKILL.md) is the customization layer that applies those workflows
to one task, with a default lifecycle and persistent prerequisites your organization can customize.

The workflow adds:

- consistent task, specification, plan, and log locations;
- prerequisite checks before dependent work begins;
- feature-branch or isolated-worktree setup;
- bug-tracking tickets and lifecycle transitions;
- resumable status in durable files; and
- explicit boundaries on what each invocation may do.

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

A representative flow: each stage leaves a durable file behind, and the skills it invokes vary
by task. See the [delivery routing diagram](docs/diagrams/TASK-FLOW-DIAGRAM.md).

## Quick Start

You can use the default workflow immediately if your bug tracker uses `To Do`, `In Progress`,
`Blocked`, `In Review`, and `Done`.

The normal path is `To Do` → `In Progress` → `In Review` → `Done`. `Blocked` records work that
cannot advance until an external condition changes.

Installation requires repository read access; private forks or mirrors need matching credentials.
Prefer a supported host's native plugin:

Codex 0.153.4+:

```sh
codex plugin marketplace add orenlion1/agent-tasks
codex plugin add agent-tasks@agent-tasks
```

Claude Code 2.1.263+:

```sh
claude plugin marketplace add orenlion1/agent-tasks
claude plugin install agent-tasks@agent-tasks
```

OpenCode V2 beta:

```sh
opencode2 plugin add github:orenlion1/agent-tasks
```

The current plugin version is `0.2.24`; see the [skills guide](skills/README.md) for version
verification. Start a new host session, confirm `agent-task` is in the skill catalog, then invoke
`$agent-task` in Codex or `/agent-task` in Claude Code and OpenCode.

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

Then start a new session and confirm `agent-task` is listed.

## How the native plugin is packaged

Codex and Claude Code install a dedicated 26-file runtime distribution under `plugin/`, generated
from canonical `skills/agent-task` sources; CI excludes repository-only maintenance files and
verifies a pristine reinstall. Stable OpenCode 1.18 lacks the V2 skill transform, so use the
per-skill fallback below there; the [skills guide](skills/README.md) covers that boundary.

## Per-skill fallback

Use the open `skills` CLI for `agent-task` alone, stable OpenCode, or a host without a native
plugin route:

Codex:

```sh
npx skills add orenlion1/agent-tasks --skill agent-task --global --agent codex --yes
npx skills list --global --agent codex
```

GitHub Copilot:

```sh
npx skills add orenlion1/agent-tasks --skill agent-task --global --agent github-copilot --yes
npx skills list --global --agent github-copilot
```

Claude Code:

```sh
npx skills add orenlion1/agent-tasks --skill agent-task --global --agent claude-code --yes
npx skills list --global --agent claude-code
```

OpenCode stable:

```sh
npx skills add orenlion1/agent-tasks --skill agent-task --global --agent opencode --yes
npx skills list --global --agent opencode
```

Pin the verified release instead of following the default branch:

```sh
npx skills add orenlion1/agent-tasks@0.2.24 --skill agent-task --global --agent codex --yes
```

The installed `SKILL.md` frontmatter reports `metadata.version`. Start a new agent session after
installation. The first `init` also verifies the required Agent Skills platform and prompts before
any missing first-time setup.

## Customize prerequisites

Installation includes the
[stock prerequisites file](skills/agent-task/assets/prerequisites.md). On the first `init`, the
workflow copies it to the persistent user configuration at
`~/.config/agent-task/prerequisites.md` without overwriting an existing file.

Edit that persistent file to set the tools and checks your organization requires; it survives
skill updates.

## Customize ticket statuses

`~/.config/agent-task/ticket-statuses.md` is seeded from the
[stock file](skills/agent-task/assets/ticket-statuses.md) when absent; never overwritten. New files map
`pull-request-opened` to `In Review` with `Required: true`; `Pull Request` is configurable. An
existing persistent file with `Required: false` stays optional. To migrate, edit only the
`pull-request-opened` block and set `Target` to `In Review` and `Required` to `true`. See
[configuration contract](skills/agent-task/references/ticket-statuses.md).

## Code review policy

Agent Tasks performs its local quality review and follows the repository's CI checks, branch
protection, and pull-request review rules for merge. It does not manage Copilot review requests or
require a submitted Copilot review. Existing `~/.config/agent-task/review-surfaces.md` files are
ignored; repository policy controls any automatic or required review.

## Run the workflow

Start with your requirements or copy the [task template](skills/agent-task/assets/TASK.md), then
ask the agent:

```text
Use $agent-task init
```

`init` opens the task draft in your editor. After you save and close it, `init` validates
prerequisites, establishes the feature checkout, and creates its durable task record. After checkout
read-back, the configured IDE integration opens a separate window and terminal in the worktree when
supported. IDE launch support excludes IDE window/terminal read-back (identity, terminal start,
sentinel, cwd): any configured IDE (VS Code, Zed, Cursor, or another) may receive the request without
a provider. Read-back is optional and does not gate IDE launch; an accepted launch records
`ide_launch=passed; ready_in_new_window=true`, meaning launch accepted rather than independent window
or terminal read-back. If the launch
operation is unavailable or fails, preserve the checkout and record `ide_launch=unavailable` or
`ide_launch=failed` with `ready_in_new_window=false`.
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

The [shared processor](skills/agent-task/references/analysis-processing.md) also runs at closure,
preserves frozen reports/assets, and measures analysis through its cutoff. Standalone permits local writes only.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/diagrams/TASK-FLOW-DIAGRAM-dark.png">
  <img alt="Delivery lifecycle routing to the agent-skills platform" src="docs/diagrams/TASK-FLOW-DIAGRAM-light.png">
</picture>

## Understand the outputs

The workflow creates or updates these task-scoped records in the repository where you are doing
the work:

| Output | Purpose |
| --- | --- |
| `docs/tasks/TASK-{slug}.md` | Requirements, identity, initialization evidence, and current handoff |
| `docs/specs/SPEC-{slug}.md` | Behavior and acceptance criteria |
| `docs/plans/PLAN-{slug}.md` | Ordered work, bug-tracking inventory, status, and delivery evidence |
| `logs/LOG-{slug}.md` | User-visible feedback and the engineering skills invoked for the task |
| Bug-tracking issues | Team-visible work items that move through the default lifecycle |

Applicable code, tests, review, pull request, merge, and deployment evidence are recorded in the
repository.

## Turn logging

`spec`, `plan`, `ship`, and `build-all` log feedback/skills to `logs/LOG-{slug}.md`;
shipping updates bug-tracking tickets.

`## Timing Analysis`, enabled by default after every planned ticket completes, precedes raw turns,
preserving reports and records byte-for-byte: explicit timestamps, elapsed versus runtime, unobserved
gaps, render-tested diagrams.

Closure or standalone analysis creates `~/.config/agent-task/timing-analysis.md` if absent; update/reinstall never overwrite
it. To disable the bake:

```markdown
# Timing Analysis

Schema: `agent-task-timing-analysis/v1`

- **Enabled:** `false`
```

Opt out before closure; re-enable with:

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
