# Refresh recovery

The display must refresh automatically. Verify the rendered row against the publisher.
Exercise stale data and a single failed poll. Confirm recovery on the original page.

---

## Problem

A display polls an API. A successful response can leave a stale row.

## Acceptance Tests

- [ ] Compare the displayed revision with an independent publisher.
- [ ] Detect a frozen row even when the API returns HTTP 200.
- [ ] After a timeout, show the next revision without user input.

The recovery deadline is undecided.

## Ticketing

### Jira Project (Mandatory)

Fixture Project (FX)

### Epic (Mandatory)

FX-0201

### Release (Optional)
