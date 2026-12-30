# agent-tasks — the Agentic Development Lifecycle

**Ship agent-written code you can vouch for.**

Agent Skills makes the agent capable. **agent-tasks makes the work follow your standards.**

Route a defect or enhancement through durable artifacts, tickets, and resume evidence.

[`agent-skills`](https://github.com/addyosmani/agent-skills) supplies the engineering workflows.
[`agent-task`](skills/agent-task/SKILL.md) applies them per task; customize prerequisites.
[`workflow-artifact-naming`](skills/workflow-artifact-naming/SKILL.md) places documents;
[`open-edit-close-execute`](skills/open-edit-close-execute/SKILL.md) processes inputs after editor/check completion.

## How a task flows

<a href="diagrams/DIAGRAM-how-a-task-flows.md"><picture>
  <source media="(prefers-color-scheme: dark)" srcset="diagrams/DIAGRAM-how-a-task-flows-dark.png">
  <img alt="init, spec, plan and ship, each writing the next mode's input and invoking agent-skills" src="diagrams/DIAGRAM-how-a-task-flows-light.png">
</picture></a>

## Quick Start

Install agent-skills first. For private forks or mirrors, ensure repository read access.

Codex:

```sh
codex plugin marketplace add addyosmani/agent-skills
codex plugin add agent-skills@agent-skills
codex plugin marketplace add orenlion1/agent-tasks
codex plugin add agent-tasks@agent-tasks
```

Claude Code:

```sh
claude plugin marketplace add addyosmani/agent-skills
claude plugin install agent-skills@addy-agent-skills
claude plugin marketplace add orenlion1/agent-tasks
claude plugin install agent-tasks@agent-tasks
```

OpenCode V2:

```sh
npx skills add addyosmani/agent-skills --global --agent opencode --yes
opencode plugin add github:orenlion1/agent-tasks
```

OpenCode stable:

```sh
npx skills add addyosmani/agent-skills --global --agent opencode --yes
npx skills add orenlion1/agent-tasks --skill agent-task --global --agent opencode --yes
```

GitHub Copilot:

```sh
npx skills add addyosmani/agent-skills --global --agent github-copilot --yes
npx skills add orenlion1/agent-tasks --skill agent-task --global --agent github-copilot --yes
```

Start a new session, then [run the workflow](#run-the-workflow). See the
[skills guide](skills/README.md) for more.

## Update agent-tasks and agent-skills

See the [versioning and release guide](VERSIONING.md).

Codex:

```sh
codex plugin marketplace upgrade agent-skills
codex plugin marketplace upgrade agent-tasks
```

Claude Code:

```sh
claude plugin update agent-skills@addy-agent-skills
claude plugin update agent-tasks@agent-tasks
```

OpenCode V2:

```sh
npx skills add addyosmani/agent-skills --global --agent opencode --yes
opencode plugin update agent-tasks
```

OpenCode stable:

```sh
npx skills add addyosmani/agent-skills --global --agent opencode --yes
npx skills add orenlion1/agent-tasks --skill agent-task --global --agent opencode --yes
```

GitHub Copilot:

```sh
npx skills add addyosmani/agent-skills --global --agent github-copilot --yes
npx skills add orenlion1/agent-tasks --skill agent-task --global --agent github-copilot --yes
```

Rerunning `npx skills add` refreshes a per-skill install. Verify installed contents in a new
session.

## How the native plugin is packaged

Codex and Claude install the allowlisted skill runtime distribution under `plugin/`.
Checked local snapshots keep `agent-task` self-contained. CI excludes repository-only maintenance files
and verifies pristine reinstalls. OpenCode 1.18 uses the per-skill fallback.

## Per-skill fallback

The [skills CLI](https://github.com/vercel-labs/skills#available-options) installs individual skills;
see the skills guide for standalone naming/editor/publication installation.

Codex:

```sh
npx skills add orenlion1/agent-tasks --skill agent-task --global --agent codex --yes
npx skills list --global --agent codex
```

GitHub Copilot:

```sh
npx skills add orenlion1/agent-tasks --skill agent-task --global --agent github-copilot --yes
npx skills list --global --agent github-copilot
```

Claude Code:

```sh
npx skills add orenlion1/agent-tasks --skill agent-task --global --agent claude-code --yes
npx skills list --global --agent claude-code
```

OpenCode stable:

```sh
npx skills add orenlion1/agent-tasks --skill agent-task --global --agent opencode --yes
npx skills list --global --agent opencode
```

For document storage, install both skills using the [setup guide](skills/README.md#document-storage).

Restart the session. `agent-task init` verifies prerequisites; naming runs independently.

## Open/edit/close/execute

Use `$open-edit-close-execute` with an existing TASK, PROMPT, INTENT, or arbitrary input file.
After closure/checks, automatically process saved requirements within caller authorization.
Never execute while the editor remains open.
See [installation and aliases](skills/README.md#copy-or-use-open-edit-close-execute).

## Workflow artifact names and locations

Copy the complete `skills/workflow-artifact-naming/` folder, including helper modes, into the
target's supported discovery directory. See [copy/configuration instructions](skills/README.md#copy-or-configure-workflow-artifact-naming)
and the [canonical contract](skills/workflow-artifact-naming/references/workflow-artifact-naming.md).
Optional target-root `workflow-artifact-naming.json` supports sibling locations:

```json
{
  "schema": "workflow-artifact-naming/v1",
  "locations": {"LOG": "../logs", "SPEC": "../specs"}
}
```

Precedence: explicit destination directory, configured type directory, default shown below.
Relative paths resolve from the target repository. Copy/install/update/reinit preserve user
configuration bytes; invalid settings block resolution. Ownership, collision, symlink and write
authority checks still apply.

## Document storage

Use `doc-storage` to archive selected files in GitHub, Bitbucket Cloud or a filesystem store.
Set the destination in `.settings`, then request a transfer separately. Releases through
`0.2.44` need a named profile.

```text
Set Document storage in the default settings group to https://github.com/OWNER/delivery-docs
Archive docs/tasks/TASK-demo.md and its linked report.
```

Snapshots preserve relative paths under `<source-repository>/`.
Local documents stay in place. The [setup guide](skills/README.md#document-storage) covers
migration from `external-docs`, verification and repository protections.

<a href="diagrams/DIAGRAM-external-docs-publication.md"><picture>
  <source media="(prefers-color-scheme: dark)" srcset="diagrams/DIAGRAM-external-docs-publication-dark.png">
  <img alt="Source and archive repositories use separate pull requests" src="diagrams/DIAGRAM-external-docs-publication-light.png">
</picture></a>

## Skill philosophy

“Skill as code”: each capability owns routing, workflow and verification. [Root policies](AGENTS.md#routing)
route without duplication. `doc-storage` owns snapshots, naming owns local paths, and
`agent-task` owns lifecycle/closure. [Routing cases](skill_evals/cases/doc-storage.json),
[behavior tests](tests/test_doc_storage_publication.py) and
[packaging tests](tests/test_plugin_distribution.py) verify those boundaries.

## Customize prerequisites

The first `init` copies [stock prerequisites](skills/agent-task/assets/prerequisites.md) to
persistent `~/.config/agent-task/prerequisites.md` when absent.

Edit that persistent file for your tools/checks; it survives updates.

## Customize ticket statuses

The default bug tracker uses `To Do` → `In Progress` → `In Review` → `Done`; `Blocked` records an
external dependency.

`~/.config/agent-task/ticket-statuses.md` is seeded from the
[stock file](skills/agent-task/assets/ticket-statuses.md) when absent; never overwritten. New files map
`pull-request-opened` to `In Review` with `Required: true`; `Pull Request` is configurable. An
existing persistent file with `Required: false` stays optional. To migrate, edit only the
`pull-request-opened` block and set `Target` to `In Review` and `Required` to `true`. See
[configuration contract](skills/agent-task/references/ticket-statuses.md).

## Customize completion reports

Reports default to enabled; disable with `Enabled: false` in
`~/.config/agent-task/completion-report.md`. [Configuration contract](skills/agent-task/references/completion-report.md).

## Code review policy

Agent Tasks reviews locally and follows repository CI, branch protection, and pull-request review
rules. It neither manages Copilot review requests nor requires a submitted Copilot review.
Existing `~/.config/agent-task/review-surfaces.md` files are ignored; repository policy controls
automatic or required review.

## Repository log-only updates

This source repository permits authorized standalone task-log/assets delivery through protected
merges, preserving history, frozen analytics and required gates. See
[AGENTS.md](AGENTS.md) and [CLAUDE.md](CLAUDE.md).

## Run the workflow

Provide requirements or copy the [task template](skills/agent-task/assets/TASK.md).
These standalone Codex examples use `$agent-task`; native plugins use `$agent-tasks:agent-task`:

```text
Use $agent-task init
```

`init` opens a draft filled from any `.settings`; save and close it to validate prerequisites and create the feature checkout
and task record. Configured IDE launch records acceptance, with availability/read-back limits in
the [skills guide](skills/README.md).
The shortest complete route is:

```text
Use $agent-task build-all
```

`build-all` runs the remaining lifecycle continuously, or invoke one mode at a time:

| Mode | What it does |
| --- | --- |
| `init` | Create or resume the task and its feature checkout |
| `spec` | Turn the confirmed task into an implementable specification |
| `plan` | Break the specification into ordered work and synchronize bug-tracking tickets |
| `ship` | Complete planned tickets, protected merge, configured deployment, live verification, and closure |
| `build-all` | Run `spec`, `plan`, and `ship` without stopping between modes |
| `timing-analysis` | Full report on an existing log, without running delivery |

Resume by invoking the same mode.

Analyze a log:

```text
Use $agent-task in timing-analysis mode for logs/LOG-simplify-modes.md
```

The [processor](skills/agent-task/references/analysis-processing.md) renders compact Gantt and milestone
sequence views with durations and local mode token observations. It preserves frozen reports/assets
and cutoffs. Standalone analysis permits local writes only.

<a href="diagrams/DIAGRAM-delivery-routing.md"><picture>
  <source media="(prefers-color-scheme: dark)" srcset="diagrams/DIAGRAM-delivery-routing-dark.png">
  <img alt="Each mode invoking its commonly routed agent-skills workflows" src="diagrams/DIAGRAM-delivery-routing-light.png">
</picture></a>

## Understand the outputs

Unconfigured artifact defaults:

| Output | Purpose |
| --- | --- |
| `docs/tasks/TASK-{slug}.md` | Requirements, identity, initialization evidence, and current handoff |
| `docs/specs/SPEC-{slug}.md` | Behavior and acceptance criteria |
| `docs/plans/PLAN-{slug}.md` | Ordered work, bug-tracking inventory, status, and delivery evidence |
| `docs/reports/REPORT-{slug}.md` | Verified completion summary |
| `logs/LOG-{slug}.md` | User-visible feedback and the engineering skills invoked for the task |
| Bug-tracking issues | Team-visible work items that move through the default lifecycle |

Record code, tests, review, pull request, merge, and deployment evidence at effective locations.

## Turn logging

`spec`, `plan`, `ship`, and `build-all` log feedback/skills to `logs/LOG-{slug}.md`;
shipping updates bug-tracking tickets. [Logging contract](skills/agent-task/references/turn-logging.md).

`## Timing Analysis` is enabled by default after every planned ticket completes. Render-tested
End-to-end Gantt timeline and Evidence-driven sequence use explicit timestamps; elapsed intervals
are distinct from runtime, with unobserved gaps labeled. Other views default disabled.

`~/.config/agent-task/timing-analysis.md` is created exclusively at closure/standalone entry, then
read back; existing settings are never overwritten. Disable:

```markdown
# Timing Analysis

Schema: `agent-task-timing-analysis/v1`

- **Enabled:** `false`
```

Re-enable by changing only:

```markdown
- **Enabled:** `true`
```
Skill invocations also mirror to structured JSONL under
[records](skills/agent-task/references/skill-invocation-records.md): every invocation in a
lifecycle turn, plus one event per file-backed skill read in any Codex session. Repeat
applications and context-inlined skills leave no evidence and stay uncovered.

On Claude Code the turn's model and effort need an opt-in: point `statusLine` at the packaged
`statusline_runtime_evidence.py`. Without it they stay `unavailable`, which also leaves timing
analysis without token figures. The plugin never writes that setting.

Raw logging and the per-turn `## Analytics Prelude` continue. [Local usage](skills/agent-task/scripts/collect_local_usage.py)
requires task/turn proof and no telemetry authentication. [Configuration policy](skills/agent-task/references/timing-analysis.md)
defines effective flags, legacy compatibility, invalid-setting gates, and authorized edits.
Historical reports/cutoffs remain frozen.

## FAQ

**Codex marketplace clone timed out after 30s?** Retry with a temporary sparse checkout.

```sh
codex -c 'marketplaces.agent-tasks.sparse_paths=[".agents/plugins","plugin"]' plugin marketplace upgrade agent-tasks
```

**Claude Code reports no token usage, or no context capacity.** None is a default. The host must
persist the transcript: a session inheriting the child-session marker has saving off; the host's
remedy is to force session persistence. Capture needs the statusline evidence above, or model and
effort stay `unavailable`. Usage needs an `agent-task-local-usage-bindings/v1` manifest proving the
turn from the transcript line whose whole text is one direct lifecycle command — a slash-command
form or an `@`-prefixed path proves nothing, and without `--manifest` preparation reports
`binding_manifest_unavailable`, a missing input, not a failure. Capacity needs that same evidence
passed as `--claude-runtime-root`, since a transcript records what a response spent, never the
window. Codex needs none of it: its rollout carries the runtime, the usage and the window.

## License

[MIT License](LICENSE).
