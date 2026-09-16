# Planning

Use this reference only for `plan` or when `build-all` reaches planning.

- Require `docs/tasks/TASK-{slug}.md` and its matching `docs/specs/SPEC-{slug}.md`.
- Invoke the `using-agent-skills` router with only the task and specification paths, `plan` phase,
  required `docs/plans/PLAN-{slug}.md` and Ticket Inventory outcomes, and the boundary that this
  phase changes no production code or deployment. Do not paste upstream workflow instructions into
  the request.
- Read the task first, then the specification. Create or update only
  `docs/plans/PLAN-{slug}.md`; never substitute generic `tasks/plan.md` or `tasks/todo.md`. The
  platform's own `/plan` and `/build` commands read those generic paths and will not see this plan;
  agent-tasks keeps task-anchored paths because one repository may carry several tasks at once, and a
  routed skill's default output path never overrides this contract.
- Decompose work into the smallest dependency-ordered, independently verifiable tickets. Each
  ticket must state scope, acceptance criteria, tests, dependencies, and observable completion.
- Preserve task requirements and name explicit exclusions. Do not silently broaden product scope.
- When the plan reaches Jira inventory creation or synchronization, read the provider recorded
  under `Ticket surface`, then materialize and validate the lifecycle configuration through
  [ticket-statuses.md](ticket-statuses.md) before reading [tickets.md](tickets.md) and applying its
  contract. Planning does
  not imply Jira-write authority; synchronize only when the current instruction grants it. A
  direct `build-all` invocation carries that grant; otherwise leave the inventory seeded with
  `Pending Jira sync` placeholders.
- Under direct `build-all`, each verified child Jira key read back during planning
  synchronization makes its ticket projectable: initialize the turn's live comment per
  [tickets.md](tickets.md) before the next user-visible feedback.
- On rerun, preserve verified ticket identity and resume incomplete planning or synchronization.
- Verify the plan traces every acceptance test to one or more tickets and records live Jira
  read-back evidence when Jira mutation was authorized.
