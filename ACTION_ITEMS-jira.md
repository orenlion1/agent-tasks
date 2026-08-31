# Jira Omission-Prevention Prompt

Treat this document as a required, evidence-backed gate for every workflow that generates or
executes a Ticket Inventory. `TASK-WORKFLOW.md`, `TICKET-TABLE.md`, and `RUN-PLAN.md` must load it;
the contract test is `python3 ~/dev/adlc/tests/test_jira_sync_contract.py`.

## Resolution status

The Jira omission-prevention action items are resolved by the durable workflow contract below and
these repository entry points. The filename remains stable so existing task files and copied
workflows continue to resolve it; this document is a maintained guard, not a temporary backlog.

| Requirement | Durable enforcement | Status |
| --- | --- | --- |
| Planning never implies Jira mutation | `TASK-WORKFLOW.md` and `TICKET-TABLE.md` | Resolved |
| Every planned row is ready for later Jira reconciliation | `TICKET-TABLE.md` inventory and evidence fields | Resolved |
| Duplicate detection completes before the first write | `RUN-PLAN.md` read-only batch preflight | Resolved |
| Jira mappings and parent-start evidence reach the protected target branch before implementation | `RUN-PLAN.md` synchronization branch and pull request | Resolved |
| Each child transition is read back and recorded | `RUN-PLAN.md` per-ticket status commits | Resolved |
| Parent completion is separately verified and recorded | `RUN-PLAN.md` batch-closure pull request | Resolved |
| Partial failure remains visible and recoverable | This contract and `RUN-PLAN.md` blocked-work rules | Resolved |

Future changes must keep this table, the detailed contract, the entry points, and the contract test
consistent. A passing test is necessary but does not replace review of the complete Markdown flow.

## Classify authority before acting

- **Planning only:** `TICKET-TABLE.md` authorizes only the approved local Ticket Inventory change.
  Require non-placeholder Jira Project and Epic values from `TASK.md`; Release remains optional.
  Add `Jira Key` and `Status` columns, use `Pending Jira sync` rather than inventing a key,
  initialize the local status as `To Do`, and do not create or transition Jira issues.
- **Execution/synchronization:** a request to run `RUN-PLAN.md`, execute the tickets, synchronize
  Jira, or an explicit Jira approval authorizes the scoped Jira writes below. A terminal `merge` or
  `ship` instruction authorizes Jira writes only when the requested scope executes or synchronizes
  the current Ticket Inventory. Merging planning artifacts alone remains planning only. Do not
  reopen an approval already supplied for the same execution scope.

Authority is limited to the configured project, verified parent, and current Ticket Inventory
rows. It does not authorize unrelated Jira edits, permission bypasses, fabricated metadata, or
bulk mutation selected only by a broad project query. This execution path follows `RUN-PLAN.md`
and does not weaken `TICKET-TABLE.md`'s planning-only mutation boundary.

## Complete one batch-wide preflight

Complete this preflight for the entire inventory before the first Jira write:

1. Validate that every local row is uniquely identified and writable before Jira mutation. Reject
   duplicate local Ticket IDs, a missing or placeholder Jira Project or Epic, other missing Jira
   configuration, an ambiguous target file, or unrelated local changes that prevent a safe
   inventory update. Repeated titles are permitted only when their distinct stable IDs make both
   the local rows and live Jira matches unambiguous.
2. Resolve live Jira access, the configured project, verified parent, and the planned issue type.
   Confirm that the parent belongs to the configured project and can accept that issue type.
3. A non-placeholder Jira Key already stored in the local inventory is the first lookup. Read that
   issue directly and verify its project, parent, issue type, stable local ID, summary, and status.
   If the stored key conflicts with the local ID or verified parent, stop the batch and report the
   mismatch; do not discard the key and fall through to creation.
4. Query live Jira through every result page, including closed issues. Use both a project-wide
   search for the stable local Ticket IDs and a parent-wide search for child IDs and normalized
   summaries. Do not limit duplicate detection to open issues or the first result page.
5. For an unmapped row, the stable local Ticket ID is the primary identity. Treat it as an exact
   token in a dedicated field, description, label, or summary. A normalized summary is secondary
   corroboration: trim, collapse internal whitespace, and compare case-insensitively without
   removing punctuation. Map one unambiguous existing child instead of creating a duplicate. If
   the ID and normalized summary resolve to different issues, either resolves to multiple issues,
   or an existing match has the wrong project or parent, stop the batch before further mutation and
   report every candidate.
6. Build the complete local-ID-to-Jira-key operation map and verify all planned creates before
   executing any of them. A preflight failure for one row stops the whole batch; do not create a
   partial prefix that could have been avoided.

## Map or create each child and persist evidence

For every mapped ticket, read back and verify its Jira key, parent, issue type, summary, and status
before updating the local row. For every unmapped ticket, create exactly one child of the planned
issue type under the verified parent. Carry its stable local Ticket ID, goal, acceptance criteria,
dependencies, and release text in non-invented Jira fields or the description. Then read back and
verify its Jira key, parent, issue type, summary, and status. Persist that verified key and status
to the local Ticket Inventory immediately.

Resolve a requested Release/fixVersion from live Jira metadata. Never invent or create a version,
key, status, URL, or completion evidence. Only an explicit requirement that the Release be a Jira
fixVersion makes it required. Otherwise, if no matching version exists, leave fixVersion unset,
retain the release text in the ticket description or inventory, and report the omission. If an
explicitly required fixVersion does not exist, stop before any Jira mutation.

If a Jira write succeeds but its read-back or local inventory update fails, stop the batch before
further mutation. Preserve and report the returned key and last verified remote state without
claiming synchronization. On retry, repeat the full duplicate preflight and map that issue by its
stable local Ticket ID; never create a replacement merely because the local row is stale.

## Synchronize execution states

Use only transitions returned as available by the live Jira workflow, and verify that required
transition fields can be supplied without invention.

1. Transition the verified parent epic to `In Progress` with an available live transition when
   execution starts, then read back its key, project, summary, and status. If the parent is already
   in an equivalent active state, verify and retain it rather than replaying a transition.
2. Leave queued children `To Do`.
3. At pickup, transition the Jira child from `To Do` to `In Progress`, read the status back, and
   update the local row before implementation begins.
4. If work began before Jira synchronization, reconcile the child to the current evidence-backed
   state. For a newly created `To Do` child, preserve a real `To Do` to `In Progress` history before
   any later `Done` transition, add a reconciliation note when supported, and do not backdate or
   fabricate transition evidence. For a mapped issue, read its current status and available
   history first. Never move an existing Jira issue backward solely to synthesize history. If its
   remote status is ahead of the available merge/deployment evidence, leave Jira unchanged, stop,
   and report the Jira/local divergence without claiming completion.
5. Do not transition a child to `Done` until that ticket's pull request is merged through the
   protected path and the merge is read back from the remote. When deployment is required, also
   require exact deployed-revision and applicable live read-back evidence; a merge alone is
   insufficient.
6. Transition the child to `Done`, read back its key, parent, issue type, summary, status, and
   resolution, then update the local row and record the verified pull request, merge revision, and
   deployment evidence when applicable.
7. Do not transition the parent epic to `Done` until every child is verified `Done` and every
   scope-wide merge, deployment, and live-read-back gate is satisfied. Use an available live
   transition and read the parent back again.

If a required transition or connector operation is unavailable, fail closed: keep the last
verified status, do not claim completion, and report the exact ticket, attempted operation,
observed state, and next safe action.

## Report the batch without loss

For every local Ticket ID, report whether its Jira child was mapped or created, every attempted
transition and read-back, the local inventory update, and its evidence. Report success and failure
counts, all partial failures, and any Jira/local divergence; never describe a partially completed
batch as synchronized or complete.
