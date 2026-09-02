# Run Plan Ticket by Ticket

Implement `docs/plans/PLAN-{epic-or-ticket-id}-{slug}.md` ticket by ticket in dependency order, using the
identity-bearing plan filename established by `TASK-WORKFLOW.md`.

Before any Jira or local status mutation, read and apply the Jira execution/synchronization contract
in this document and run `python3 ~/dev/adlc/tests/test_jira_sync_contract.py`. Complete the
batch-wide duplicate, project/parent, issue-type, release, local-inventory, and transition preflight
before the first Jira write. Persist and read back every mapping and state change; a partial batch is
not synchronized.

Treat this instruction as explicit `merge` authority for every ticket in the current Ticket
Inventory. Follow `AGENTS.md`, all repository quality gates, branch protection, and the required
skill lifecycle. Do not deploy or ship unless separately authorized. For a ticket that requires an
AWS deployment, use the repository's configured deployment path only after separate deployment or
`ship` authority; green CI alone does not authorize an AWS write.

## Status Tracking

1. Ensure the Ticket Inventory in `docs/plans/PLAN-{epic-or-ticket-id}-{slug}.md` has `Jira Key` and `Status` columns. Planning-only
   rows begin as `Pending Jira sync` / `To Do`; execution replaces them only with verified live
   values.
2. Valid statuses are `To Do`, `In Progress`, `Blocked`, and `Done`.
3. Keep the Ticket Inventory and the corresponding Jira issue synchronized.
4. Work on only one ticket at a time unless the inventory explicitly identifies independently
   mergeable parallel tickets.
5. Never mark a ticket `Done` until its pull request has been merged and the merge is verified from
   the remote. If the ticket requires a push to AWS, do not mark it `Done` until the push has
   completed and the deployed revision has been verified.

## Jira Execution and Synchronization Contract

Jira authority is limited to the configured project, the Epic value in `TASK.md`, and the current
Ticket Inventory. Ticket planning and implementation may create the configured parent Epic when it is
missing, create or modify its corresponding child issues, and transition those issues under this
contract. This does not authorize unrelated edits, permission bypasses, fabricated metadata, or bulk
mutation selected only by a broad project query.

Complete the entire read-only preflight before the first Jira write:

1. Verify every local row has a unique stable Ticket ID and that the inventory is writable. Reject
   duplicate IDs, placeholder Jira Project or Epic values, missing Jira configuration, ambiguous
   target files, or unrelated local changes that make a safe update impossible. Repeated titles are
   valid only when stable IDs make local rows and live matches unambiguous.
2. Resolve live Jira access, the configured project, planned issue types, and any explicitly required
   Release/fixVersion. Search all pages for the configured Epic. If exactly one matching Epic exists,
   read it back and verify that it belongs to the project. If no matching Epic exists, create exactly
   one parent Epic from the non-placeholder Epic value in `TASK.md`, read it back, and verify its key,
   project, summary, and status before proceeding. If multiple or conflicting parent candidates exist,
   stop and report every candidate. Release is otherwise optional.
3. Look up each non-placeholder Jira Key already stored in the inventory first. Read it directly
   and verify project, parent, issue type, stable local ID, summary, and status. If it conflicts
   with the local ID or verified parent, stop rather than falling through to creation.
4. Query every result page, including closed issues, with both project-wide stable-ID searches and
   parent-wide child-ID and normalized-summary searches. For an unmapped row, the stable local ID
   is the primary identity; a normalized summary is secondary corroboration (trim, collapse
   whitespace, compare case-insensitively, and retain punctuation). Map one unambiguous existing
   child instead of creating a duplicate. If candidates disagree, multiply, or have the wrong
   project or parent, stop and report every candidate.
5. Build and verify the complete parent-and-child Jira operation map and every proposed create before
   executing any create. Include the missing parent Epic creation when the duplicate search found no
   matching Epic. One preflight failure stops the whole batch and prevents an avoidable partial prefix.

For each mapped row, read back and verify key, parent, issue type, summary, and status before
updating the local row. For each unmapped row, create exactly one child under the verified parent,
carrying its stable ID, goal, acceptance criteria, dependencies, and release text in non-invented
fields or the description. Read it back and immediately persist the verified key, status, and
mapping evidence. Resolve Release/fixVersion from live metadata; never invent a version, key,
status, URL, or completion evidence. If an explicitly required fixVersion is absent, stop before
mutation; otherwise leave it unset and retain the release text in the description or inventory.

If a Jira write, read-back, or local update fails, stop before further mutation and preserve the
returned key and last verified remote state. On retry, repeat the full preflight and map by stable
local ID; never create a replacement because a local row is stale. Use only live-available
transitions. At execution start, verify or transition the parent to `In Progress`; leave queued
children `To Do`; transition each child to `In Progress` at pickup and read it back before
implementation. If work began before synchronization, reconcile only to evidence-backed state,
preserve real transition history. For a newly created `To Do` child, preserve a real `To Do` to
`In Progress` history before any later `Done` transition and add a reconciliation note when
supported. For a mapped issue, read current status and available history first. Never backdate,
fabricate, or move an issue backward solely to synthesize history. If Jira is ahead of
merge/deployment evidence, leave it unchanged and stop.

Do not mark a child `Done` until its pull request is merged through the protected path and read back
from the remote. When applicable, require exact deployed-revision and live read-back evidence. Then
read back key, parent, issue type, summary, status, and resolution, update the local row, and record
the pull request, merge revision, and deployment evidence. Do not mark the parent `Done` until every
child and every scope-wide gate is verified. Report every local ID as mapped or created, all
transitions and read-backs, local updates, success and failure counts, partial failures, divergences,
and the next safe action. A partial batch is never synchronized or complete.
If a required transition or connector operation is unavailable, fail closed: keep the last verified
status, do not claim completion, and report the exact ticket, attempted operation, observed state,
and next safe action.

## Jira Batch Preflight

Before selecting the first ticket:

1. Refresh the protected target branch, verify a clean task-owned baseline, and create a focused
   Jira-synchronization branch before any Jira write.
2. Confirm the Jira Project and Epic are present, non-placeholder values inherited from `TASK.md`.
   Search all pages for the configured parent Epic. Reuse and verify one match, or create exactly one
   parent Epic when no match exists, then read back its key, project, summary, and status before
   continuing. Release remains optional unless explicitly required as a Jira fixVersion.
3. Complete the read-only preflight for the entire inventory. Resolve the stored Jira keys first,
   then build the complete local-ID-to-Jira-key operation map using all-page, project-wide and
   parent-wide searches, including closed issues. Verify every proposed create before executing
   any create.
4. Stop the entire batch before mutation on an ambiguous ID/title match, invalid project/parent,
   unsupported issue type, unavailable connector/transition, unsafe local inventory, or missing
   explicitly required Jira fixVersion.
5. Map each unambiguous existing child and create exactly one child for each verified missing row.
   When the parent Epic was missing, create it exactly once before creating children. After each
   operation, read back the key, parent, issue type, summary, and status; immediately
   persist the verified values and mapping evidence in the Ticket Inventory. If a remote write,
   read-back, or local update fails, stop before the next mutation and preserve the partial evidence.
6. Transition the verified parent epic to `In Progress` using an available live transition, read it
   back, and record the result in the batch-level Jira Synchronization Evidence section. If it is
   already active, record the verified current state instead of replaying a transition.
7. Commit the complete mapping and parent-start evidence, push the synchronization branch, open a
   focused pull request, satisfy required checks, merge through the protected path, and read back
   the pull request and target branch. Do not begin ticket implementation until this evidence is on
   the protected target branch. If publication or merge fails, stop with Jira/local divergence
   reported and retain the pushed recovery branch or last safe local state.

## Per-Ticket Workflow

For each ticket:

1. Refresh the protected target branch and confirm the preceding dependencies are `Done`.
2. Select the next eligible ticket.
3. Create a focused ticket branch from the refreshed target branch.
4. Transition its Jira issue to `In Progress` using an available transition, read the issue back,
   and update its Ticket Inventory status and Jira evidence before implementation begins.
5. Commit and push the verified `In Progress` inventory update as the first change on the ticket
   branch. If the push fails, stop before implementation and report the Jira/local divergence.
6. Reinvoke `$agent-skills:using-agent-skills` at every routing gate required by the ticket.
7. Implement only that ticket's scope using test-driven development:
   - Observe the required failing test before changing production behavior.
   - Implement the minimum complete change.
   - Refactor while green.
   - Run focused tests and all repository-required broader gates.
8. Review the complete ticket diff and resolve every Critical or Required finding.
9. Create focused, bisectable commits; push the branch; create or update its pull request; monitor
   required checks; fix in-scope failures; and merge through the repository's normal protected path.
10. Read back the remote pull request and target branch to verify the merge commit.
11. After CI is green, any ticket changes that need to be deployed to AWS are authorized for
    deployment through the configured path; verify the exact deployed revision.
12. From the refreshed target branch, create a narrow status-follow-up branch:
    - Transition the Jira issue to `Done` using an available transition and read back its key,
      parent, issue type, summary, status, and resolution.
    - Change the corresponding Ticket Inventory row in `docs/plans/PLAN-{epic-or-ticket-id}-{slug}.md` from `In Progress` to the
      verified live status.
    - Add the verified transition/read-back, pull request, merge revision, and required deployment
      evidence to the ticket's Jira evidence.
13. Commit the status update, push it, open a status-only pull request, satisfy required checks,
    merge it, and verify the updated target branch.
14. Continue with the next dependency-eligible ticket.

## Jira Batch Closure

After every child status-follow-up pull request is merged:

1. Refresh the protected target branch and create a narrow Jira-closure branch.
2. Read back every child and confirm it is `Done`, its local row matches, and every required merge,
   deployment, and live-read-back gate is satisfied.
3. Transition the parent epic to `Done` using an available live transition, read back its key,
   project, summary, status, and resolution, and update the batch-level Jira Synchronization
   Evidence section.
4. Commit and push the closure evidence, open a focused pull request, satisfy required checks,
   merge it, and verify the pull request and updated target branch from the remote.
5. Report one lossless ticket-to-Jira-to-pull-request-to-merge mapping with success and failure
   counts. Do not call the batch synchronized or complete if any read-back or local update failed.

## Blocked Work

If implementation or merge becomes blocked:

- Do not mark the ticket `Done`.
- Keep Jira and the Ticket Inventory synchronized as `In Progress`, or set both to `Blocked` only
  when the governing workflow's blocking threshold is satisfied.
- Record the exact failure, attempted commands, evidence, and next safe action in the ticket details.
- Do not bypass checks, branch protection, review requirements, or test gates.

## Completion Criteria

- Every Ticket Inventory ticket is `Done`.
- Every corresponding Jira issue is `Done`.
- Every ticket has a verified merged pull request and merge commit recorded in
  `docs/plans/PLAN-{epic-or-ticket-id}-{slug}.md`.
- Every required deployment is complete through its configured path, with the exact deployed
  revision and applicable live read-back verified; tickets that require no deployment say so.
- All required unit, build, frontend-unit, and Playwright gates have passed where applicable.
- The parent epic is verified `Done`, and its completion evidence is merged into the Ticket
  Inventory.
- The final target branch is synchronized locally and verified against the remote.
- Report the ticket-to-Jira-to-pull-request-to-merge mapping and any work that was not run.
