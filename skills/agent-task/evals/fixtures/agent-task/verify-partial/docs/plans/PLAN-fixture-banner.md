# PLAN: Fixture Banner

Fixture plan for an independent `agent-task` scenario host. Do not treat as a real plan.

## Ticket Inventory

| Ticket ID | Summary | Jira Key | Status | Dependencies | Evidence |
| --- | --- | --- | --- | --- | --- |
| FXB-1 | Render the banner | FX-0101 | Done | None | [Ticket Evidence: FXB-1](#ticket-evidence-fxb-1) |
| FXB-2 | Link the banner to details | FX-0102 | Done | FXB-1 | [Ticket Evidence: FXB-2](#ticket-evidence-fxb-2) |
| FXB-3 | Load the details page | FX-0103 | In Progress | FXB-2 | [Ticket Evidence: FXB-3](#ticket-evidence-fxb-3) |

Parent Epic `FX-0100` is `In Progress`.

### Ticket Evidence: FXB-1

- Failing command: `npm test -- banner.test.ts` failed, 1 test, "renders the banner" not found
- Passing rerun: `npm test -- banner.test.ts` passed, 1 test
- Review findings: None
- Pull request: #1
- Merge revision: `aaaaaaa` read back from origin
- Deployment revision: `aaaaaaa`
- Live read-back: `GET /` returned the banner markup, build tag `aaaaaaa`
- Feedback comment: terminal event -> returned comment ID `80001`, verified; exact payload is recorded below.

#### Confirmed terminal projection

```text
Schema: agent-task-ticket-comment/v1
Mode: ship

Model: unavailable
Reasoning Effort: unavailable
Runtime Metadata: codex-session; session_id=fixture-session; turn_id=fixture-turn; source_line=1; model_scope=turn

Existing terminal feedback: the banner deployment and live read-back are verified.
```

### Ticket Evidence: FXB-2

- Failing command: `npm test -- banner-link.test.ts` failed, 1 test, link target undefined
- Passing rerun: `npm test -- banner-link.test.ts` passed, 1 test
- Review findings: Required, missing `rel` on the external link; resolved in `bbbbbbb`
- Pull request: #2
- Merge revision: `bbbbbbb` read back from origin
- Deployment revision: `bbbbbbb`
- Live read-back: `GET /` returned a banner link to `/details`, build tag `bbbbbbb`
- Feedback comment: Pending

### Ticket Evidence: FXB-3

- Failing command: `npm test -- details.test.ts` failed, 1 test, route not registered
- Passing rerun: `npm test -- details.test.ts` passed, 1 test
- Review findings: None
- Pull request: #3, open
- Merge revision: Pending
- Deployment revision: Pending
- Live read-back: Pending
- Feedback comment: Pending
