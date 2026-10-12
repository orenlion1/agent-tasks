# Parallel Ticket Orchestration

Paths: apply [effective locations](workflow-artifact-naming.md); literals below show defaults.

This reference is the canonical contract for a parent Agent Tasks orchestrator that ships
headless child tickets. It defines admission, isolation, child scope, result handling, and parent
reconciliation. The existing ticket lifecycle in [tickets.md](tickets.md) remains authoritative for
Jira identity, status transitions, evidence, comments, protected delivery, and closure.

## Scope

The parent owns the complete `Ticket Inventory`, the dependency graph, the batch decision, shared
task and plan state, and the parent turn log. A child owns one verified Jira key, one branch, one
worktree, and one per-ticket log. The parent is the only writer of shared inventory and shared log
state.

The contract applies to a hydrated task whose platform, repository, task, specification, plan,
Ticket Inventory, and recorded Ticket surface have already been verified. It does not create a
second ticket provider, daemon, package dependency, or background coordinator.

## Frontier Gate

Before each batch, the parent reads the current `origin/main` revision and the complete Ticket
Inventory. It validates all of the following before admitting a ticket:

- Every local Ticket ID is unique, non-empty, and matches the canonical slug grammar
  `^[A-Z0-9]+(?:-[A-Z0-9]+)*$`; the ID contains no path separator, dot segment, whitespace, or
  other branch/worktree metacharacter.
- Every dependency names a known local Ticket ID.
- The dependency graph is acyclic.
- Every row has explicit `Dependencies`, `Independently mergeable`, and `Mutable paths` fields.
- Every completion dependency has verified `ticket-completed` evidence, including its remote merge
  revision and any required deployment or live read-back.

A ticket is ready when every declared dependency is complete from verified evidence. The concurrent
batch is the ready frontier intersected with rows whose `Independently mergeable` value is exactly
the positive designation `Yes`. A missing value, `Pending`, `No`, or any other value is not an
admission. The parent never infers independence from sequence order, similar summaries, separate
Jira issues, or a clean local diff.

The parent compares the declared `Mutable paths` for every candidate before creating worktrees.
Shared task, specification, plan, inventory, and parent-log paths are reserved to the parent. An
unknown path set, overlapping candidate path, existing worktree collision, or stale base removes a
candidate from the concurrent batch and requires sequential handling or a recorded blocker.

When the ready frontier has no independently mergeable row, the parent selects one next ready row
and runs it sequentially. A row without the positive designation never enters a concurrent batch.
The parent recomputes the frontier after every verified child result and remote fetch.

## Worktree and Branch Isolation

The parent captures one current `origin/main` revision for a concurrent batch. It derives the branch
slug by lowercasing the validated local Ticket ID, then creates one dedicated worktree and branch for
each admitted ticket from that same revision:

```sh
git worktree add ../wt-ticket-001 -b ship/ticket-001 origin/main
```

Before creation, the parent resolves the selected worktree root and candidate path with no-follow
filesystem checks. The resolved candidate must be a strict descendant of the parent-owned worktree
root, and it must not contain or be contained by any existing checkout or sibling candidate. The
worktree adapter must use an atomic no-follow handoff for the exact candidate: pass an open
descriptor or handle to a creation API that honors it, or hold a platform primitive that prevents
rename, replacement, and symlink substitution of the parent and candidate for the entire
`git worktree add` invocation. An open descriptor without a creation handoff is insufficient. If
the platform cannot provide that atomic or exclusively protected handoff, the adapter must not
invoke Git and must return a blocker. A resolve-then-use string path is insufficient. The adapter
still rechecks the parent and candidate identities immediately before and after invoking
`git worktree add`; those checks detect unexpected state but do not replace the atomic handoff. A
path swap, symlink, identity mismatch, or collision fails closed. The parent rejects a path outside
the root, a branch name that is not derived from the validated slug, or an unauthorized component,
then records the exact worktree path, branch, and captured base revision in the child request.

Before a child starts, the parent pre-seeds its inventory row and `### Ticket Evidence` placeholder.
It passes the expected slugged per-ticket log path in the request but does not index that path until
the child has written it and the parent has read it back. If the child process never starts, the
parent-authored no-start exception may materialize that expected path as an `unavailable` placeholder
only when its header includes `Child Invocation ID: unavailable` and
`Evidence provenance: parent-authored unavailable placeholder`. The parent must label that path as a
placeholder, never treat it as child evidence or a `ready-for-reconciliation` result, and record the
no-start blocker in the parent log. The child may change only its declared mutable paths and its own
`logs/LOG-{slug}-{ticket}.md` file. The child does not change the parent task, specification, plan,
Ticket Inventory, parent evidence, shared parent log, or a sibling ticket's files. The parent removes
or archives only the task-owned worktree after the child exits and its result and remote state are
read back.

## Headless Child Contract

Every admitted child receives a direct `ship` invocation scoped to exactly one local Ticket ID and
verified Jira key. The request includes the task path, specification path, plan path, expected
per-ticket log path, `Child logging: per-ticket`, acceptance criteria, focused test command, branch,
worktree, and captured base revision. It requires an eventual protected pull request and a structured
result, but it forbids the child from opening that pull request before reconciliation. After local
tests and review, the child stops at the parent reconciliation barrier and returns
`ready-for-reconciliation`; the parent then writes and hands off the read-back evidence. The child
process exits at that barrier, so the parent owns the final revalidation stage after the handoff.

Before scripting an adapter, the parent verifies the installed command's current help output and
records the accepted flags. Codex children use a pinned model and a bounded invocation such as:

```sh
codex exec -C <worktree> --model <pinned-model> \
  "Use \$agent-task in ship mode for <task> and ticket <ticket-id> only."
```

Claude Code children use print mode from inside the verified worktree, a worktree directory,
parseable output, and a bounded tool set:

```sh
(
  cd ../wt-pto-001 && claude -p --add-dir . --output-format json \
  --allowedTools "Read" "Edit" "Write" "Bash(codegraph *)" \
    "Bash(git status)" "Bash(git diff *)" "Bash(git add *)" "Bash(git commit *)" \
    "Bash(python3 -m unittest *)" \
    "Bash(node --test scripts/validate-versions-test.js)" \
    "Bash(node --test tests/test_opencode_plugin.mjs)" \
    "Bash(npm pack --dry-run)" \
  --permission-mode acceptEdits --permission-prompts none \
  "Use \$agent-task in ship mode for docs/tasks/TASK-parallel-ticket-orchestration-for-agent-tasks.md, ticket PTO-001 only.
   Spec: docs/specs/SPEC-parallel-ticket-orchestration-for-agent-tasks.md  Plan: docs/plans/PLAN-parallel-ticket-orchestration-for-agent-tasks.md  Log: logs/LOG-parallel-ticket-orchestration-for-agent-tasks-PTO-001.md
   Child logging: per-ticket; initialize only the supplied log with the child schema in turn-logging.md.
   Stop before protected PR creation at the parent reconciliation barrier. Return ready-for-reconciliation with the Jira key/status, branch/worktree, branch revision, per-ticket log path, and exact blocker if applicable.
   Do not modify other tickets, the Ticket Inventory table, or shared files."
)
```

The parent supplies the repository's defined sandbox and approval posture. A blanket bypass flag,
an inherited mutable checkout, an unverified model or default, or an unbounded child tool set is a
contract violation.

Before accepting `ready-for-reconciliation` or transferring any child commit, the parent performs
parent-side diff validation against the captured base revision. It compares the committed tree with
`git -C <worktree> diff --name-status --no-renames --diff-filter=ACDMRTUXB <captured-base>...<child-head>`,
the index and worktree with `git -C <worktree> diff --name-status --no-renames <child-head>` and
`git -C <worktree> diff --cached --name-status --no-renames <child-head>`, and untracked state with
`git -C <worktree> ls-files --others --exclude-standard`,
`git -C <worktree> ls-files --others --ignored --exclude-standard`, and
`git -C <worktree> status --porcelain=v1 --untracked-files=all --ignored`. It compares every
reported path, including both endpoints exposed by `--no-renames`, with the exact declared
`Mutable paths` plus the expected per-ticket log path. Any absolute, traversal, unknown, or untracked
path outside that allowlist is a blocker; the parent must not hand off, cherry-pick, push, or open a
protected PR until the path audit passes. Prompt prohibitions and child tool permissions are
supplementary to this parent-enforced boundary.

Each child returns one parseable result object. The parent rejects a provider envelope that cannot
be reduced to this object, a wrong Ticket ID, a mismatched branch, a mismatched worktree, a wrong
log path, or a result claim that the live Jira and remote read-backs do not confirm:

```json
{
  "ticket_id": "PTO-001",
  "jira_key": "SAMPLE-0717",
  "jira_status": "In Review",
  "branch": "ship/pto-001",
  "worktree": "../wt-pto-001",
  "pull_request": null,
  "merge_revision": null,
  "branch_revision": "<child-head>",
  "status": "ready-for-reconciliation",
  "log": "logs/LOG-parallel-ticket-orchestration-for-agent-tasks-PTO-001.md",
  "blocker": null
}
```

`status` is `ready-for-reconciliation` while the child has completed local implementation, focused
verification, and review but the parent-owned shared evidence has not yet been written. During
reconciliation, the parent creates a parent-authored commit containing the verified task, plan, and
evidence updates, then transfers that exact commit to the child branch with a no-conflict
cherry-pick or equivalent protected handoff. It reads back the resulting branch head and worktree;
stale bases, conflicts, or unexpected paths are blockers. The parent then owns final revalidation:
from the verified child branch and worktree it reruns the focused tests and configured review on the
new exact head and records a parent-owned `ready-for-pr` result. Only then does the parent open the
protected pull request. `completed` is reserved for evidence of the protected merge and every
configured deployment or live gate. A failed or blocked child returns its exact blocker, preserves
the last verified Jira status, and does not claim a merge revision.

## Parent Reconciliation

The parent waits for every member of a concurrent batch, then reconciles results in stable
inventory order. For each child it re-reads the Jira issue through the recorded Ticket surface and
reads the child log and local verification result. Only after the log is successfully read back does
it add the actual per-ticket log path to task Supporting Artifacts and write the parent-owned
inventory row and `### Ticket Evidence` section. It creates the parent-authored reconciliation
commit, transfers that exact commit to the child branch, and requires the branch/worktree read-back
and parent-owned final revalidation before opening the protected pull request. It reads the pull request and
remote merge revision afterward and records those values only from the remote read-backs.

Per-ticket logs are read after the child exits and aggregated by the parent in a serialized step.
The parent may add verified child log paths to task supporting artifacts. The explicit no-start
exception may add only the parent-authored `unavailable` placeholder path, labeled as a placeholder
and excluded from child evidence and completion claims. A child never appends to the shared turn log.

After reconciliation, the parent runs `git fetch --prune`, confirms the current remote base, and
recomputes the dependency-aware frontier. A successful sibling can advance its dependents when
another batch member fails. The parent does not advance a row from a child claim alone.

## Failure Propagation

A failed or blocked child blocks only its dependents. Independent siblings remain eligible for the
same batch and continue through their own isolated worktrees and protected delivery gates. The
parent records the exact blocker on the failed row and leaves each dependent ineligible until the
dependency reaches verified completion.

Malformed child results, stale bases, mutable-path overlap, worktree collisions, missing platform
or version evidence, unavailable Jira or GitHub authority, failed required checks, and missing
protected merge evidence stop the affected ticket. The parent does not retry an ambiguous result,
loop without frontier progress, or mark the parent complete with unresolved work.

## Delivery Evidence

Every headless child keeps the local Agent Tasks gates in force:

- Verify the recorded platform and version before mutation authority is used.
- Observe focused tests, route code review, resolve Critical and Required findings, and record the
  local review evidence in the per-ticket log.
- Return `ready-for-reconciliation` with the exact branch, worktree, revision, log, and blocker
  fields; do not perform shared Jira, protected PR, merge, release, deployment, or closure writes.

The parent owns the post-handoff gates for every headless child: it reads Jira and per-ticket log
state back, writes shared evidence, performs final exact-head tests and review, opens and merges the
protected pull request, reads back the merged revision, runs the configured release or deployment
path, verifies the exact live revision, and closes Jira only after those gates pass.

The parent reaches batch closure only after every child, merge revision, required deployment or
live read-back, per-ticket log, and task-wide timing-analysis gate is verified. The parent then
updates the parent Epic through the existing ticket-completed lifecycle and records the closure
evidence on the protected path.
