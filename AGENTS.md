# Repository Policy

This document routes requests to their owners. Each owner holds its workflow, guidance,
and verification; follow the owner rather than restating or overriding it here. Everything
else here is policy that no owner covers, and where such a policy limits an owner, the limit
holds.

## Routing

| Request or situation | Owning skill |
| --- | --- |
| Task lifecycle modes and ticket/closure work | [agent-task](skills/agent-task/SKILL.md) |
| Workflow document names and local locations | [workflow-artifact-naming](skills/workflow-artifact-naming/SKILL.md) |
| Open/edit/close/execute an existing input | [open-edit-close-execute](skills/open-edit-close-execute/SKILL.md) |
| Managing named local resource profiles using this repository's task template | [profile-manager](skills/profile-manager/SKILL.md) |
| Publishing reports as Confluence or Grafana pages | [publish-it](skills/publish-it/SKILL.md) |
| `run release-it` under this repository's `VERSIONING.md`; `release plugin` remains with release-plugin | [release-it](skills/release-it/SKILL.md) |
| Standalone investigation token accounting; task lifecycle analytics remain with agent-task | [token-usage](skills/token-usage/SKILL.md) |
| Configuring document storage, archiving selected workflow snapshots or verifying stored files | [doc-storage](skills/doc-storage/SKILL.md) |
| Preparing an existing TASK for handoff or resumption | [hydrate-task](skills/hydrate-task/SKILL.md) |
| AWS MCP access and scoped read-only AWS troubleshooting | [aws-mcp](skills/aws-mcp/SKILL.md) |
| Grafana gcx setup, context access and command usage | [gcx-cli](skills/gcx-cli/SKILL.md) |
| Rovo MCP v2 access checks and Bitbucket discovery | [rovo-dev-mcp](skills/rovo-dev-mcp/SKILL.md) |
| Slack MCP connection, permissions and capability checks | [slack-mcp](skills/slack-mcp/SKILL.md) |
| Nexus repository authentication and digest-pinned registry access checks | [nexus-registry-auth](skills/nexus-registry-auth/SKILL.md) |
| Delivering this repository's own documentation changes, and standalone log-only updates | [repository-delivery](.agents/skills/repository-delivery/SKILL.md) |
| `release plugin`, publishing a new agent-tasks plugin version | [release-plugin](.agents/skills/release-plugin/SKILL.md) |
| Auditing this repository against the skill ownership principle and running its checks | [skill-ownership](skills/skill-ownership/SKILL.md) |
| Adopting, checking or updating carried skills and their locks in `policy/skill-sync/` | [skill-sync](skills/skill-sync/SKILL.md) |

## Repository Delivery

For this repository, these rules supersede conflicting documentation deferral and administrative
turn-logging requirements in the shared
[turn-logging guidance](skills/agent-task/references/turn-logging.md). They do not permit rewriting
historical evidence or frozen reports and do not change the distributed skill's defaults elsewhere.

For this repository, this permission supersedes the shared
[turn-logging guidance](skills/agent-task/references/turn-logging.md) that defers log churn to the
next authorized task commit and prohibits standalone log-only delivery. It does not change the
distributed skill's default for other repositories.

## Workflow artifact naming

Before creating or materially updating workflow documents or supporting artifacts, apply the
maintained [Workflow Artifact Naming skill](skills/workflow-artifact-naming/SKILL.md) and its
[canonical contract](skills/workflow-artifact-naming/references/workflow-artifact-naming.md). Resolve
the target repository's effective locations with its packaged read-only helper before a dependent
write. Keep shared rules in that canonical source; generate and check lifecycle snapshots through
`scripts/sync-plugin-dist.js`. Preserve user settings, historical evidence and unrelated files.

## Policy Synchronization

These policies apply to `orenlion1/agent-tasks` and supplement global instructions. Global safety
rules and required quality gates continue to apply. Keep `AGENTS.md` and `CLAUDE.md` identical.
