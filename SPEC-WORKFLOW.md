# Specification Workflow

Create or resume the specification for the invoking hydrated task.

## Preconditions

- Require an invoking `docs/tasks/TASK-{slug}.md` file.
- Confirm Step 1 is complete and no naming placeholder remains.
- Use the invoking task filename's `{slug}` for the specification filename.
- Resolve the output as `docs/specs/SPEC-{slug}.md`.

## Seed the Specification

- Copy the exact, unchanged block from `## Problem` through `### Release (Optional)` into the
  output file, including the Release heading and value.
- Do not analyze, rewrite, summarize, or add specification content during this operation.
- Do not add an H1 before specification generation.

## Generate the Specification

- Invoke `$agent-skills:using-agent-skills` to route specification creation from the copied
  requirements.
- Follow every skill and repository gate selected by the router.
- Prepend the generated specification to the output file.
- Preserve the copied requirements unchanged at the end for reference.

## Reruns and Recovery

- Inspect the existing output before writing.
- Resume from the first incomplete operation.
- Do not duplicate the requirements block or generated specification.
- Stop if existing content conflicts with the invoking task.

## Scope

- Create or update only `docs/specs/SPEC-{slug}.md`.
- Do not create a plan, Jira tickets, implementation changes, or deployment artifacts.
- Do not commit, push, merge, or deploy; return to the invoking task for its Git-finalization
  prompt.
- Preserve unrelated work.

## Verify and Report

- Confirm the specification precedes the copied requirements.
- Confirm the copied requirements exactly match the invoking task.
- Confirm the filename contains only the task slug and no unresolved placeholder.
- Report the specification path, whether it was created or resumed, and the verification result.
