# Workflow Artifact Naming and Placement

This is the maintained contract for naming workflow documents and their requested
supporting artifacts. It is portable across repositories and complete skill-folder
copies. Production source and test filenames, vendored content, build outputs,
repository metadata, imported document names, and native application package rules
retain their owning conventions.

## Identity and Names

For an existing task, read its `# Task Title` and verify its established filename and
ownership. Without a TASK, use the supplied work title or verified work slug; do not
create a TASK merely to name another output. Missing or contradictory identity stops
a dependent write. A changed display title does not implicitly rename an established
work slug or its artifacts.

Normalize a title by lowercasing it, replacing each run of
characters outside ASCII `a`–`z` and `0`–`9` with one hyphen, and trimming boundary
hyphens. Reject an empty result. Do not Unicode-casefold or transliterate: `CAFÉ`
becomes `caf`, not `cafe`. A verified slug and a descriptive artifact suffix must
already be normalized. Reject separators and traversal components in names.

| Artifact | Default path | Example for `Scheduled Maintenance` |
| --- | --- | --- |
| Durable task | `docs/tasks/TASK-{slug}.md` | `docs/tasks/TASK-scheduled-maintenance.md` |
| Specification | `docs/specs/SPEC-{slug}.md` | `docs/specs/SPEC-scheduled-maintenance.md` |
| Plan | `docs/plans/PLAN-{slug}.md` | `docs/plans/PLAN-scheduled-maintenance.md` |
| Completion report | `docs/reports/REPORT-{slug}.md` | `docs/reports/REPORT-scheduled-maintenance.md` |
| Parent turn log | `logs/LOG-{slug}.md` | `logs/LOG-scheduled-maintenance.md` |
| Child turn log | `logs/LOG-{slug}-{ticket}.md` | `logs/LOG-scheduled-maintenance-FSH-1.md` |
| Supporting artifact | `{selected-dir}/{TYPE}-{slug}.{ext}` | `docs/decisions/ADR-scheduled-maintenance.md` |
| Additional artifact | `{selected-dir}/{TYPE}-{slug}-{suffix}.{ext}` | `docs/diagrams/DIAGRAM-scheduled-maintenance-network.svg` |
| LOG-related asset | `{LOG-dir}/assets/{slug}/{TYPE}-{slug}[-suffix].{ext}` | `logs/assets/scheduled-maintenance/DIAGRAM-scheduled-maintenance-timeline.svg` |

Keep uppercase descriptive type prefixes, the complete shared work slug, stable
lowercase suffixes, and the format's actual extension. Supporting types are not an
exhaustive registry; provide their selected directory explicitly. Child tickets
are separate safe ASCII identifiers, preserving their supplied case; they do not
replace or become part of the work slug. This skill creates no branch or worktree
identity and requires no ticket for ordinary naming.

Preserve these exceptions:

- Reusable `assets/TASK.md` and an owned temporary `TASK.md` draft in the effective
  TASK directory remain literal. Draft naming grants no editor, initialization,
  deletion, or replacement authority.
- New parent and child LOGs use Markdown `.md`. Preserve historical extensionless
  logs and other historical names during ordinary adoption.
- Frozen reports, append-only evidence, imported filenames, and existing generated
  chart families retain their owning preservation and asset-layout contracts.

## Repository Location Configuration

Read the single optional `workflow-artifact-naming.json` at the explicit target
repository root. It belongs to that repository's user, outside the skill runtime.
No installation, copy, update, reinitialization, or resolution creates, rewrites,
backfills, resets, or migrates it. Configuration changes require a request to change
configuration. Preserve existing bytes and effective locations across adoption.

The supported schema is `workflow-artifact-naming/v1`, with a `locations` object
mapping any of TASK, SPEC, PLAN, REPORT, LOG to nonempty directory strings. Missing
keys inherit exactly the defaults in the table. A concrete supported configuration
for sibling LOG and SPEC roots is:

```json
{
  "schema": "workflow-artifact-naming/v1",
  "locations": {
    "TASK": "docs/tasks",
    "SPEC": "../specs",
    "PLAN": "docs/plans",
    "REPORT": "docs/reports",
    "LOG": "../logs"
  }
}
```

Apply **explicit destination directory > configured type directory > built-in
default**. Relative directories resolve against the target repository root, not the
caller, containing document, or skill installation. An absolute directory names an
explicit output root. Do not expand shell commands, environment variables, or globs.
For `/workspace/service`, the example resolves LOG to `/workspace/logs` and SPEC to
`/workspace/specs`, producing repository-relative paths
`../logs/LOG-scheduled-maintenance.md` and
`../specs/SPEC-scheduled-maintenance.md`.

Validate an existing configuration even when an explicit destination is supplied.
Malformed JSON, unsupported schema, unknown fields or location keys, duplicate
keys, non-string or empty directories, and unsafe or ambiguous paths stop the
dependent operation with a precise error. Preserve the file and report the error;
never silently substitute defaults. Applicable repository instructions remain
binding: supply their approved destination when needed, or report an irreconcilable
conflict before writing. Do not silently change a configured root or create a
parallel layout.

The approved effective root is the repository for built-in defaults, or the
explicit requested/configured directory for alternate placement. Intentional
`../logs` and `../specs` are supported sibling roots; unexpected `..` in artifact
components is traversal and is rejected. Parent and child LOGs share the effective
LOG directory; new related assets use its `assets/{slug}/` subtree. All readers,
writers, validators, links, drafts, and indexes use the same resolved locations.
Resume verified existing owned artifacts without implicitly moving them when
configuration changes; competing old/new candidates need a scoped ownership
decision.

## Resolution Helper

Use the packaged `scripts/resolve_artifact_names.py` with Python 3.8 or newer; it
uses only the standard library. Invoke it relative to the copied skill folder, or
substitute that folder's actual path. No fixed workspace or sibling installation is
required:

```bash
python3 scripts/resolve_artifact_names.py \
  --title 'Scheduled Maintenance' --type REPORT \
  --repository-root /workspace/service
```

The normal interface requires `--title TITLE` or `--slug VERIFIED-SLUG`, `--type
TYPE`, and `--repository-root DIRECTORY`. Optional inputs are:

| Option | Meaning |
| --- | --- |
| `--destination DIRECTORY` | Explicit destination directory; takes precedence without editing configuration |
| `--suffix NORMALIZED-SLUG` | Stable descriptive suffix for another artifact of the same type |
| `--extension EXTENSION` | Actual filename extension without a leading dot; defaults to `md` |
| `--ticket TICKET` | Safe ASCII child identifier for a LOG; preserves supplied case |
| `--draft` | Literal `TASK.md` in the effective TASK directory |
| `--asset` | LOG-related asset under the effective LOG root's `assets/{slug}/` directory |

Use `--ticket` only for a child LOG and `--draft` only for a TASK draft. Asset type
and extension describe the actual output; `--asset` selects the LOG-related asset
layout. The separate `--normalize-title TITLE` mode returns a normalized slug for
compatibility adapters without requiring artifact, repository, or lifecycle inputs.

For a standalone supporting artifact without a TASK:

```bash
python3 scripts/resolve_artifact_names.py \
  --slug scheduled-maintenance --type DIAGRAM --suffix network \
  --extension svg --destination docs/diagrams \
  --repository-root /workspace/service
```

Normal resolution emits JSON fields `slug`, `type`, `path`, `absolute_path`,
`output_root`, `location_source`, and `filename`. `path` is relative to the target
repository, including verified `../` paths for alternate roots; `location_source`
records destination, configuration, or default provenance. The resolver reads
configuration and relevant path entries but writes no files, scans no artifact
registry, and creates no parents. Repeated resolution with unchanged inputs and
filesystem returns the same path without modifying repository state. A result is
not ownership proof, a successful write, or authority to mutate the destination.

## Authorized Handling and Verification

Before mutation, determine whether the request is an audit, creation, update, or
explicit rename. Inspect the selected root and destination, applicable policies,
case-folded collisions, ownership, and local changes. Reject unrelated dirty
destinations, escaping symlinks, unexpected root symlinks, and conflicting task
content; do not invent numbered suffixes or overwrite another owner's artifact.
Revalidate the effective root and path immediately before a write to detect root
replacement or symlink substitution after resolution. Configuration authorizes no
writes, migration, deletion, or access to other work in the selected directory.

Resume matching artifacts. Create only missing parents needed for an authorized
output; preserve unrelated bytes and format-specific requirements. Native document
packages retain their own mutation/validation rules. Re-read each successful output
and verify identity, path, content, and relevant links. Repeating the request must
reuse the same owned path.

When an existing TASK or repository artifact index is available and its update is
authorized, record only verified existing local outputs as repository-relative
paths, including approved `../` roots. Resolve index entries against the target
repository and approved root; render Markdown links relative to the document that
contains them. Do not paste a repository-relative index path as a document-relative
link without recalculating it. Never list planned, failed, missing, ignored, or
unauthorized external outputs as existing, and do not create a registry merely to
use this skill. Lifecycle indexing and child-log evidence remain with their owner.

For an explicit rename, prepare the old-to-new path mapping, inspect inbound
references within the authorized scope, verify ownership and collisions, preserve
content/evidence, update authorized references, and re-read the result. Conflicting
preservation rules or unresolved affected references stop that rename. Adopting
the naming contract does not trigger bulk cleanup or historical migrations.
