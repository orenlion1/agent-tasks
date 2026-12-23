# How a task flows

Source notes for the README's first figure. The authoritative Graphviz source is
[DIAGRAM-how-a-task-flows.dot](DIAGRAM-how-a-task-flows.dot). Regenerate every rendition with
[render-diagrams.sh](../scripts/render-diagrams.sh) after editing it: the light and dark PNGs
the README embeds, their SVGs, and an adaptive SVG that follows the reader's colour scheme.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="DIAGRAM-how-a-task-flows-dark.png">
  <img alt="Four modes in order. 1, init records the request, identity and platform and writes TASK-{slug}.md. 2, spec defines behavior and acceptance criteria and writes SPEC-{slug}.md. 3, plan orders the work, syncs bug-tracking tickets and writes PLAN-{slug}.md. 4, ship completes tickets, merges, deploys, verifies live and writes REPORT-{slug}.md. Each mode invokes agent-skills workflows through using-agent-skills: init invokes interview-me only if you ask, spec invokes spec-driven-development and, when the work needs it, git-workflow-and-versioning and api-and-interface-design, plan invokes planning-and-task-breakdown and, when the work needs it, spec-driven-development, and ship invokes incremental-implementation, test-driven-development, code-review-and-quality and git-workflow-and-versioning and, when the work needs it, documentation-and-adrs, ci-cd-and-automation, debugging-and-error-recovery, source-driven-development, code-simplification and shipping-and-launch. The task then closes with evidence you can audit." src="DIAGRAM-how-a-task-flows-light.png">
</picture>

## What it shows

The four delivery modes in order. Each blue box says what the mode does and names the artifact
it writes; that artifact is the next mode's input. Below it, a green box headed **agent-skills**
names the workflows the mode invokes from the separate
[agent-skills](https://github.com/addyosmani/agent-skills) repository, always through its
`using-agent-skills` router. The names come from the skill invocations recorded in this
repository's [archived task logs](https://example.invalid/archive
and in archived delivery logs. The first group is invoked in nearly every
logged run of that mode, and the group under *when the work needs it* in only some. No log
records an `init` invocation; `interview-me` runs only on request. `ship` ends with the task closed on recorded evidence. Paths are the unconfigured defaults under `docs/`; configured repositories resolve
them through [workflow-artifact-naming](../skills/workflow-artifact-naming/SKILL.md).

Left out on purpose, and covered in the README instead: `build-all` (runs `spec`, `plan` and
`ship` without stopping), `timing-analysis` (reads an existing log, no delivery), the task log
written every turn, and rarer routes and their conditions, which
[DIAGRAM-delivery-routing](DIAGRAM-delivery-routing.md) shows.

## Style

The house style shared with skill-sync, skill-ownership and investigation-skills: GitHub
Primer greys, numbered phases, and Okabe–Ito accents that stay distinct under common
colour-vision deficiencies. Every agent-tasks figure uses one encoding for ownership:

- **Blue** (`#0072b2`): agent-tasks itself, its modes and the artifacts they write.
- **Bluish green** (`#009e73`), headed **agent-skills** in text: a workflow from the
  agent-skills repository. The heading carries the meaning without colour.
- **Dashed green arrow labelled "invokes"**: agent-tasks calling into agent-skills through
  `using-agent-skills`. Solid grey arrows are agent-tasks handoffs.
The source is written in the light palette; the render script maps each light colour to a dark
counterpart and fails on any colour it cannot map.
