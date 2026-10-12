# Supporting Artifacts

For every routed supporting artifact until a structured work-item artifact registry exists, read [workflow-artifact-naming.md](workflow-artifact-naming.md)
for shared rules; its checked snapshot needs no sibling.

## Scope

Identity comes from the hydrated task's title; Jira keys do not replace it. Logs are a named
lifecycle artifact with schemas/append rules in [turn-logging.md](turn-logging.md): Markdown
`logs/LOG-{slug}.md` illustrates default placement; use effective LOG roots and owned asset layouts.

## Destination and Naming

Pass the producer its resolved effective path and existing write authority. Apply shared ownership,
collision, symlink and preservation checks; source files and test files retain their conventions.

## Durable Index

After successful authorized writes, index verified repository-relative paths under
`## Supporting Artifacts`, including approved `../` roots; render links relative to their document.
Add a missing heading; replace `- None.` only with real outputs. Never index planned, failed,
missing, ignored or unauthorized outputs. Read back indexed and unrecorded task-slugged outputs within approved roots; the index grants no
authority or validity.

## Retirement

Once the registry exists at the task-pinned platform revision, migrate/verify existing lists,
register per its contract, and retire this workaround without indefinite dual-writing.
