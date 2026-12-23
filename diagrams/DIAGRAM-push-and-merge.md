# Push and merge

Source notes for the push-and-merge figure, a close-up of the end of `ship` in
[DIAGRAM-delivery-routing](DIAGRAM-delivery-routing.md). The authoritative Graphviz source is
[DIAGRAM-push-and-merge.dot](DIAGRAM-push-and-merge.dot); regenerate every rendition with
[render-diagrams.sh](../scripts/render-diagrams.sh).

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="DIAGRAM-push-and-merge-dark.png">
  <img alt="The agent-tasks ship step pushes and merges, invoking agent-skills through using-agent-skills. 1, Review: the agent-skills workflow code-review-and-quality checks correctness, readability, architecture, security and performance. 2, Commit and merge: the agent-skills workflow git-workflow-and-versioning makes atomic commits and a pull request. The result is a protected merge of the reviewed head." src="DIAGRAM-push-and-merge-light.png">
</picture>

## What it shows

`using-agent-skills` routes a push-and-merge request to review first, then to version
control. `code-review-and-quality` reviews the change along five axes; they are peers, not an
execution order. `git-workflow-and-versioning` then shapes the commits and pull request, and
the change lands through a protected merge bound to the reviewed head, as
[shipping.md](../skills/agent-task/references/shipping.md) requires.

## Style

The blue box is the agent-tasks `ship` step; both green boxes headed **agent-skills** are
workflows from the agent-skills repository, entered along a dashed green "invokes" arrow, as
defined in [DIAGRAM-how-a-task-flows](DIAGRAM-how-a-task-flows.md#style). Both green boxes
share one minimum height so they stay top-aligned. This figure replaces a Mermaid
version, so the repository no longer keeps Mermaid theme configuration.
