---
name: external-docs
description: 'Configure and publish task docs/logs to a separate GitHub repository, including config external docs repo: REPOSITORY. Use for external docs setup/publication; ordinary artifact naming belongs to workflow-artifact-naming.'
metadata:
  version: "0.2.38"
---

# External Docs

Own the external publication destination while working documents and logs remain local to the
source feature checkout. Configuration alone does not authorize publishing or changing protections.

For configuration, take the source root from the caller and run the helper from this complete
copied skill directory (or resolve its absolute script path).

For `config external docs repo: <repo name>`, use the current source checkout and run the
self-contained [helper](scripts/external_docs.py):

```bash
python3 scripts/external_docs.py configure --repository-root <source-root> --remote <repo-name>
```

Accept a bare name, owner/repo or GitHub HTTPS/SSH URL. The helper derives a bare name's owner
from the verified source origin, reuses the destination sibling checkout or clones it when absent,
and atomically saves a user-owned mapping. An explicit `--checkout` selects another literal
absolute path. Users need no OS-file edits. Confirm the returned remote, namespace and checkout.
Repeat configuration is a no-op; validation, origin mismatch or clone failure preserves settings.

Use `resolve --repository-root <source-root>` for read-only destination preflight. The helper
reads `~/.config/agent-task/external-docs.json`; installation/update/reinstall never overwrite it.
Preserve unrelated mappings and existing checkout files. Invalid settings fail closed rather than
putting private task records in source delivery. Workflow Artifact Naming still owns local names
and effective working locations. Keep raw transcripts and credentials out of publication.

For authorized publication, follow [the publication contract](references/publication.md). The
helper provides `prepare`, `stage`, `gate` and `verify`; the skill owns the separate Git commit,
push, reviewed PR, expected-head protected merge and hosted read-back. Include all task logs and
assets, retain local working copies, and keep task-private detail/history out of source delivery.
Report source and documentation outcomes independently; a failed docs step remains incomplete.
