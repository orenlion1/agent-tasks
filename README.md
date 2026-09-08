# agent-tasks — the Agentic Development Lifecycle

**Ship agent-written code you can vouch for.**

Agent Skills makes the agent capable. **agent-tasks makes the work follow your standards.**

Use `agent-task` when you are an engineer, product manager, or product owner responsible for a
defect or enhancement and the work must follow your company's standards. It applies a repeatable
route through specification, planning, implementation, review, delivery, and verification while
keeping artifact names and bug-tracking transitions consistent. Each step leaves a durable record
so another session—or another team member—can see what happened and resume safely.

[`agent-skills`](https://github.com/addyosmani/agent-skills) supplies the engineering workflows.
[`agent-task`](skills/agent-task/SKILL.md) is the customization layer that applies those workflows
to one task. It provides a default lifecycle and a persistent prerequisite configuration your
organization can customize for its required tools and checks.

The workflow adds:

- consistent task, specification, plan, and log locations;
- prerequisite checks before dependent work begins;
- feature-branch or isolated-worktree setup;
- bug-tracking tickets and lifecycle transitions;
- resumable status in durable files; and
- explicit boundaries around what each invocation may do.

It supports Codex, Claude Code, GitHub Copilot, and OpenCode.

## Ready to try

You can use the default workflow immediately if your bug tracker uses `To Do`, `In Progress`,
`Blocked`, `Pull Request`, and `Done`.

The normal path is `To Do` → `In Progress` → `Pull Request` → `Done`. `Blocked` records work that
cannot advance until an external condition changes.

## Install

This repository is private. You must already have GitHub access to `orenlion1/agent-tasks`.

Install the skill for your coding agent and verify that it is discoverable:

```bash
# Codex
npx skills add orenlion1/agent-tasks --skill agent-task --global --agent codex --yes
npx skills list --global --agent codex

# Pin the verified 0.1.0 release instead of following the default branch
npx skills add orenlion1/agent-tasks@0.1.0 --skill agent-task --global --agent codex --yes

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

Start a new agent session after installation. Invoke `$agent-task` in Codex or `/agent-task` in
the other supported hosts. The [skills guide](skills/README.md) covers installation, updates, and
removal; the [versioning and release guide](VERSIONING.md) explains release preparation, pinning,
and installer boundaries. The first `init` also verifies the required Agent Skills platform and
prompts before any missing first-time setup.

## Customize prerequisites

Installation includes the
[stock prerequisites file](skills/agent-task/assets/prerequisites.md). On the first `init`, the
workflow copies it to the persistent user configuration at
`~/.config/agent-task/prerequisites.md` without overwriting an existing file.

Edit that persistent file to adjust the tools and checks that must be ready for your organization
before task work proceeds. It survives skill updates, so your local requirements remain separate
from the installed defaults.

## Run the workflow

Start with your requirements or copy the [task template](skills/agent-task/assets/TASK.md), then
ask the agent:

```text
Use $agent-task init
```

`init` opens the task draft in your editor, validates prerequisites, establishes the task's
feature checkout, and creates its durable task record. After you save and close the draft, the
shortest complete route is:

```text
Use $agent-task build-all
```

`build-all` runs the remaining lifecycle continuously. You can instead invoke one mode at a time
when you want to inspect or direct each handoff:

| Mode | What it does |
| --- | --- |
| `init` | Create or resume the task and its feature checkout |
| `spec` | Turn the confirmed task into an implementable specification |
| `plan` | Break the specification into ordered work and synchronize bug-tracking tickets |
| `implement` | Complete planned tickets through the required engineering workflows |
| `verify` | Verify configured deployment and live behavior, then close eligible work |
| `build-all` | Run `spec` through `verify` without stopping between modes |
| `status` | Report verified local and remote outcomes without changing them |

Named modes are resumable. If a run stops, invoke the same mode again; the durable task and plan
show the agent where to continue.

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

The repository also contains the resulting code, tests, review, pull request, merge, and deployment
evidence when those outcomes apply to the task. Together, these outputs provide a checkable record
of what was requested, what was built, and how it was verified.

## Turn logging

Today, `spec`, `plan`, `implement`, and `build-all` append user-visible feedback and invoked skills
to `logs/LOG-{slug}.md`; implementation work also projects ticket-scoped updates to bug-tracking
tickets. The planned default is ticket-only turn logging, with the local file written only when
explicitly enabled. See the [turn-logging contract](skills/agent-task/references/turn-logging.md).
