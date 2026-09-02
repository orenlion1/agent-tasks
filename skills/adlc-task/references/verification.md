# Deployment Verification

Use this reference only for `verify` or when `build-all` reaches deployment verification.

- Identify the repository-configured release and deployment path. A merge is not a deployment.
- Verify the exact revision, successful build artifact, deployment result, and proportionate live
  read-back. Do not infer live state from a workflow dispatch or merge event.
- If GitHub Actions with AWS OIDC is configured, use it for AWS deployment. Do not fall back to a
  local AWS write without the user's separate, specifically scoped authorization.
- Resolve the AWS Region before regional operations and remain within the configured allowlist.
- Monitor required checks and deployments to a terminal state when the current instruction grants
  that authority.
- Close or transition Jira work only when its acceptance evidence, merge, deployment, and live
  verification requirements are actually satisfied and Jira mutation is authorized.
- Report skipped, unavailable, failed, or externally blocked verification explicitly.
