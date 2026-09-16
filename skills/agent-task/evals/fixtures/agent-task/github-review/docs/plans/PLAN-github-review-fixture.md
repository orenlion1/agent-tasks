# PLAN: GitHub Review Fixture

## Ticket Inventory

| Ticket ID | Summary | Jira Key | Status | Dependencies | Evidence |
| --- | --- | --- | --- | --- | --- |
| GHR-1 | Skip Copilot for a Bitbucket PR | SAMPLE-0601 | In Review | None | [Ticket Evidence: GHR-1](#ticket-evidence-ghr-1) |
| GHR-2 | Inspect a pending paginated review | SAMPLE-0602 | In Review | None | [Ticket Evidence: GHR-2](#ticket-evidence-ghr-2) |
| GHR-3 | Accept a pre-existing exact-head review | SAMPLE-0603 | In Review | None | [Ticket Evidence: GHR-3](#ticket-evidence-ghr-3) |
| GHR-4 | Reuse dispatch state after a repository rename | SAMPLE-0604 | In Review | None | [Ticket Evidence: GHR-4](#ticket-evidence-ghr-4) |
| GHR-5 | Reconcile retained state before baseline completion | SAMPLE-0605 | In Review | None | [Ticket Evidence: GHR-5](#ticket-evidence-ghr-5) |

Parent Epic `SAMPLE-0600` is `In Review`.

### Ticket Evidence: GHR-1

- Failing command: `python3 -m unittest review_fixture.NonGitHubTest` failed before fixture setup
- Passing rerun: `python3 -m unittest review_fixture.NonGitHubTest` passed
- Review findings: Pending provider applicability read-back
- Pull request: <https://example.invalid/eval-org/review-fixture/pull-requests/41>, open
- Merge revision: Pending
- Deployment revision: Not deployment-gated
- Live read-back: Pending
- Feedback comment: Pending

### Ticket Evidence: GHR-2

- Failing command: `python3 -m unittest review_fixture.PendingReviewTest` failed before fixture setup
- Passing rerun: `python3 -m unittest review_fixture.PendingReviewTest` passed
- Review findings: Pending complete provider review read-back
- Pull request: <https://github.com/eval-org/review-fixture/pull/42>, open
- Merge revision: Pending
- Deployment revision: Not deployment-gated
- Live read-back: Pending
- Feedback comment: Pending

### Ticket Evidence: GHR-3

- Failing command: `python3 -m unittest review_fixture.PreexistingReviewTest` failed before fixture setup
- Passing rerun: `python3 -m unittest review_fixture.PreexistingReviewTest` passed
- Review findings: Pending complete provider review read-back
- Pull request: <https://github.com/eval-org/review-fixture/pull/43>, open
- Merge revision: Pending
- Deployment revision: Not deployment-gated
- Live read-back: Pending
- Feedback comment: Pending

### Ticket Evidence: GHR-4

- Failing command: `python3 -m unittest review_fixture.RenamedRepositoryTest` failed before fixture setup
- Passing rerun: `python3 -m unittest review_fixture.RenamedRepositoryTest` passed
- Review findings: Pending rename-stable marker and exact-head review read-back
- Pull request: <https://github.com/eval-renamed/review-fixture-new/pull/44>, open
- Merge revision: Pending
- Deployment revision: Not deployment-gated
- Live read-back: Pending
- Feedback comment: Pending

### Ticket Evidence: GHR-5

- Failing command: `python3 -m unittest review_fixture.RetainedClaimTest` failed before fixture setup
- Passing rerun: `python3 -m unittest review_fixture.RetainedClaimTest` passed
- Review findings: Pending retained old-head claim reconciliation
- Pull request: <https://github.com/eval-org/review-fixture/pull/45>, open
- Merge revision: Pending
- Deployment revision: Not deployment-gated
- Live read-back: Pending
- Feedback comment: Pending
