---
name: workflow-artifact-naming
description: "Name and place TASK, SPEC, PLAN, REPORT, LOG and supporting workflow artifacts. Use for resolving artifact paths, creating or updating workflow documents, and scoped artifact renames; exclude production source and test filenames."
metadata:
  version: "0.2.38"
---

# Workflow Artifact Naming

Use the portable [naming and placement contract](references/workflow-artifact-naming.md)
when resolving, creating, updating, or explicitly renaming workflow artifacts. Read the
target repository's applicable instructions and preserve its approved destinations.

Resolve identity and location before a dependent write. The packaged
[read-only resolver](scripts/resolve_artifact_names.py) needs Python 3.8 or newer and
only its standard library. It works from any copied skill location with an explicit
target repository root, without a TASK, lifecycle skill, ticket, or external service.

Naming advice and configuration grant no write or migration authority. Inspect
ownership, collisions, symlinks, and local changes before authorized writes; preserve
historical artifacts and user configuration. Re-read successful outputs and their
links. Copy the complete runtime folder together so references and the helper remain
self-contained.
