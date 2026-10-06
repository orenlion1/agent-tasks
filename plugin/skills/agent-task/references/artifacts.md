# Supporting Artifacts

Use for routed skills creating/materially updating workflow documents or supporting artifacts
until a structured work-item artifact registry is implemented and adopted.

## Scope

- Cover every routed supporting artifact: ADRs, runbooks, diagrams, reports, migration records,
  and similar durable workflow outputs.
- Never rename production source files and test files, vendored content, generated build output,
  or repository metadata; primary `TASK-{slug}`, `SPEC-{slug}`, `PLAN-{slug}` contracts stay.
- Turn log: a named lifecycle artifact, not routed output. Keep exact Markdown `logs/LOG-{slug}.md`
  per [turn-logging.md](turn-logging.md); index under Supporting Artifacts; exempt from the generic
  `{TYPE}-{slug}.{ext}` pattern.
- Take `{slug}` from the task's `# Task Title` per exact shared contract. Never
  substitute a Jira key or combine it with the slug.

## Destination and Naming

Before invocation, give the skill an explicit repository-relative destination:

1. Keep the repository/skill's selected directory; create the parent directory if absent with
   the same authorized artifact write, no separate approval. Never create it without current-mode
   authority to create that artifact.
2. One per type: `{TYPE}-{slug}.{ext}`, e.g. `docs/decisions/ADR-{slug}.md`.
3. Multiple per type use a stable descriptive suffix: `{TYPE}-{slug}-{artifact-slug}.{ext}`.
4. Keep repository-required naming elements and complete task slug in basename; stricter
   conventions win only if the artifact remains identifiable to the task.
5. Inspect the resolved path before writing. Resume matching artifacts; stop on content/task-ownership
   conflicts, case-folded collisions, repository escape, or unrelated dirty work at the path.

## Durable Index

Immediately after successful writes, index each created/materially updated artifact's
repository-relative path under the task's `## Supporting Artifacts`. On older tasks, add a missing
heading before the first supporting artifact. Replace template `- None.` with real paths; never
list planned, failed, missing, ignored, or external outputs as existing.

Human-readable compatibility index: no registry, authority transfer, replacement ticket evidence,
or proof of artifact validity. Reruns/completion checks verify each recorded path and search for
task-slugged artifacts created before indexing.

## Retirement

Once the registry is available at the task-pinned platform revision, register artifacts per its contract. Migrate and
verify existing task lists before removal; retire this workaround without indefinite dual-writing.
