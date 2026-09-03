# Deployment Verification

Use this reference only for `verify` or when `build-all` reaches deployment verification.

- Require the hydrated task with a completed `Initialization Record` and the matching plan with a
  Ticket Inventory that records each ticket's merge evidence.
- Invoke the `using-agent-skills` router to route runtime verification for the configured
  deployment path. The path itself is the repository's, not a skill's; routed skills inform how to
  read it back, never whether to deploy.
- Identify the repository-configured release and deployment path. A merge is not a deployment.
- Verify the exact revision, successful build artifact, deployment result, and proportionate live
  read-back. Do not infer live state from a workflow dispatch or merge event.
- If GitHub Actions with AWS OIDC is configured, use it for AWS deployment. Do not fall back to a
  local AWS write without the user's separate, specifically scoped authorization.
- Resolve the AWS Region before regional operations and remain within the configured allowlist.
- Monitor required checks and deployments to a terminal state when the current instruction grants
  that authority.
- Close or transition Jira work only per the Status Lifecycle in [tickets.md](tickets.md): read it
  before any transition, require the acceptance evidence, merge, deployment, and live verification
  it names, and require Jira mutation authority from the current instruction. When a ticket reaches
  its terminal state here and Jira-write authority exists, post its feedback comment per
  [tickets.md](tickets.md).
- Report skipped, unavailable, failed, or externally blocked verification explicitly.
