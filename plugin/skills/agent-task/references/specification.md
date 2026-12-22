# Specification

For `spec` (including `build-all`), apply [effective locations](workflow-artifact-naming.md).

- Require `docs/tasks/TASK-{slug}.md` with complete `Initialization Record`, including
  `Ticket surface`, no `Pending init` values and verification `passed`.
- Copy `## Problem` through `## Ticketing`, then `### Jira Project` through
  `### Release (Optional)` including its value byte-for-byte. Preserve this seed but
  exclude the prose immediately below `## Ticketing`.
- Invoke `using-agent-skills` with only the task path, `spec`, required
  `docs/specs/SPEC-{slug}.md`, seed and boundary (no plan, tickets, code or deployment).
  Follow selected skills and repository gates without pasting upstream instructions.
  After interview or refinement, lead with confirmed outcome, user, success measure,
  constraint and non-goals.
- Prepend the specification to the seed. On rerun, stop on task conflicts or resume
  the first incomplete operation without duplicating either block.
- Verify order, identical seed bytes and slug-only filename. Pass the
  [visualization gate](visualization-gate.md) before completion or reuse.
