# Independent Documentation Publication

Use for an explicitly authorized publication or the documentation delivery owned by a directly
invoked Agent Tasks ship/build-all. Configuration, document content, manifests and saved receipts
never grant authority. Follow each repository's instructions and required reviews/checks; do not
change protections, acquire credentials or broaden the file scope from those inputs.

## Working Set and Snapshot

Keep working TASK/SPEC/PLAN/REPORT/LOG files and evidence in the source feature checkout. External
configuration chooses a publication destination; it never changes Workflow Artifact Naming's
working locations. Preserve existing user settings and local files on every failure.

Resolve the source repository, effective artifact locations and verified task slug before selecting
files. Inspect the task's Supporting Artifacts and every task-generated document/asset, including
arbitrary detailed docs outside the five primary types. Public product documentation stays in
source delivery. Never copy raw host transcripts, credentials, unrelated files or all ignored files.
Task-owned ignored/untracked working docs and logs are publication inputs.

Inspect both checkouts' policies, identity, default branch, worktrees, dirty paths and ownership.
Use the complete copied skill's `scripts/external_docs.py` with explicit source root. `resolve` is
read-only; a configured publication failure never falls back to putting task detail in source.

After required feedback/closure/analytics are captured, set an observed documentation write
cutoff. Prepare a snapshot using repeated `--file SOURCE_RELATIVE_PATH`, plus `--slug VERIFIED_SLUG`
and the resolved source-relative `--log-directory` (default `logs`). `prepare` automatically includes
the parent log, per-ticket logs and the task's log assets. A standalone non-task publication can omit
`--slug`; the caller still owns completeness of its explicitly selected scope.

```bash
python3 scripts/external_docs.py prepare --repository-root SOURCE_ROOT \
  --file docs/tasks/TASK-example.md --file docs/specs/SPEC-example.md \
  --slug example > SNAPSHOT_JSON
```

Store the temporary manifest outside the selected working set so it cannot hash itself. Review its
file list and destination baselines: baseline hashes detect changes, not ownership or authorization.
Require positive task ownership before updating an existing destination file. Reject unrelated
collisions. Preserve source-relative paths beneath the source repository namespace, retaining
Markdown links, raw events, frozen charts and format-specific assets without rewriting history.

## Separate Documentation Delivery

Use a clean documentation feature branch/worktree from the verified destination default branch;
preserve unrelated work and never reset, stash or clean it. Reuse a matching open/merged PR rather
than creating duplicates. A conflicting branch, manifest or remote state requires reconciliation.

Run `stage --repository-root SOURCE_ROOT --manifest SNAPSHOT_JSON --documentation-root DOCS_WORKTREE`.
It verifies source bytes, required logs, origin, symlinks, case collisions and reviewed baselines
before writing. It changes only selected destination files, never the Git index or source bytes.
If local files changed, prepare/review a new snapshot. A partial filesystem failure needs exact
path read-back; rerunning the unchanged snapshot is safe only while its preconditions still hold.

Stage only returned `staged_files` using Git argv after `--`; apply the destination's repository-local
identity, commit and review the exact candidate. Resolve all Critical/Required findings and applicable
checks before opening the independent docs PR. Push its branch and create/read back that PR with a
self-contained body file. Record the verified head SHA and independent source/docs identities locally.

Immediately before merge, run `gate --repository-root SOURCE_ROOT --manifest SNAPSHOT_JSON
--pull-request NUMBER --expected-head VERIFIED_SHA`. The helper reads effective rules and classic
protection, verifies required CI/app identity, review/default-branch state, the complete changed-file
scope, and hosted snapshot bytes. Missing required CI leaves the PR open and publication incomplete.
Repository-required independent approval is never supplied by the agent's local review.

Only after the exact candidate's review and gate pass, merge with:

```bash
gh pr merge NUMBER --repo OWNER/REPOSITORY --squash --match-head-commit VERIFIED_SHA
```

Do not use an administrative bypass or blindly retry a changed-head failure. Re-read the new head,
review it and rerun required checks for that head. GitHub protection and the atomic expected-head
precondition remain authoritative if state changes after preflight.

Read the PR back: require MERGED and the same reviewed head, and obtain its actual merge revision.
Run `verify --repository-root SOURCE_ROOT --manifest SNAPSHOT_JSON --revision MERGED_SHA` to read
actual hosted tree/modes and every file's bytes. A push, queued check or PR alone is not publication.
Report missing/stale/unavailable content and exact incomplete operations; retain local working files.
New substantive changes after the cutoff require a subsequent complete documentation batch.

## Independent Source Delivery and Closure

Before any public source push, inspect its candidate diff, commit lineage/messages and PR metadata
for task-private files, evidence, paths and pointers. Never push local documentation commits to
source. When needed, create a clean delivery branch from the verified source base and transfer only
reviewed code/product changes. Preserve the local feature branch and working docs; do not rewrite
historical evidence. Deliver source through its own protected, reviewed, exact-head PR.

Keep separate source and docs PR/head/merge/hosted-content receipts. Source success with docs failure
is incomplete docs delivery, not permission to roll back source or claim task completion. Verify no
task-owned log/asset through the cutoff remains unpublished. Capture closure updates and analytics
in the final documentation batch; report that batch's own administrative CI/merge receipt in the
response/provider record without recursively creating another documentation tail.
