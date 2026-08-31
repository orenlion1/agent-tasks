# Run Plan Ticket by Ticket

Implement `tasks/plan.md` ticket by ticket in dependency order.

Before any Jira or local status mutation, read and apply the execution/synchronization path in
[ACTION_ITEMS-jira.md](~/dev/adlc/ACTION_ITEMS-jira.md) and run
`python3 ~/dev/adlc/tests/test_jira_sync_contract.py`. Complete its batch-wide duplicate,
project/parent, issue-type, release, local-inventory, and transition preflight before the first Jira
write. Persist and read back every mapping and state change; a partial batch is not synchronized.

Treat this instruction as explicit `merge` authority for every ticket in the current Ticket
Inventory. Follow `AGENTS.md`, all repository quality gates, branch protection, and the required
skill lifecycle. Do not deploy or ship unless separately authorized. For a ticket that requires a
push to AWS, a green CI result authorizes that push as needed.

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

1. Resolve the complete local-ID-to-Jira-key map for every inventory row using all-page,
   project-wide and parent-wide searches, including closed issues.
2. Stop the entire batch before mutation on an ambiguous ID/title match, invalid project/parent,
   unsupported issue type, unavailable connector/transition, unsafe local inventory, or missing
   explicitly required Jira fixVersion.
3. Map each unambiguous existing child and create exactly one child for each verified missing row.
   Read back key, parent, issue type, summary, and status, and persist the verified values locally.
4. Transition the verified parent epic to `In Progress` using an available live transition and read
   it back. Do not mark the epic `Done` until every child and applicable deployment/live gate is
   complete.

## Per-Ticket Workflow

For each ticket:

1. Refresh the protected target branch and confirm the preceding dependencies are `Done`.
2. Select the next eligible ticket.
3. Transition its Jira issue to `In Progress`.
4. Change its Ticket Inventory status in `tasks/plan.md` to `In Progress`.
5. Create a focused ticket branch. Include the `In Progress` plan update as the first commit on that
   branch.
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
    - Transition the Jira issue to `Done`.
    - Change the corresponding Ticket Inventory row in `tasks/plan.md` from `In Progress` to `Done`.
    - Add the verified pull request and merge-commit reference to the ticket's plan details.
13. Commit the status update, push it, open a status-only pull request, satisfy required checks,
    merge it, and verify the updated target branch.
14. Continue with the next dependency-eligible ticket.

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
- All ticket changes are deployed to AWS, with the exact deployed revision verified.
- All required unit, build, frontend-unit, and Playwright gates have passed where applicable.
- The final target branch is synchronized locally and verified against the remote.
- Report the ticket-to-Jira-to-pull-request-to-merge mapping and any work that was not run.
