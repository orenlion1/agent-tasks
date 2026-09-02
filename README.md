# ADLC

ADLC provides a task workflow that turns a structured problem into a specified, planned,
implemented, and verified change. The workflow keeps one hydrated task file as its durable identity
and state anchor while the [`adlc-task`](skills/adlc-task/SKILL.md) skill orchestrates each stage.

## Agent Skills workflow

Each lifecycle boundary invokes `$agent-skills:using-agent-skills` again. That router selects the
Agent Skills appropriate to the work at that stage, so specification, planning, implementation,
testing, review, Git finalization, and runtime verification use their dedicated evidence-backed
workflows instead of one monolithic prompt.

| Stage | `adlc-task` mode | Outcome |
| --- | --- | --- |
| Initialize | `init` | Validate dependencies, create the task checkout, and normalize the task artifact |
| Specify | `spec` | Build or resume the task-matched specification |
| Plan | `plan` | Build the implementation plan and synchronize its Jira inventory |
| Implement | `implement` | Execute the plan ticket by ticket with the routed engineering and test skills |
| Verify | `verify` | Verify deployment and live behavior, then close eligible work |
| Continuous | `build-all` | Resume and run `spec` through `verify` in order |

Named modes run only their selected stage. `build-all` is the explicit continuous path. A direct
`implement` invocation grants the Jira-write and protected Git publication authority required to
synchronize and execute its current Ticket Inventory without another approval prompt. Other modes
still require the current instruction to grant external mutation authority. No mode independently
grants release or deployment authority or bypasses repository protections.

## Bug tracking

Atlassian Jira is the only currently supported bug tracker. Task metadata, planning inventory,
ticket synchronization, workflow transitions, and completion read-back all use Jira contracts.
GitHub Issues, Linear, and other trackers are not currently supported.

## Get started

See the [skills guide](skills/README.md) for installation, dependency validation, lifecycle
examples, and source-validation commands.
