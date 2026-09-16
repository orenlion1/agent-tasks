# Ticket Statuses

Schema: `agent-task-ticket-statuses/v1`

## Transition: `ticket-created`

- **Target:** `To Do`
- **Required:** `true`

## Transition: `ticket-picked-up`

- **Target:** `In Progress`
- **Required:** `true`

## Transition: `ticket-blocked`

- **Target:** `Blocked`
- **Required:** `true`

## Transition: `pull-request-opened`

- **Target:** `In Review`
- **Required:** `true`

## Transition: `ticket-completed`

- **Target:** `Done`
- **Required:** `true`
