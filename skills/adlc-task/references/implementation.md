# Implementation

Use this reference only for `implement` or when `build-all` reaches implementation.

- Require the hydrated task, matching specification, and matching plan with a Ticket Inventory.
- Invoke `$agent-skills:using-agent-skills` to route implementation for the current ticket. Apply
  the complete repository lifecycle and every selected specialist skill.
- Work ticket by ticket in dependency order. Before each ticket, verify prerequisites, live Jira
  identity when applicable, repository/worktree state, and the expected base revision.
- Implement the smallest complete vertical slice. For behavioral changes, observe the focused test
  fail before production changes, make the minimum implementation, refactor while green, then run
  broader required checks.
- Review the complete ticket diff across correctness, readability, architecture, security, and
  performance. Resolve all blocking findings.
- Commit and publish only when authorized. Use focused commits and the repository's protected path.
- Update the Ticket Inventory only from verified local and remote outcomes. Transition Jira status
  only when authorized and after its required evidence exists.
- Stop on a failed gate, dependency conflict, scope ambiguity, missing external authority, or
  deployment boundary. Do not continue to the next ticket after an incomplete current ticket.
