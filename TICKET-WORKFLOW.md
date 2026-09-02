# Ticket Table Template

## Objective

Review the current specification and implementation plan, then produce a dependency-ordered set of implementation tickets. Do not implement the tickets.

Use only evidence from the current specification, plan, and repository. State material gaps or assumptions explicitly instead of inventing requirements.

## Artifact Filename Convention

Every task specification and implementation plan must embed the Epic identity from `TASK.md` in
its filename. Use the Epic ticket ID when one is provided; otherwise use a filesystem-safe slug of
the Epic name. Use the task's `# Task Title` as `{slug}`. Preserve the same `{epic-or-ticket-id}`
prefix and task slug across both artifacts:

```text
docs/specs/SPEC-{epic-or-ticket-id}-{slug}.md
docs/plans/PLAN-{epic-or-ticket-id}-{slug}.md
```

Normalize the embedded identity and slug by lowercasing, replacing runs of non-alphanumeric
characters with single hyphens, trimming hyphens, and retaining the ticket ID's letters and digits
(for example, `SAMPLE-0623` becomes `adlc-123`). Do not create a generic `spec.md`, `plan.md`, or
unidentified `tasks/plan.md` when the Epic value is available. If the Epic is missing or is still a
placeholder, stop and request it before creating either artifact.

Before producing the ticket inventory, explicitly invoke `$agent-skills:using-agent-skills` to route ticket-planning work. Every generated ticket must carry the router invocations required to execute and finalize that ticket without hard-coding downstream skill names.

Read and apply the Jira ticket creation and synchronization rules in this document, and run
`python3 ~/dev/adlc/tests/test_jira_sync_contract.py` before changing the inventory. This template
supports creating and modifying the corresponding Jira tickets during ticket planning.

Require non-placeholder Jira
Project and Epic values from `TASK.md`; Release remains optional. Initialize each planned row with
`Jira Key: Pending Jira sync` and `Status: To Do`; never invent a Jira key, status, URL, or remote
evidence. Create or modify Jira tickets only for the current Ticket Inventory and persist live
read-back evidence in the plan. If the configured Epic does not exist, create that single parent Epic
from the non-placeholder Epic value before creating or modifying its child tickets, then read back and
record its Jira key, project, summary, and status.

## Ticketing and Synchronization

Read `Jira Project`, `Epic`, and `Release` from the `Ticketing` section of the invoking `TASK.md`.
`Jira Project` and `Epic` are mandatory: if either is missing or still contains placeholder text,
stop before generating or modifying the Ticket Inventory and ask for that exact value. `Release` is
optional; leave it explicitly `Unspecified` when absent rather than inferring it. Inherit the
validated values on every generated ticket. A non-placeholder Epic value is sufficient authority to
create the configured parent when an all-page duplicate search finds no matching Epic.

Resolve the exact Ticket Inventory file in the user's affected repository as
`<target-repo>/docs/plans/PLAN-{epic-or-ticket-id}-{slug}.md`, using the same filesystem-safe identity
prefix and slug as the specification. Generate or modify the corresponding Jira tickets and update
the Ticket Inventory in `<target-file>` using the verified Jira Project, Epic, and Release values.
Read back every remote change and persist its verified mapping and status in the plan.

## Template and Output Contract

This shared `~/dev/adlc/TICKET-WORKFLOW.md` file is a reusable template only. Never append generated tickets, task-specific evidence, or execution results to this file, and never modify it while running a target repository's task workflow.

After approval, append the complete generated output to the approved `docs/plans/PLAN-{epic-or-ticket-id}-{slug}.md` file in the user's affected repository after the implementation-plan content. Use this boundary and heading:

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
| Jira evidence | `Pending Jira sync` during planning; afterward, a link or concise reference to the ticket's verified mapping and latest transition read-back |
| Jira Project | Mandatory non-placeholder value inherited from `TASK.md` |
| Epic | Mandatory non-placeholder epic name or ticket ID inherited from `TASK.md` |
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
- Jira evidence (`Pending Jira sync` during planning); execution must replace it with the mapping
  outcome (`Mapped` or `Created`), verified project, parent, issue type, summary, status, latest
  transition/read-back evidence, local inventory update, and any divergence or partial failure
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

### 3. Jira Synchronization Evidence

Add a batch-level evidence section after the ticket details. During planning, initialize its state
as `Pending Jira sync` and do not invent remote evidence. During execution, `PLAN-WORKFLOW.md` updates it
with:

- The configured project, verified parent, planned child issue type, and Release/fixVersion result
- The all-page project-wide and parent-wide duplicate-search evidence
- The complete stable-local-ID-to-Jira-key operation map and whether each child was mapped or
  created
- Each child's read-back-verified key, parent, issue type, summary, status, and local-row update
- The parent epic's start and completion transitions and read-backs
- Pull request, merge revision, required deployment revision, and applicable live-read-back evidence
- Success and failure counts, partial failures, Jira/local divergence, and the next safe action

Keep the section concise by linking to durable remote evidence where available. Never substitute a
command exit status, an intended transition, or an unverified URL for a read-back result.

### 4. Ticket Execution Routing Gates

For every ticket, require these explicit router invocations in order:

1. Invoke `$agent-skills:using-agent-skills` to route implementation and testing work.
2. Invoke `$agent-skills:using-agent-skills` again to route any frontend, API, public-interface, or module-contract work.
3. Invoke `$agent-skills:using-agent-skills` to route review work before the ticket is eligible to merge.
4. Invoke `$agent-skills:using-agent-skills` to route commits, pushes, pull requests, merges, or other Git finalization.

Repeat the router invocation at each gate so changes to `$agent-skills:using-agent-skills` routing apply without requiring ticket-template updates.

### 5. Execution Analysis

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
- Do not create external tracker issues other than the corresponding Jira tickets, implement code,
  or edit source/configuration files.
- Jira ticket creation, modification, parent-Epic creation, and transitions are permitted for the
  current Ticket Inventory when the verified project, Epic value, and target plan are available.
- The target-repository mutation authorized by this template is appending or updating the task-specific
  `## Ticket Inventory` section in the target plan.
- Never modify template files under `~/dev/adlc` during task execution, including `TASK.md`, `TASK-WORKFLOW.md`, and `TICKET-WORKFLOW.md`; changes to those templates require a separate explicit request.
