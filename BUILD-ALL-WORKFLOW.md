# Build All Workflow

Execute Steps 2 through 5 from the invoking hydrated task file as one continuous workflow.

## Preconditions

- Require the invoking `docs/tasks/TASK-{slug}.md` file.
- Confirm Step 1 is complete and neither naming placeholder remains.
- Treat the invoking task file as the sole definition of Steps 2 through 5.
- Do not copy or redefine those steps in this workflow.

## Execution

- Execute Steps 2 through 5 in order.
- Execute each required substep exactly once.
- Skip only substeps explicitly marked optional.
- Invoke `$agent-skills:using-agent-skills` separately wherever the invoking task requires it.
- Preserve every prompt, gate, stop condition, validation requirement, commit, push, merge,
  deployment, and read-back requirement from the invoking task.
- Do not pause for intermediate confirmation unless a documented stop condition or material
  ambiguity requires user input.

## Reruns and Recovery

- Before each substep, inspect its expected local and remote outcome.
- Resume from the first incomplete substep.
- Do not recreate, recommit, repush, remerge, redeploy, or duplicate an outcome already verified
  as complete.
- Stop when existing state conflicts with the invoking task.

## Scope and Authority

- `build_all` selects continuous execution; it does not broaden product scope or independently
  grant authority absent from the invoking task and user instruction.
- Do not bypass required checks, branch protection, independent approval, credentials, or
  deployment controls.
- Preserve unrelated work.

## Completion Report

Report:

- Completed steps and substeps.
- Skipped optional substeps.
- Reused previously completed outcomes.
- Commits, pull requests, merges, deployments, and live read-back evidence.
- Any stopped or incomplete step and its exact blocker.
