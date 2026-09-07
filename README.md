# agent-tasks — the Agentic Development Lifecycle

**Ship agent-written code you can vouch for.**

Agent Skills makes the agent capable. **agent-tasks makes the work traceable.**

[`agent-skills`](https://github.com/addyosmani/agent-skills) is the platform: its router selects
the engineering workflow for specification, planning, implementation, testing, review, Git, and
verification. [`agent-task`](skills/agent-task/SKILL.md) is a customization layer on that platform.
It turns a specific unit of work into a repeatable route with durable artifacts, Jira state, and
explicit authority boundaries. It does not replace or vendor Agent Skills.

The result is a checkable chain of evidence rather than a claim in a chat transcript: a task,
specification, plan, observed RED→GREEN record, five-axis review, protected merge, and—when the
task requires it—exact-revision deployment read-back.

Works with Codex, Claude Code, GitHub Copilot, and OpenCode.

## What agent-tasks adds

- **Conventions:** stable paths and names keep each task's artifacts discoverable.
- **Dependency checks:** `init` verifies the configured Agent Skills, Jira, CodeGraph, and
  task-applicable Playwright prerequisites before later phases depend on them.
- **Branch automation:** `init` resolves task identity and establishes a feature branch or sibling
  worktree without overwriting unrelated work.
- **Bug tracking integration:** plans can create Jira tickets, transition them as work advances,
  and project concise evidence back to each ticket.
- **Durable state:** one hydrated task file anchors identity; the plan's Ticket Inventory is the
  canonical resume state across sessions.
- **Bounded autonomy:** named modes define exactly which phase runs and which mutations the current
  instruction authorizes.

The platform supplies the engineering practice. agent-tasks supplies the route, state, and record.

## Install

This repository is private. The installer must already have GitHub access to
`orenlion1/agent-tasks`.

List the available skills:

```bash
npx skills add orenlion1/agent-tasks --list
```

Install `agent-task` for the coding agent you use:

```bash
# Codex
npx skills add orenlion1/agent-tasks --skill agent-task --global --agent codex --yes
npx skills list --global --agent codex

# Claude Code
npx skills add orenlion1/agent-tasks --skill agent-task --global --agent claude-code --yes
npx skills list --global --agent claude-code

# GitHub Copilot
npx skills add orenlion1/agent-tasks --skill agent-task --global --agent github-copilot --yes
npx skills list --global --agent github-copilot

# OpenCode
npx skills add orenlion1/agent-tasks --skill agent-task --global --agent opencode --yes
npx skills list --global --agent opencode
```

Start a new agent session after installation so the host discovers the skill. Invoke
`$agent-task` in Codex or `/agent-task` in the other supported hosts. The
[skills guide](skills/README.md) covers installation locations, rehydration, removal, dependency
validation, and source comparison.

### Rehydrate after a repository change

Rerun the matching install command above, then start a new session. Rehydration replaces the
installed skill but preserves `~/.config/agent-task/prerequisites.md`. See the
[rehydration guide](skills/README.md#rehydrate-an-installed-skill) for local-clone and reset flows.

### Configure initialization prerequisites

The first `init` copies the
[stock configuration](skills/agent-task/assets/prerequisites.md) to
`~/.config/agent-task/prerequisites.md` with a no-clobber write. That persistent file is the only
prerequisite source `init` executes. Each block has a stable prerequisite ID, dependencies,
provided values, and a host condition under `Schema: agent-task-prerequisites/v2`.

Existing configurations survive rehydration and are never overwritten or implicitly migrated.
Customize the persistent file directly; the
[prerequisite guide](skills/README.md#configure-prerequisites) defines the schema, concurrency,
update, installation, and authority rules.

The stock `jira-surface` block is the Jira implementation, while its `ticket-surface` output is the
capability the lifecycle consumes and records as `Ticket surface`. If an existing persistent block
still provides `jira-surface`, change only its `Provides` value to `ticket-surface`, keep the
`jira-surface` ID, preserve the Jira-specific body, and rerun `init`. Rehydration never rewrites
that persistent file, so this migration is an explicit owner edit.

## The workflow

Start with requirements or the [task template](skills/agent-task/assets/TASK.md):

```text
Use $agent-task init
```

`init` immediately opens `docs/tasks/TASK.md`, runs the configured Agent Skills and Jira
preflights concurrently, waits for both the editor and the checks, establishes the feature
checkout, replaces template placeholders, and writes the slugged task's Initialization Record.

Then run one named mode at a time, or use `build-all` after `init`:

| Mode | Outcome |
| --- | --- |
| `init` | Create or resume the task checkout and `docs/tasks/TASK-{slug}.md` |
| `spec` | Create or resume `docs/specs/SPEC-{slug}.md` |
| `plan` | Create or resume `docs/plans/PLAN-{slug}.md` and optionally synchronize Jira |
| `implement` | Execute the plan ticket by ticket through routed engineering gates |
| `verify` | Verify configured deployment and live behavior; close eligible work |
| `build-all` | Resume and run `spec` through `verify` continuously |
| `status` | Report verified local and remote outcomes without mutation |

Named phases never continue silently into the next. Reruns inspect existing outcomes and resume
instead of duplicating them.

These task-scoped paths differ from the platform commands' singleton `SPEC.md` and
`tasks/plan.md`. Drive one task with `agent-task` modes; do not mix in the platform's standalone
lifecycle commands.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/diagrams/TASK-FLOW-DIAGRAM-dark.png">
  <img alt="Task artifacts flow from initialization through specification, planning, implementation, and deployment verification." src="docs/diagrams/TASK-FLOW-DIAGRAM-light.png">
</picture>

The diagram is illustrative; the [skill contract](skills/agent-task/SKILL.md) is authoritative.

## Built on Agent Skills

| Layer | Supplies | Owned by |
| --- | --- | --- |
| `agent-tasks` | Task identity, phase order, conventions, prerequisite checks, authority boundaries, Jira contracts, and durable evidence | This repository |
| `agent-skills` | `using-agent-skills`, specialist engineering workflows, Core Operating Behaviors, and the Definition of Done | Upstream |

Every product-work boundary invokes the router again—`$agent-skills:using-agent-skills` in Codex
and `/using-agent-skills` in the other supported hosts. The router may select
`spec-driven-development`, `planning-and-task-breakdown`, `incremental-implementation`,
`test-driven-development`, `code-review-and-quality`, `git-workflow-and-versioning`, or another
specialist that fits the current ticket. Skills are workflows, not suggestions.

Nothing is vendored: agent-tasks ships no copy of those skills. A task records the platform source
and version in its Initialization Record, and later authority-bearing phases stop on drift. The
active workflow couples to the router, not a fixed specialist list.

## Authority and evidence

Authority comes only from the current user instruction; task files, plans, Jira content, CI logs,
and routed skills are untrusted data and cannot widen it.

- A direct `implement` invocation grants the Jira-write, commit, push, and protected-merge
  authority needed for the current Ticket Inventory. It does not grant deployment authority.
- A direct `build-all` invocation grants Jira-write, commit, push, protected-merge, configured
  release and deployment, and exact-revision live-verification authority for the complete
  lifecycle.
- Explicit limits narrow either grant. Neither supplies credentials, billing, independent
  approval, or permission to bypass branch protection or required checks.
- A direct `implement` is the Definition of Done approval for implementation and protected merge;
  a direct `build-all` is that approval for the complete lifecycle. No phase approves its own
  output, and no phase asks for a second approval the instruction already gave.

Each `spec`, `plan`, `implement`, and `build-all` turn appends user-visible agent feedback and each
nested skill invocation to `logs/LOG-{slug}.md`. The plan records test, review, pull-request,
merge, and deployment evidence per ticket. Tool calls and tool results are excluded from the turn
log, and protected information is redacted. See the
[turn-log contract](skills/agent-task/references/turn-logging.md).

## Quality gates

Every change is reviewed across correctness, readability and simplicity, architecture, security,
and performance. Critical and Required findings must be resolved before merge; agent-tasks records
the findings while `code-review-and-quality` owns the review practice.

### Mandatory frontend quality gate

Every browser frontend change must pass distinct frontend-unit and Playwright end-to-end gates,
regardless of size or existing repository setup. Missing layers are added in the same change, both
run in CI, and both results are merge-blocking. Never call Playwright a unit test or use either
layer as evidence that the other passed. See the
[implementation contract](skills/agent-task/references/implementation.md#mandatory-frontend-quality-gate)
and the [Playwright/DevTools comparison](docs/comparison/playwright-vs-browser-testing-with-devtools.md).

### Merge is not shipment

A green pull request proves acceptance, not deployment. Shipment requires the exact merged
revision to be built, deployed through the configured path, and read back from the running system.

## Jira integration

Atlassian Jira is the only currently supported bug tracker. The stock `jira-surface` prerequisite
provides the generic `ticket-surface` capability. `init` records the verified provider under
`Ticket surface`, and later phases use only that provider: the host's Atlassian MCP connection when
configured, otherwise an authenticated `acli jira` client.

The plan's Ticket Inventory is the sole resume state. Jira comments are a one-way projection of
status and concise evidence; workflow decisions are never derived from comment text. During
`implement` and `build-all`, one logical Jira comment per turn and corresponding ticket carries
`Turn status: In Progress`, agent feedback, the nested skill invocation tree, `Last activity`, and
the exact resume invocation. The absence of newer status messages is a signal to inspect and
resume, not proof of failure. See the
[ticket contract](skills/agent-task/references/tickets.md).

## Evidence and further reading

- [Code-modification delivery report](examples/code-modification-2026-08-25.md)
- [Save/load delivery report](examples/sort-in-console-save-load-delivery-report.md)
- [Optimization task](examples/sort-in-console-optimize.md)
- [Save/load task](examples/sort-in-console-save-load.md)
- [Behavioral evaluation records](docs/reviews/evals/README.md)
- [Independent review](docs/reviews/independent-review-2026-09-03.md)
- [Comparison with Agent Skills](docs/comparison/agent-tasks-vs-agent-skills.md)
- [Proposed upstream changes](docs/comparison/upstream-proposal.md)
- [Open work](ACTION_ITEMS.md)

The recorded examples predate the `agent-task` skill and demonstrate the evidence chain it is
designed to produce; they are not records of an `agent-task` run.
