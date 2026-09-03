# Implementation

Use this reference only for `implement` or when `build-all` reaches implementation.

- Require the hydrated task, matching specification, and matching plan with a Ticket Inventory.
- When this reference is loaded by a direct `implement` invocation, treat that invocation as
  bounded Jira-write and commit, push, and protected-merge authority for the configured parent
  Epic, current Ticket Inventory, task-owned branches, and evidence updates. Create, update, and
  transition those Jira issues as required; publish and merge the corresponding task-owned changes
  without asking for separate authority. When `build-all` reaches this reference, use only the
  authority granted by the `build-all` instruction.
- This authority does not grant release or deployment authority. Never bypass credentials,
  independent approval, branch protection, required checks, or repository policy.
- Invoke `$agent-skills:using-agent-skills` to route implementation for the current ticket. Apply
  the complete repository lifecycle and every selected specialist skill.
- Work ticket by ticket in dependency order. Before each ticket, verify prerequisites, live Jira
  identity when applicable, repository/worktree state, and the expected base revision. Transition
  the ticket and record its status per the Status Lifecycle in [tickets.md](tickets.md).
- Implement the smallest complete vertical slice. For behavioral changes, observe the focused test
  fail before production changes, make the minimum implementation, refactor while green, then run
  broader required checks.
- Review the complete ticket diff across correctness, readability, architecture, security, and
  performance. Resolve all blocking findings.
- Use focused commits and the repository's protected path. A direct `implement` invocation already
  authorizes the required commit, push, pull-request, and protected-merge operations.
- When a ticket reaches its terminal state and Jira-write authority exists, post that ticket's
  feedback comment per [tickets.md](tickets.md). The comment projects evidence the plan already
  records; it is never read back as state, and a failed comment does not reverse a verified merge.
- Update the Ticket Inventory only from verified local and remote outcomes. Under direct
  `implement` authority, transition Jira status only after its required evidence exists; under
  `build-all`, also require Jira-write authority from its instruction.
- Stop on a failed gate, dependency conflict, scope ambiguity, missing external authority for an
  operation not granted above, or deployment boundary. Do not continue to the next ticket after an
  incomplete current ticket.
