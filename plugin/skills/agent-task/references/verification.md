# Deployment Verification

Use this reference only for `verify` or when `build-all` reaches deployment verification.

- Require the hydrated task with a completed `Initialization Record`, including `Ticket surface`,
  and the matching plan with a Ticket Inventory that records each ticket's merge evidence.
- Invoke the `using-agent-skills` router to route runtime verification for the configured
  deployment path. The path itself is the repository's, not a skill's; routed skills inform how to
  read it back, never whether to deploy.
- Identify the repository-configured release and deployment path. A merge is not a deployment.
- Require release and deployment authority from the current instruction before running that path.
  A direct `build-all` grant includes that release and deployment authority; a direct `verify`
  invocation does not. Explicit authority never selects a different path or bypasses its gates.
- Verify the exact revision, successful build artifact, deployment result, and proportionate live
  read-back. Do not infer live state from a workflow dispatch or merge event.
- Deploy and read back only through the repository's configured release path and the constraints
  the repository writes down for it (a constraints file, a workflow, a documented target
  allowlist). Never substitute a local write to the target platform for that path without the
  user's separate, specifically scoped authorization. Operator policy such as a cloud identity
  mechanism or a region allowlist belongs to the repository, not to this skill.
- Record the deployed revision and the live read-back in the ticket's `### Ticket Evidence` section
  per [tickets.md](tickets.md).
- Monitor required checks and deployments to a terminal state when the current instruction grants
  that authority.
- Close or transition Jira work only per the Status Lifecycle in [tickets.md](tickets.md): read it
  before any transition, require the acceptance evidence, merge, deployment, and live verification
  it names, and require Jira mutation authority from the current instruction. When a ticket reaches
  its terminal state here and Jira-write authority exists, post its feedback comment per
  [tickets.md](tickets.md).
- Report skipped, unavailable, failed, or externally blocked verification explicitly.
