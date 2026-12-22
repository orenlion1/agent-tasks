# Planning

For `plan` (including `build-all`), apply [effective locations](workflow-artifact-naming.md).

- Require and read `docs/tasks/TASK-{slug}.md` then its `docs/specs/SPEC-{slug}.md`.
  Invoke `using-agent-skills` with only those paths, `plan`, required
  `docs/plans/PLAN-{slug}.md` with Ticket Inventory and boundary (no production code
  or deployment). Never paste upstream instructions or substitute generic plans.
- Preserve requirements and scope. State exclusions. Order the smallest independently
  verifiable tickets by dependency. Give each scope, acceptance criteria, tests,
  dependencies and observable completion.
- Before inventory creation or sync, read `Ticket surface`, materialize and validate
  [ticket-statuses.md](ticket-statuses.md), then apply [tickets.md](tickets.md).
- Pass the [visualization gate](visualization-gate.md) before completion or reuse
  and before any Jira write. Recheck diagrams affected by sync.
- Only synchronize with current authority. Direct `build-all` grants it. Without
  authority use `Pending Jira sync`. Under direct `build-all`, initialize the live
  comment for each verified child Jira key read back during planning before the next
  user-visible feedback.
- Resume incomplete planning or sync preserving verified identities. Verify every
  acceptance test maps to tickets and authorized writes have live Jira read-backs.
