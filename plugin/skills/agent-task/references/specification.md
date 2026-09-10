# Specification

Use this reference only for `spec` or when `build-all` reaches specification creation.

- Require an invoking `docs/tasks/TASK-{slug}.md` whose `Initialization Record` is complete,
  including `Ticket surface`: no `Pending init` value remains and its verification reads `passed`.
- Resolve the only output as `docs/specs/SPEC-{slug}.md`.
- Copy `## Problem` through `## Ticketing`, then `### Jira Project` through
  `### Release (Optional)`, including the Release heading and value, into the output as the
  requirements seed. Preserve the selected text byte-for-byte, but exclude the prose immediately
  below `## Ticketing`; it is template guidance, not a task requirement.
- Invoke the `using-agent-skills` router to route specification creation from those requirements
  and follow every selected skill and repository gate. When the router selects an interview or
  refinement skill because intent is unclear, record the confirmed outcome, user, success measure,
  constraint, and non-goals at the top of the specification.
- Prepend the generated specification to the output and retain the copied requirements unchanged at
  the end.
- On rerun, inspect the output and resume from the first incomplete operation. Do not duplicate the
  specification or requirements block. Stop when existing content conflicts with the task.
- Do not create a plan, ticket, implementation change, or deployment artifact in this mode.
- Verify specification order, byte-equivalent requirements, and a slug-only filename.
