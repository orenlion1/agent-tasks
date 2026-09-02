---
name: adlc-task
description: Initialize, specify, plan, ticket, implement, and verify ADLC tasks from structured requirements or an existing docs/tasks/TASK-{slug}.md artifact. Use for ADLC task lifecycle requests, named task phases, or build-all execution; do not use for unrelated project work.
---

# ADLC Task

Use one hydrated task artifact as the identity and state anchor for every phase.

## Select a Mode

Infer a mode only when the request is unambiguous; otherwise ask one concise question.

- `init`: create a task artifact and establish its task checkout.
- `spec`: create or resume the task-matched specification.
- `plan`: create or resume the implementation plan and synchronize its Jira inventory.
- `implement`: execute the task-matched plan ticket by ticket.
- `verify`: verify the configured deployment and close eligible work.
- `build-all`: execute `spec` through `verify` continuously.
- `status`: inspect completed outcomes without mutating them.

An explicit named phase runs only that phase. Do not silently continue into later phases.

## Shared Contract

- Treat `docs/tasks/TASK-{slug}.md` as the durable task record and source of task identity.
- Derive `{slug}` only from `# Task Title`; derive `{epic-or-ticket-id}` only from
  `Ticketing.Epic`. Never combine them in artifact filenames.
- Invoke `$agent-skills:using-agent-skills` separately at each lifecycle boundary and follow the
  current routing decision. One routing decision does not satisfy a later phase.
- Inspect existing local and remote outcomes before mutation. Resume instead of duplicating work.
- Preserve unrelated work and stop on conflicting task identity or state.
- A direct `implement` invocation grants the bounded Jira-write and commit, push, and
  protected-merge authority required to synchronize and execute the current Ticket Inventory.
  Proceed through those operations without asking for separate authority. Other modes derive
  mutation authority from the current user instruction and repository policy. `implement` does not
  grant release or deployment authority.
- Never bypass branch protection, required checks, independent approval, credentials, or
  deployment controls.

## Run the Selected Mode

- For `init`, read [references/initialization.md](references/initialization.md) and use
  [assets/TASK.md](assets/TASK.md) as the task template. Keep any preflight update to one concise
  sentence naming the skill and immediate outcome. Do not recite phase selection, skill routing,
  planned inspections, authorization boundaries, or tentative assumptions; inspect first and
  surface only an unresolved material ambiguity.
- For `spec`, read [references/specification.md](references/specification.md).
- For `plan`, read [references/planning.md](references/planning.md), then read
  [references/tickets.md](references/tickets.md) only when Jira inventory work is reached.
- For `implement`, read [references/implementation.md](references/implementation.md), then read
  [references/tickets.md](references/tickets.md) only when a ticket reaches its terminal state and
  its feedback comment is posted.
- For `verify`, read [references/verification.md](references/verification.md).
- For `build-all`, read [references/build-all.md](references/build-all.md), then load each phase
  reference only when that phase begins.
- For `status`, inspect the outcomes named in the task and report verified local and remote state;
  do not infer completion from file presence alone.

## Completion

Report the task path, selected mode, completed and skipped operations, verified local and remote
outcomes, and any exact blocker. Never describe a merge as deployment or shipment.
