# Ticket Table Template

## Objective

Review the current specification and implementation plan, then produce a dependency-ordered set of implementation tickets. Do not implement the tickets.

Use only evidence from the current specification, plan, and repository. State material gaps or assumptions explicitly instead of inventing requirements.

Before producing the ticket inventory, explicitly invoke `$agent-skills:using-agent-skills` to route ticket-planning work. Every generated ticket must carry the router invocations required to execute and finalize that ticket without hard-coding downstream skill names.

Read and apply the planning-only path in
[ACTION_ITEMS-jira.md](~/dev/adlc/ACTION_ITEMS-jira.md), and run
`python3 ~/dev/adlc/tests/test_jira_sync_contract.py` before changing the inventory. This template
still does not authorize external Jira creation or transitions.

## Ticketing and Approval

Read `Jira Project`, `Epic`, and `Release` from the `Ticketing` section of the invoking `TASK.md`. Inherit those values on every generated ticket, and leave missing values explicitly unspecified instead of inferring them.

Resolve the exact Ticket Inventory file in the user's affected repository, defaulting to `<target-repo>/tasks/plan.md` when the user has not specified another file. Before generating tickets or changing that file, prompt the user: `Generate tickets and update the Ticket Inventory in <target-file> using Jira Project <value>, Epic <value>, and Release <value>?`

Proceed only after explicit approval. If approval is not provided, stop without generating tickets or modifying any Ticket Inventory.

## Template and Output Contract

This shared `~/dev/adlc/TICKET-TABLE.md` file is a reusable template only. Never append generated tickets, task-specific evidence, or execution results to this file, and never modify it while running a target repository's task workflow.

After approval, append the complete generated output to the approved file in the user's affected repository after the implementation-plan content. Default to the target repository's `tasks/plan.md`. Use this boundary and heading:

```markdown
---

## Ticket Inventory
```

The appended section must contain the inventory table, ticket details, routing gates, and execution analysis defined below. Do not replace, truncate, or rewrite the implementation-plan content above it. On a rerun for the same task, update that task's existing appended `## Ticket Inventory` section instead of appending a duplicate.

## Required Output

### 1. Ticket Inventory

Start the appended `## Ticket Inventory` section with a compact Markdown table containing one row per ticket:

| Column | Required content |
| --- | --- |
| Ticket ID | Stable, unique identifier |
| Title | Concise, outcome-oriented title |
| Specification reference | Path or link to the governing specification, or an explicit missing-specification note |
| Jira Key | `Pending Jira sync` during planning; only a live, read-back-verified key afterward |
| Status | `To Do` during planning; afterward, only the live, read-back-verified Jira status |
| Jira Project | Value inherited from `TASK.md`, or `Unspecified` |
| Epic | Epic name or ticket ID inherited from `TASK.md`, or `Unspecified` |
| Release | Release name inherited from `TASK.md`, or `Unspecified` |
| Dependencies | Ticket IDs that must complete first, or `None` |
| Blocks | Ticket IDs that cannot start until this ticket completes, or `None` |
| Parallel group | Execution group name or number, or `Sequential` |
| Required router invocations | `$agent-skills:using-agent-skills` invocation for every applicable ticket gate |
| Files likely touched | Specific paths or bounded path patterns |
| Estimated size | `S`, `M`, or `L`, calibrated for one focused session |

Order the rows by dependency, then by recommended execution order within each parallel group.

### 2. Ticket Details

After the inventory, add a section for each ticket containing:

- Ticket ID and title
- Specification reference: path or link to the governing specification; explicitly state when it
  is missing
- Jira Key (`Pending Jira sync` during planning) and Status (`To Do` during planning)
- Jira Project, Epic, and Release inherited from `TASK.md`
- Goal and scope boundary
- Acceptance criteria expressed as verifiable outcomes
- Exact verification commands or runtime evidence required
- Dependencies and blocked tickets
- Parallel group and coordination constraints
- Required router invocations in lifecycle order
- Files likely touched
- Estimated size and the reason for it

Keep acceptance criteria specific enough to determine whether the ticket is complete. Distinguish focused checks from broader repository-required gates.

### 3. Ticket Execution Routing Gates

For every ticket, require these explicit router invocations in order:

1. Invoke `$agent-skills:using-agent-skills` to route implementation and testing work.
2. Invoke `$agent-skills:using-agent-skills` again to route any frontend, API, public-interface, or module-contract work.
3. Invoke `$agent-skills:using-agent-skills` to route review work before the ticket is eligible to merge.
4. Invoke `$agent-skills:using-agent-skills` to route commits, pushes, pull requests, merges, or other Git finalization.

Repeat the router invocation at each gate so changes to `$agent-skills:using-agent-skills` routing apply without requiring ticket-template updates.

### 4. Execution Analysis

Conclude with:

- Recommended execution waves
- Coordination risks for tickets proposed in parallel
- Tickets that must remain sequential, with the reason
- Unresolved specification or planning gaps that block reliable ticketing

## Parallelization Rules

Place tickets in the same parallel group only when all of the following are true:

1. No unresolved dependency exists between them.
2. They do not modify overlapping files, shared contracts, migrations, or generated artifacts.
3. They can be independently tested, reviewed, and merged.
4. Each ticket leaves the repository in a working state.

When uncertain, keep the tickets sequential and explain the constraint.

## Constraints

- Keep each ticket small enough for one focused implementation session.
- Limit each ticket to approximately five files unless the specification or repository structure makes that impractical; explain every exception.
- Preserve the lifecycle, testing, review, security, deployment, and repository policies already in force.
- Use the exact `$agent-skills:using-agent-skills` router invocation instead of the prose “Agent Skills” or a hard-coded downstream skill.
- Do not create external tracker issues, implement code, or edit source/configuration files.
- Do not create or transition Jira issues while using this planning-only template. A later
  execution/synchronization instruction must follow `RUN-PLAN.md` and `ACTION_ITEMS-jira.md`.
- The only target-repository mutation authorized by this template is appending or updating the task-specific `## Ticket Inventory` section in the user-approved target file after ticket-generation approval.
- Never modify template files under `~/dev/adlc` during task execution, including `TASK.md`, `TASK-WORKFLOW.md`, and `TICKET-TABLE.md`; changes to those templates require a separate explicit request.
