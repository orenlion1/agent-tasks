# Ticket Statuses

Schema: `agent-task-ticket-statuses/v1`

## Transition: `ticket-created`

- **Target:** `To Do`
- **Required:** `true`

Use this target for a newly created or queued ticket and record it only from a live read-back.

## Transition: `ticket-picked-up`

- **Target:** `In Progress`
- **Required:** `true`

Transition to this target when implementation work begins, then read the ticket back before
changing production files.

## Transition: `ticket-blocked`

- **Target:** `Blocked`
- **Required:** `true`

Use this target only for an external condition that prevents progress within the task's authority.

## Transition: `pull-request-opened`

- **Target:** `In Review`
- **Required:** `true`

Use this required review-state target when routed code review begins and again after the pull
request is opened and read back. Teams whose destination is named `Pull Request` can change only
the target value in their persistent configuration; a user-owned configuration may also retain
`Required: false` when that transition is intentionally optional.

## Transition: `ticket-completed`

- **Target:** `Done`
- **Required:** `true`

Transition to this target only after every protected merge, deployment, live read-back, and
scope-wide completion gate is satisfied.
