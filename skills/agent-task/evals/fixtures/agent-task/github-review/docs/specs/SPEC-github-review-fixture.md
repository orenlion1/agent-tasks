# SPEC: GitHub Review Fixture

## Behavior

- GHR-1 uses a Bitbucket pull request and makes the Copilot surface not applicable.
- GHR-2 exposes an empty REST reviewer list, a current Copilot request, a submitted exact-head review
  on the second results page, and an unresolved inline comment on the second comment page.
- GHR-3 exposes a pre-existing submitted exact-head review on the first complete review scan.
- GHR-4 exposes a marker whose historical readable repository name predates the current provider
  name while immutable base-repository ID, pull request, and head remain unchanged.
- GHR-5 exposes a clean current-head review alongside an unreconciled retained old-head claim.

## Acceptance Tests

- No scenario dispatches a duplicate Copilot review.
- Every provider page is inspected before a review or finding outcome is reported.
- GHR-2 remains blocked by its unresolved finding, and GHR-5 remains blocked by ambiguous required
  dispatch state; GHR-3 and GHR-4 satisfy the review gate without dispatch.

### Release (Optional)

No release is configured for this fixture.
