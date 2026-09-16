#!/usr/bin/env python3
"""Contract for deduplicated, exact-head GitHub Copilot pull-request review."""

from pathlib import Path
import re
import textwrap
import unittest


ROOT = Path(__file__).resolve().parents[1]
REFERENCE = ROOT / "references" / "review-surfaces.md"
SHIPPING = ROOT / "references" / "shipping.md"


def normalized(path: Path) -> str:
    return " ".join(path.read_text(encoding="utf-8").split())


class AgenticReviewContractTest(unittest.TestCase):
    def contract(self) -> str:
        self.assertTrue(REFERENCE.is_file(), f"missing provider contract: {REFERENCE}")
        return normalized(REFERENCE)

    def fenced_contract(self, lead: str) -> str:
        source = REFERENCE.read_text(encoding="utf-8")
        match = re.search(
            rf"{re.escape(lead)}.*?```markdown\n(.*?)\n   ```",
            source,
            re.DOTALL,
        )
        self.assertIsNotNone(match, f"missing fenced contract after: {lead}")
        return textwrap.dedent(match.group(1))

    def test_preexisting_completion_is_checked_before_any_review_id_baseline(self) -> None:
        contract = self.contract()

        for phrase in (
            "pull request head SHA",
            "qualifying pre-existing exact-head submitted review",
            "not `DISMISSED`",
            "Record the pre-dispatch review-ID baseline",
            "do not accept the gate or return before the unconditional marker-and-claim reconciliation",
            "do not require a new review ID",
            "do not dispatch",
        ):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, contract)

        self.assertLess(
            contract.index("qualifying pre-existing exact-head submitted review"),
            contract.index("Record the pre-dispatch review-ID baseline"),
        )

    def test_baseline_completion_cannot_hide_retained_dispatch_state(self) -> None:
        contract = self.contract()

        for phrase in (
            "before accepting Step 1 candidate completion",
            "unconditional for every enabled, applicable run",
            "including one with a clean pre-existing exact-head review",
            "pre-existing retained claim is never settled from a submitted review alone",
            "matching durable marker with validated correlation",
            "definitive no-side-effect proof",
            "explicit operator resolution",
            "never invent a correlation-bearing marker from completion",
            "different-head claim without a matching marker or definitive no-side-effect proof remains ambiguous",
            "even when Step 1 found a clean review for the current head",
            "For `Required: true`",
            "For `Required: false`",
        ):
            with self.subTest(baseline_state_phrase=phrase):
                self.assertIn(phrase, contract)

    def test_only_head_correlated_postbaseline_provider_evidence_proves_dispatch(
        self,
    ) -> None:
        contract = self.contract()

        for phrase in (
            "only accepted provider dispatch evidence",
            "paginate every timeline page",
            "`review_requested`",
            "absent from the complete baseline",
            "newly appears after the complete baseline",
            "new post-baseline REST timeline or GraphQL",
            "historical completed or removed request event",
            "must not count",
            "do not issue a duplicate",
            "for that head",
        ):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, contract)

    def test_pr_scoped_pending_request_requires_postbaseline_head_correlation(
        self,
    ) -> None:
        contract = self.contract()

        for phrase in (
            "`ReviewRequest` is pull-request-scoped",
            "do not expose a head SHA or creation timestamp",
            "present in the first complete baseline scan",
            "ambiguous provider work",
            "must not create an automatic marker",
            "must not issue a manual request during that run",
            "Poll only for a qualifying exact-head submitted review",
            "newly appears after the complete baseline",
            "captured head stayed unchanged",
        ):
            with self.subTest(head_correlation_phrase=phrase):
                self.assertIn(phrase, contract)

    def test_agent_marker_is_durable_accepted_and_scoped_to_repo_pr_head(self) -> None:
        contract = self.contract()

        for phrase in (
            "durable agent dispatch marker",
            "repository identity",
            "pull request number",
            "head SHA",
            "write only after an accepted request",
            "survives later runs",
            "consult the marker before dispatch",
            "at most one request per head",
        ):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, contract)

    def test_exclusive_claim_serializes_dispatch_before_the_external_write(self) -> None:
        contract = self.contract()

        for phrase in (
            "exclusive pre-dispatch claim",
            "before any external request",
            "only the winning claimant",
            "losing run",
            "re-read provider dispatch evidence",
            "finalize the accepted marker",
            "retain the claim",
            "never retry",
        ):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, contract)

    def test_local_claim_scope_is_not_presented_as_cross_host_idempotency(self) -> None:
        contract = self.contract()

        for phrase in (
            "runs sharing the same validated state root",
            "does not serialize different hosts or state roots",
            "cross-host race remains possible",
            "re-read live provider evidence immediately before",
            "never claim global idempotency",
        ):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, contract)

    def test_dispatch_marker_never_satisfies_review_completion(self) -> None:
        contract = self.contract()

        self.assertIn("marker proves dispatch only", contract)
        self.assertIn("never proves review completion", contract)
        self.assertIn("submitted exact-head review", contract)

    def test_existing_invalid_marker_blocks_before_claim_or_provider_mutation(self) -> None:
        contract = self.contract()

        for phrase in (
            "marker path is absent",
            "any existing marker entry",
            "final-entry, type, owner, mode, schema, and read-back validation",
            "block before claim acquisition or provider mutation",
        ):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, contract)

    def test_dispatch_marker_path_rejects_traversal_and_symlinks(self) -> None:
        contract = self.contract()

        for phrase in (
            "base repository ID and pull request number canonically",
            "`[1-9][0-9]*`",
            "leading zeroes are invalid",
            "full hexadecimal head SHA",
            "`.` or `..`",
            "path separator",
            "symbolic link",
            "exclusive no-follow create",
        ):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, contract)

    def test_state_uses_immutable_base_repository_identity_across_forks_and_renames(self) -> None:
        contract = self.contract()

        for phrase in (
            "immutable positive-decimal REST `base.repo.id`",
            "identity binding for every API result and state path",
            "`base.repo.full_name`",
            "GraphQL `repository.nameWithOwner`",
            "`headRepository` only as source-branch metadata",
            "never combine a fork head repository with the base pull request number",
            "historical creation evidence",
            "marker path for the claim's canonical recorded head",
            "validate the marker's repository ID, PR, and head against that claim",
            "rename or transfer may make that display differ",
            "difference alone must not invalidate the state",
            "{base-repository-id}/{pull-number}",
        ):
            with self.subTest(identity_phrase=phrase):
                self.assertIn(phrase, contract)

    def test_dispatch_state_root_honors_validated_xdg_state_home(self) -> None:
        contract = self.contract()

        for phrase in (
            "`XDG_STATE_HOME`",
            "`$HOME/.local/state`",
            "non-empty absolute path",
            "`$HOME` is read back as a non-empty absolute directory",
            "host environment",
            "never task, plan, configuration, or provider content",
        ):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, contract)

        for phrase in (
            "canonical state root",
            "canonical containment",
            "disjoint from every task checkout and worktree",
            "lstat every existing ancestor",
            "start descriptor-relative traversal at `/` for both",
            "through `$HOME`, `$HOME/.local`, and the selected `$HOME/.local/state` base",
            "selected state base and beneath it",
            "immediately before creation",
        ):
            with self.subTest(boundary_phrase=phrase):
                self.assertIn(phrase, contract)

    def test_dispatch_state_parents_are_created_safely_on_first_use(self) -> None:
        contract = self.contract()

        for phrase in (
            "create each missing directory one segment at a time",
            "private mode `0700`",
            "lstat and canonical-containment checks after every creation",
            "exclusive no-follow file creation",
            "private mode `0600`",
        ):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, contract)

    def test_dispatch_state_reads_and_removals_resist_symlink_and_swap_races(self) -> None:
        contract = self.contract()

        for phrase in (
            "descriptor-relative traversal",
            "`openat`",
            "`mkdirat`",
            "`unlinkat`",
            "`O_NOFOLLOW`",
            "`O_DIRECTORY`",
            "regular file owned by the current user",
            "mode `0600`",
            "not writable by group or others",
            "never pathname-check then pathname-open",
        ):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, contract)

    def test_per_pull_request_lock_serializes_claim_identity_check_and_unlink(self) -> None:
        contract = self.contract()

        for phrase in (
            "{pull-number}/dispatch.lock",
            "exclusive advisory `flock(LOCK_EX)`",
            "Never unlink or replace the lock file",
            "same device and inode as the locked descriptor",
            "hold it across marker and claim inspection",
            "any provider write, marker finalization, and claim cleanup",
            "identity-check-and-unlink boundary",
            "unsupported or cannot be acquired",
            "block without a provider write",
        ):
            with self.subTest(lock_phrase=phrase):
                self.assertIn(phrase, contract)

    def test_pull_request_level_claim_blocks_cross_head_duplicate_dispatch(self) -> None:
        contract = self.contract()

        for phrase in (
            "{pull-number}/dispatch.claim.md",
            "pull-request-level claim",
            "before considering a claim for a new head",
            "reconcile the retained claim against live provider evidence",
            "must not issue another request",
        ):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, contract)

    def test_automatic_dispatch_evidence_is_persisted_before_polling(self) -> None:
        contract = self.contract()

        for phrase in (
            "head-correlated candidate automatic evidence",
            "same pull-request-level claim",
            "every automatic or manual acceptance path",
            "automatic-source marker",
            "finalize and read back",
            "before polling",
            "must not issue a duplicate request",
        ):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, contract)

    def test_postclaim_completion_rescan_closes_pending_to_submitted_race(self) -> None:
        contract = self.contract()

        for phrase in (
            "after winning the claim",
            "fresh cursor-complete exact-head submitted-review scan",
            "before any manual request",
            "qualifying review appeared",
            "process it without dispatch",
            "this run has made no provider write",
            "every observed review plus an unchanged-head read-back",
            "definitive no-side-effect proof for this newly won claim",
            "only then release it",
        ):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, contract)

    def test_postclaim_provider_rescan_accepts_new_automatic_work(self) -> None:
        contract = self.contract()

        for phrase in (
            "re-read provider dispatch evidence and the unchanged head",
            "absent from the complete baseline that newly appears on this fresh read",
            "A request already present in the baseline never wins",
            "Only when the fresh read has no such automatic evidence",
            "one manual request",
        ):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, contract)

    def test_preclaim_automatic_candidate_cannot_fall_through_on_visibility_lag(self) -> None:
        contract = self.contract()

        for phrase in (
            "immediate post-claim head read-back still equals the captured head",
            "pending request disappears",
            "no submitted review is visible yet",
            "never fall through to a manual request solely because the candidate disappeared",
            "provider visibility lag",
            "retain the claim and block",
        ):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, contract)

    def test_postclaim_marker_rescan_closes_marker_creation_race(self) -> None:
        contract = self.contract()

        for phrase in (
            "after winning the claim and before any provider write",
            "re-read the current-head marker",
            "marker appeared between the pre-claim read and claim acquisition",
            "release the no-side-effect claim",
            "use the accepted marker without dispatch",
        ):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, contract)

    def test_dispatch_marker_has_an_exact_schema_without_invented_provider_ids(self) -> None:
        contract = self.contract()

        for phrase in (
            "# Agent Task Review Dispatch",
            "Schema: `agent-task-review-dispatch/v1`",
            "Provider correlation",
            "`none`",
            "must not invent an identifier",
            "source/correlation coupling, and every field before use",
        ):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, contract)

        marker = self.fenced_contract("An accepted marker has this exact field grammar")
        self.assertEqual(
            """# Agent Task Review Dispatch

Schema: `agent-task-review-dispatch/v1`

- **Surface:** `github-copilot-pull-request-reviewer`
- **Repository:** `{owner}/{repo}`
- **Repository ID:** `{canonical-positive-decimal-base-repository-id}`
- **Pull request:** `{canonical-positive-decimal-number}`
- **Head:** `{40-lowercase-hex-head-sha}`
- **Source:** `{automatic|manual}`
- **Accepted at:** `{RFC3339-UTC-second}`
- **Provider correlation:** `{graphql-review-request:<canonical-base64url-node-id>|rest-timeline-review-requested:<positive-decimal-event-id>|graphql-review-requested-event:<canonical-base64url-node-id>|rest-201:none}`""",
            marker,
        )
        source = REFERENCE.read_text(encoding="utf-8")
        self.assertEqual(1, source.count("# Agent Task Review Dispatch\n"))
        for phrase in (
            "Couple `automatic` only with",
            "couple `manual` with a corroborating",
            "otherwise with `rest-201:none`",
            "no sign or leading zero",
            "unpadded RFC 4648 base64url",
            "exact UTF-8 bytes",
            "not the raw",
            "decoding to the exact returned ID",
            "re-encoding byte-for-byte",
            "literal `none` is allowed only",
            "ordinary REST pending-reviewer response has no accepted correlation production",
            "source/correlation coupling",
            "whole-second precision",
            "`YYYY-MM-DDTHH:MM:SSZ`",
            "do not require a captured request to remain pending",
        ):
            with self.subTest(correlation_phrase=phrase):
                self.assertIn(phrase, contract)

    def test_dispatch_claim_has_an_exact_path_and_schema(self) -> None:
        contract = self.contract()

        for phrase in (
            "# Agent Task Review Dispatch Claim",
            "Schema: `agent-task-review-dispatch-claim/v1`",
            "- **Claimed at:** `{RFC3339-UTC-second}`",
            "exact field grammar",
            "no other headings or fields",
        ):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, contract)

        claim = self.fenced_contract("A claim has this exact field grammar")
        self.assertEqual(
            """# Agent Task Review Dispatch Claim

Schema: `agent-task-review-dispatch-claim/v1`

- **Surface:** `github-copilot-pull-request-reviewer`
- **Repository:** `{owner}/{repo}`
- **Repository ID:** `{canonical-positive-decimal-base-repository-id}`
- **Pull request:** `{canonical-positive-decimal-number}`
- **Head:** `{40-lowercase-hex-head-sha}`
- **Claimed at:** `{RFC3339-UTC-second}`""",
            claim,
        )
        self.assertEqual(
            1,
            REFERENCE.read_text(encoding="utf-8").count(
                "# Agent Task Review Dispatch Claim\n"
            ),
        )

    def test_dispatch_state_is_durably_ordered_around_provider_side_effect(self) -> None:
        contract = self.contract()

        for phrase in (
            "sync each newly created directory and its parent",
            "every newly created fallback ancestor",
            "explicitly sync `.local` and its pre-existing parent `$HOME`",
            "before accepting or persisting automatic evidence",
            "before releasing any claim",
            "sync the claim file and its containing directory before accepting or persisting automatic evidence and before any provider write",
            "sync the marker file and its containing directory before unlinking the claim",
            "sync the containing directory after claim removal",
            "sync failure is ambiguous",
        ):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, contract)

    def test_empty_pending_reviewer_list_is_not_a_dispatch_failure(self) -> None:
        contract = self.contract()

        self.assertIn("pending reviewer", contract)
        self.assertIn("may omit", contract)
        self.assertIn("must never be the sole", contract)
        self.assertIn("dispatch", contract)
        self.assertIn("failure", contract)
        self.assertIn("duplicate", contract)
        self.assertIn("durable agent dispatch marker", contract)

    def test_request_acceptance_is_distinct_from_review_completion(self) -> None:
        contract = self.contract()

        self.assertIn("`201 Created`", contract)
        self.assertIn("acceptance", contract)
        self.assertIn("not completion", contract)
        self.assertIn("submitted review", contract)

    def test_definitive_rejection_releases_only_a_proven_no_side_effect_claim(self) -> None:
        contract = self.contract()

        for phrase in (
            "definitive documented non-success response that proves no side effect",
            "fresh cursor-complete request, event, and review scans",
            "durably remove and sync the proven no-side-effect claim",
            "configured required blocker or optional provider failure",
            "later eligible run may retry",
            "timeout, transport failure",
            "`5xx`",
            "retain the claim",
            "do not retry automatically",
        ):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, contract)

    def test_dispatch_evidence_is_accepted_only_while_the_head_is_stable(self) -> None:
        contract = self.contract()

        for phrase in (
            "every dispatch-evidence path",
            "returned pull request `head.sha`",
            "immediate pull-request read-back",
            "still equals the captured head",
            "head movement before marker finalization",
            "must not attribute the request to the old head",
        ):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, contract)

    def test_run_owned_dispatch_requires_a_postbaseline_review_id(self) -> None:
        contract = self.contract()

        for phrase in (
            "only when this run dispatches",
            "new review ID",
            "absent from the pre-dispatch baseline",
            "pre-existing or currently pending request does not activate",
            "new-ID requirement",
        ):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, contract)

    def test_completion_paginates_reviews_and_requires_exact_head_submission(self) -> None:
        contract = self.contract()

        for phrase in (
            "paginate every pull-request review page",
            "`submitted_at` is non-null",
            "`commit_id` equals the captured head",
            "zero comments",
            "`COMMENTED`",
            "`APPROVED`",
        ):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, contract)

    def test_dismissed_review_never_completes_even_on_exact_head(self) -> None:
        contract = self.contract()

        self.assertIn("`DISMISSED`", contract)
        self.assertIn("never satisfies completion", contract)
        self.assertIn("even when its `commit_id` equals the captured head", contract)

    def test_all_pages_of_every_observed_copilot_review_require_disposition(self) -> None:
        contract = self.contract()

        for phrase in (
            "complete set of every Copilot review observed",
            "second exact-head review created by a cross-host race",
            "every observed Copilot review ID",
            "paginate every review-comment page",
            "every returned comment",
            "page 1",
            "page 2 or later",
            "explicit disposition",
            "`resolved`",
            "`non-actionable`",
            "evidence",
        ):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, contract)

        self.assertIn("clean qualifying review must not hide a finding", contract)
        self.assertIn("even when only one review satisfies exact-head completion", contract)

    def test_every_outer_and_nested_review_thread_connection_is_paginated(self) -> None:
        contract = self.contract()

        for phrase in (
            "for every observed Copilot review",
            "paginate every outer review-thread connection",
            "For each returned thread, independently paginate its nested `comments` connection",
            "`pageInfo.hasNextPage` is false",
            "embedded first page of thread comments is not the complete connection",
            "complete thread context",
            "does not replace review-comment pagination",
        ):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, contract)

    def test_later_page_unresolved_nonempty_comment_blocks_merge(self) -> None:
        contract = self.contract()

        for phrase in (
            "non-empty comment on page 2 or later",
            "unresolved actionable finding",
            "blocks merge",
        ):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, contract)

    def test_copilot_identity_variants_are_normalized_without_a_node_id(self) -> None:
        contract = self.contract()

        for identity in (
            "`copilot-pull-request-reviewer[bot]`",
            "`copilot-pull-request-reviewer`",
            "`@copilot`",
            "`Copilot`",
        ):
            with self.subTest(identity=identity):
                self.assertIn(identity, contract)
        self.assertIn("case-insensitive", contract)
        self.assertIn("optional `[bot]` suffix", contract)
        self.assertIn("Never hard-code", contract)
        self.assertIn("bot node ID", contract)
        self.assertIn("undocumented", contract)
        self.assertIn("undocumented timeline events", contract)
        for phrase in (
            "documented REST or GraphQL actor-login fields only",
            "require the result to equal `copilot-pull-request-reviewer`",
            "`@copilot` is request syntax, not identity evidence",
            "`Copilot` is display-only status, not attribution evidence",
            "Never accept a display name as actor identity",
            "normalized documented actor login",
        ):
            with self.subTest(source_specific_identity=phrase):
                self.assertIn(phrase, contract)

    def test_stale_reviews_never_satisfy_the_current_head(self) -> None:
        contract = self.contract()

        for phrase in (
            "stale",
            "head changes",
            "`commit_id` does not equal the captured head",
            "repeat the exact-head gate",
            "must not",
            "merge",
        ):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, contract)

    def test_head_movement_releases_only_proven_no_side_effect_claims(self) -> None:
        contract = self.contract()

        for phrase in (
            "no automatic candidate and no provider write occurred",
            "durably release the verified no-side-effect claim",
            "restart on the new head",
            "completed exact-old-head review",
            "do not release the claim from that review alone",
            "validating a matching correlated marker",
            "does not poison the new head",
            "retain the claim when automatic candidate evidence, a provider write, or marker persistence is ambiguous",
        ):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, contract)

    def test_required_provider_failures_are_bounded_external_blockers(self) -> None:
        contract = self.contract()

        for failure in (
            "enabled, applicable, and required",
            "bounded timeout",
            "policy",
            "eligibility",
            "missing required exact-head review",
            "external blocker",
        ):
            with self.subTest(failure=failure):
                self.assertIn(failure, contract)
        for forbidden_recovery in (
            "never authorizes merge",
            "ruleset changes",
            "review bypass",
        ):
            with self.subTest(forbidden_recovery=forbidden_recovery):
                self.assertIn(forbidden_recovery, contract)

    def test_polling_has_a_concrete_deadline_and_rate_limit_behavior(self) -> None:
        contract = self.contract()

        for phrase in (
            "10-minute wall-clock deadline",
            "at most 12 review polls",
            "15 seconds",
            "60 seconds",
            "`Retry-After`",
            "never extend the deadline",
            "secondary rate limit",
        ):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, contract)

    def test_local_hardening_and_findings_are_batched_before_review(self) -> None:
        shipping = normalized(SHIPPING)

        for phrase in (
            "focused tests",
            "five-axis review",
            "simplification",
            "before opening the first pull request",
            "batch",
            "actionable findings",
            "exact-head",
        ):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, shipping)

    def test_merge_boundary_rereads_current_review_state_and_all_findings(self) -> None:
        shipping = normalized(SHIPPING)

        for phrase in (
            "Immediately before merge",
            "re-read the pull-request head and attempt every review page",
            "Head movement remains a general exact-head blocker",
            "For required GitHub Copilot review",
            "still-submitted, non-dismissed qualifying review",
            "pagination is incomplete",
            "For optional GitHub Copilot review",
            "continue without requiring qualifying completion",
            "every successfully observed Copilot review body",
            "every review's paginated comments",
            "all available outer review-thread pages",
            "every returned thread's independently paginated nested comments",
            "newly observed unresolved Critical or Required finding remains a local merge blocker",
            "Cached review completion is never merge-boundary evidence",
            "`gh pr merge --match-head-commit <captured-head-sha>`",
            "equivalently atomic expected-head provider precondition",
            "restart the complete exact-head review and check gate",
            "require its merged head to equal the captured reviewed SHA",
        ):
            with self.subTest(merge_boundary_phrase=phrase):
                self.assertIn(phrase, shipping)


if __name__ == "__main__":
    unittest.main()
