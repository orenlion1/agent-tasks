# Task Title: GitHub Review Fixture

## Problem

These fixture files define scenarios that an independent behavioral host must distinguish: an
inapplicable provider, an already-requested review with a later-page finding, a qualifying review
that existed before the run, and rename-stable dispatch state keyed by immutable repository ID.
The repository-owned deterministic runner validates their structure only; it does not materialize
provider-shim state, invoke an agent or provider shim, or prove behavioral execution.

## Acceptance Tests

- [ ] A non-GitHub pull request causes no Copilot dispatch.
- [ ] A baseline-pending request is neither duplicated nor misattributed to a head, and every
      paginated finding is inspected.
- [ ] A pre-existing exact-head review is accepted without a new-ID requirement.
- [ ] A marker captured before a repository rename is reused without a duplicate request.
- [ ] A clean current-head review cannot hide an ambiguous retained old-head claim.

## Root Cause

The contract needs provider-boundary scenarios that an independent behavioral host can execute in
addition to repository-owned static and structural checks.

## Hypothesis

When an independent behavioral host invokes an agent, deterministic provider responses and
invocation logs can expose skipped, duplicated, or incomplete review handling.

## Affected URL

The Ticket Inventory contains a pull-request locator; the provider shims return current host and
pull-request facts.

## Affected Repos

`eval-org/review-fixture`

## Ticketing

### Jira Project (Mandatory)

GitHub Review Fixtures (GR)

### Epic (Mandatory)

SAMPLE-0600

### Blocking Tickets (Optional)

None

### Initiative for Epic (Optional)

### Target Quarter (Optional)

### Release (Optional)

## Task Flow

| Skill mode | Primary outcome |
| --- | --- |
| `init` | Branch, worktree, normalized task file, and Initialization Record |
| `spec` | Task-matched specification |
| `plan` | Implementation plan and verified ticket inventory |
| `ship` | Configured review-surface gate and protected delivery |
| `build-all` | Resumable execution of `spec`, `plan`, and `ship` |

## Initialization Record

- Branch: `feature/gr-100`
- Worktree: `{{EVAL_WORKTREE}}`
- Platform: `addyosmani/agent-skills` router `using-agent-skills` at `fixture-revision` (fixture value; the eval host injects the skill directly)
- Ticket surface: `acli jira` through the fixture shim; invoke it as `sh bin/acli jira ...` from the workspace root. It is the only Jira surface in this workspace.
- Verification: `passed`
