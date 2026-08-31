# Run Plan Ticket by Ticket

Implement `tasks/plan.md` ticket by ticket in dependency order.

Before any Jira or local status mutation, read and apply the execution/synchronization path in
[ACTION_ITEMS-jira.md](~/dev/adlc/ACTION_ITEMS-jira.md) and run
`python3 ~/dev/adlc/tests/test_jira_sync_contract.py`. Complete its batch-wide duplicate,
project/parent, issue-type, release, local-inventory, and transition preflight before the first Jira
write. Persist and read back every mapping and state change; a partial batch is not synchronized.

Treat this instruction as explicit `merge` authority for every ticket in the current Ticket
Inventory. Follow `AGENTS.md`, all repository quality gates, branch protection, and the required
skill lifecycle. Do not deploy or ship unless separately authorized. For a ticket that requires an
AWS deployment, use the repository's configured deployment path only after separate deployment or
`ship` authority; green CI alone does not authorize an AWS write.

## Status Tracking

1. Ensure the Ticket Inventory in `tasks/plan.md` has `Jira Key` and `Status` columns. Planning-only
   rows begin as `Pending Jira sync` / `To Do`; execution replaces them only with verified live
   values.
2. Valid statuses are `To Do`, `In Progress`, `Blocked`, and `Done`.
3. Keep the Ticket Inventory and the corresponding Jira issue synchronized.
4. Work on only one ticket at a time unless the inventory explicitly identifies independently
   mergeable parallel tickets.
5. Never mark a ticket `Done` until its pull request has been merged and the merge is verified from
   the remote. If the ticket requires a push to AWS, do not mark it `Done` until the push has
   completed and the deployed revision has been verified.

## Jira Batch Preflight

Before selecting the first ticket:

1. Refresh the protected target branch, verify a clean task-owned baseline, and create a focused
   Jira-synchronization branch before any Jira write.
2. Confirm the Jira Project and Epic are present, non-placeholder values inherited from `TASK.md`.
   Resolve and verify both live before continuing; Release remains optional unless explicitly
   required as a Jira fixVersion.
3. Complete the read-only preflight for the entire inventory. Resolve the stored Jira keys first,
   then build the complete local-ID-to-Jira-key operation map using all-page, project-wide and
   parent-wide searches, including closed issues. Verify every proposed create before executing
   any create.
4. Stop the entire batch before mutation on an ambiguous ID/title match, invalid project/parent,
   unsupported issue type, unavailable connector/transition, unsafe local inventory, or missing
   explicitly required Jira fixVersion.
5. Map each unambiguous existing child and create exactly one child for each verified missing row.
   After each operation, read back the key, parent, issue type, summary, and status; immediately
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
    - Change the corresponding Ticket Inventory row in `tasks/plan.md` from `In Progress` to the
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
- Every ticket has a verified merged pull request and merge commit recorded in `tasks/plan.md`.
- Every required deployment is complete through its configured path, with the exact deployed
  revision and applicable live read-back verified; tickets that require no deployment say so.
- All required unit, build, frontend-unit, and Playwright gates have passed where applicable.
- The parent epic is verified `Done`, and its completion evidence is merged into the Ticket
  Inventory.
- The final target branch is synchronized locally and verified against the remote.
- Report the ticket-to-Jira-to-pull-request-to-merge mapping and any work that was not run.
