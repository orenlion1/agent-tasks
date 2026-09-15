# Ticket Statuses

Schema: `agent-task-ticket-statuses/v1`

## Transition: `ticket-created`

- **Target:** `Backlog`
- **Required:** `true`

## Transition: `ticket-picked-up`

- **Target:** `Doing`
- **Required:** `true`

## Transition: `ticket-blocked`

- **Target:** `Impeded`
- **Required:** `true`

## Transition: `pull-request-opened`

- **Target:** `In Review`
- **Required:** `true`

## Transition: `ticket-completed`

- **Target:** `Complete`
- **Required:** `true`
