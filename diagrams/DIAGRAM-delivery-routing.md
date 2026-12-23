# Delivery routing

Source notes for the README's routing figure. The authoritative Graphviz source is
[DIAGRAM-delivery-routing.dot](DIAGRAM-delivery-routing.dot); regenerate every rendition with
[render-diagrams.sh](../scripts/render-diagrams.sh).

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="DIAGRAM-delivery-routing-dark.png">
  <img alt="Each agent-tasks delivery mode, with the artifact it writes, and the agent-skills workflows it invokes, as commonly selected by the using-agent-skills router. init: interview-me, only when you ask. spec: spec-driven-development, documentation-and-adrs, api-and-interface-design, browser-testing-with-devtools. plan: planning-and-task-breakdown. ship, for each ticket: incremental-implementation, test-driven-development, debugging-and-error-recovery, documentation-and-adrs, git-workflow-and-versioning, code-review-and-quality; after the verified merge: shipping-and-launch. Then the change is deployed and verified, and the task closes." src="DIAGRAM-delivery-routing-light.png">
</picture>

## What it shows

Each mode hands its boundary to `using-agent-skills`, which chooses the workflows from the
task, its phase and the repository's gates. The lists are the router's common selections, not
a fixed contract, and skills in one box are peers rather than an execution order. `ship` routes
once per ticket, then again after the verified protected merge for release and deployment.
[DIAGRAM-push-and-merge](DIAGRAM-push-and-merge.md) shows the review and merge step up close.
`build-all` follows the same routes without stopping between modes. The independent
`timing-analysis` mode calls the
[shared report processor](../skills/agent-task/references/analysis-processing.md) on an
existing log without entering delivery.

## Style

Blue boxes are agent-tasks artifacts; green boxes headed **agent-skills** are the routed
workflows, reached along dashed green "invokes" arrows, as defined in
[DIAGRAM-how-a-task-flows](DIAGRAM-how-a-task-flows.md#style). Every green box shares one
minimum height so the lists stay top-aligned; raise `HEIGHT` on all four together if one grows.
