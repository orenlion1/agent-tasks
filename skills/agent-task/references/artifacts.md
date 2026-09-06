# Slugged Supporting Artifacts

Use this reference whenever a routed skill will create or materially update a workflow document
or other supporting artifact. This is a temporary artifact-naming workaround until the registry
described in
[`ARTIFACT-REGISTRY-ENHANCEMENT-PROMPT.md`](../../../docs/enhancements/ARTIFACT-REGISTRY-ENHANCEMENT-PROMPT.md)
is implemented and adopted.

## Scope

- Apply this contract to every routed supporting artifact, including ADRs, runbooks, diagrams,
  reports, migration records, and similar durable workflow outputs.
- Do not rename production source files and test files, vendored content, generated build output,
  or repository metadata. The primary task, specification, and plan keep their existing
  `TASK-{slug}`, `SPEC-{slug}`, and `PLAN-{slug}` contracts.
- The turn log is a named lifecycle artifact, not a routed supporting output. Preserve the exact
  extensionless `logs/LOG-{slug}` path defined by [turn-logging.md](turn-logging.md), and index it
  under Supporting Artifacts without applying the generic `{TYPE}-{slug}.{ext}` pattern.
- Derive `{slug}` from the invoking task's `# Task Title`, exactly as the shared contract requires.
  Never substitute a Jira key or combine a Jira key with the slug.

## Destination and Naming

Before invoking the file-producing skill, give it an explicit repository-relative destination:

1. Preserve the repository's or producing skill's selected artifact directory. If that parent
   directory does not exist, create the parent directory as part of the same authorized artifact
   write; directory creation needs no separate approval. Never create it when the current mode
   lacks authority to create the artifact itself.
2. Name a single artifact of a type `{TYPE}-{slug}.{ext}`. For example, an ADR whose selected
   directory is `docs/decisions/` is written as `docs/decisions/ADR-{slug}.md`.
3. When the task needs multiple artifacts of the same type, keep the task slug and add a stable,
   descriptive suffix: `{TYPE}-{slug}-{artifact-slug}.{ext}`. Never overwrite the first artifact
   or use sequence alone to hide which task owns the file.
4. When repository policy mandates additional naming elements, retain them while keeping the
   complete task slug in the basename. A stricter repository convention wins only to the extent
   it does not make the artifact anonymous to the task.
5. Inspect the resolved path before writing. Resume a matching artifact; stop on conflicting
   content, task ownership, case-folded collisions, traversal outside the repository, or unrelated
   dirty work at that path.

## Durable Index

Record every created or materially updated artifact as a repository-relative path under the task
file's `## Supporting Artifacts` heading immediately after the successful write. Create that
heading before the first supporting artifact when resuming an older task that lacks it. Replace
the template's `- None.` entry rather than retaining it beside real paths. Do not record planned,
failed, missing, ignored, or external outputs as if they exist.

The task list is a human-readable compatibility index, not a registry. It does not transfer
authority, replace ticket evidence, or prove that an artifact is valid. `status`, reruns, and
completion checks must verify each recorded path and also search for task-slugged artifacts that
were created before they could be recorded.

## Retirement

Once the work-item artifact registry is available at the platform revision pinned by the task,
register supporting artifacts through that contract. Migrate and verify existing task lists before
removing them, then retire this workaround instead of dual-writing indefinitely.
