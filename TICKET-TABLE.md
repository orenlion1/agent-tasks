# Ticket Table

## Objective

Review the current specification and implementation plan, then produce a dependency-ordered set of implementation tickets. Do not implement the tickets or modify repository files.

Use only evidence from the current specification, plan, and repository. State material gaps or assumptions explicitly instead of inventing requirements.

## Required Output

### 1. Ticket Inventory

Start with a compact Markdown table containing one row per ticket:

| Column | Required content |
| --- | --- |
| Ticket ID | Stable, unique identifier |
| Title | Concise, outcome-oriented title |
| Dependencies | Ticket IDs that must complete first, or `None` |
| Blocks | Ticket IDs that cannot start until this ticket completes, or `None` |
| Parallel group | Execution group name or number, or `Sequential` |
| Files likely touched | Specific paths or bounded path patterns |
| Estimated size | `S`, `M`, or `L`, calibrated for one focused session |

Order the rows by dependency, then by recommended execution order within each parallel group.

### 2. Ticket Details

After the inventory, add a section for each ticket containing:

- Ticket ID and title
- Goal and scope boundary
- Acceptance criteria expressed as verifiable outcomes
- Exact verification commands or runtime evidence required
- Dependencies and blocked tickets
- Parallel group and coordination constraints
- Files likely touched
- Estimated size and the reason for it

Keep acceptance criteria specific enough to determine whether the ticket is complete. Distinguish focused checks from broader repository-required gates.

### 3. Execution Analysis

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
- Do not create external tracker issues, implement code, edit configuration, or modify repository files.
