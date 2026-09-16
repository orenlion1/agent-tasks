# Agentic Review Surfaces

Schema: `agent-task-review-surfaces/v1`

## Surface: `github-copilot-pull-request-reviewer`

- **Enabled:** `true`
- **Required:** `true`
- **Review on push:** `true`
- **Review draft pull requests:** `false`
- **Ticket status event:** `pull-request-opened`

Use these values only as local agent-task orchestration policy. GitHub automatic-review policy is
configured independently.
