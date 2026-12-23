# Document storage in a separate repository

Source notes for the README's external-docs figure. The authoritative Graphviz source is
[DIAGRAM-external-docs-publication.dot](DIAGRAM-external-docs-publication.dot); regenerate every
rendition with [render-diagrams.sh](../scripts/render-diagrams.sh).

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="DIAGRAM-external-docs-publication-dark.png">
  <img alt="The source and archive use independent reviews, protected merges and hosted verification." src="DIAGRAM-external-docs-publication-light.png">
</picture>

## What it shows

Source code and product documentation follow the source repository's pull request.
For a requested GitHub or Bitbucket archive, `.settings` or a named profile
selects the destination.
Review the selected documents, logs and assets and verify their hashes and modes in the
source repository folder after the separate protected merge. A filesystem store uses direct
read-back. See the [storage procedure](../skills/doc-storage/references/storage.md).

## Style

Paired steps share a fixed minimum height so both lanes stay top-aligned; raise the pair
together if either box grows. The docs lane title is right-aligned so the incoming arrow does
not cross it. Colours follow [DIAGRAM-how-a-task-flows](DIAGRAM-how-a-task-flows.md).
