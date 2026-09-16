# Agentic Review Surfaces

Schema: `agent-task-review-surfaces/v1`

## Surface: `github-copilot-pull-request-reviewer`

- **Enabled:** `false`
- **Required:** `false`
- **Review on push:** `false`
- **Review draft pull requests:** `false`
- **Ticket status event:** `pull-request-opened`

This deterministic fixture disables external review only. Mandatory local review and delivery gates
remain active.
