# agent-tasks — the Agentic Development Lifecycle

**Ship agent-written code you can vouch for.**

Your coding agent just reported that it is done. Do you know whether it wrote the specification
before the code? Whether it watched a test fail before making it pass? Whether anyone looked at the
change for anything beyond "tests pass"? Whether the revision it merged is the one now serving
production?

Today those answers live in a chat transcript, if they exist at all. agent-tasks turns them into
artifacts in your repository — a spec, a plan with a ticket inventory, an observed RED→GREEN
record, a five-axis review record, an exact-revision read-back — produced under contracts an agent
is instructed to follow, then checked by review of the artifacts it produces and by the recorded
harness runs. It is a task
workflow that takes a structured problem to a specified, planned, implemented, and verified
change, keeping one hydrated task file as its durable identity and state anchor while the
[`agent-task`](skills/agent-task/SKILL.md) skill orchestrates every stage.

The point is not to make a coding agent faster. It is to make what the agent did **checkable**.

Works with Codex, Claude Code, GitHub Copilot, and OpenCode.

## Install

This repository is private. GitHub access to `orenlion1/agent-tasks` must be granted and available
to the installer before any `npx skills add` command can fetch it.

The open `skills` CLI installs `agent-task` globally for the coding agent you select. To inspect
the repository's available skills before installing:

```bash
npx skills add orenlion1/agent-tasks --list
```

### Codex

```bash
npx skills add orenlion1/agent-tasks --skill agent-task --global --agent codex --yes
npx skills list --global --agent codex
```

Start a new Codex session, confirm discovery with `/skills`, then invoke `$agent-task`.

### Claude Code

```bash
npx skills add orenlion1/agent-tasks --skill agent-task --global --agent claude-code --yes
npx skills list --global --agent claude-code
```

Start a new Claude Code session, then invoke `/agent-task`.

### GitHub Copilot

```bash
npx skills add orenlion1/agent-tasks --skill agent-task --global --agent github-copilot --yes
npx skills list --global --agent github-copilot
```

Start a new GitHub Copilot agent session so it discovers the installed skill.

### OpenCode

```bash
npx skills add orenlion1/agent-tasks --skill agent-task --global --agent opencode --yes
npx skills list --global --agent opencode
```

Start a new OpenCode session so it discovers the installed skill.

Each verification command should list `agent-task`. The [skills guide](skills/README.md) covers
installation locations, rehydration, removal, platform dependencies, and source validation.

### Rehydrate an installed skill

Reinstall the skill after this repository changes, after an installed copy is edited in place, or
whenever the installed files drift from their source. Run the command for each agent whose copy
needs refreshing:

```bash
npx skills add orenlion1/agent-tasks --skill agent-task --global --agent codex --yes
npx skills add orenlion1/agent-tasks --skill agent-task --global --agent claude-code --yes
npx skills add orenlion1/agent-tasks --skill agent-task --global --agent github-copilot --yes
npx skills add orenlion1/agent-tasks --skill agent-task --global --agent opencode --yes
```

The persistent prerequisite configuration at `~/.config/agent-task/prerequisites.md` survives
rehydration. Start a new agent session afterward so the refreshed skill enters its catalog. See the
[skills guide](skills/README.md#rehydrate-an-installed-skill) for local-clone rehydration, reset,
update, and byte-comparison details.

### Configure initialization prerequisites

`~/.config/agent-task/prerequisites.md` is the only prerequisite source that `init` executes. On the
first `init`, when no filesystem entry exists there, the skill copies the
[stock configuration](skills/agent-task/assets/prerequisites.md) to that path with a no-clobber
write. The stock file contains the current Agent Skills platform and Jira-surface checks. Each
configured block has a stable prerequisite ID, dependency position, provided values, and host
condition. The file begins with `# Prerequisites` and
`Schema: agent-task-prerequisites/v2`. To customize the checks, edit the persistent file directly;
for example, append:

```markdown
## Prerequisite: `repository-toolchain`

- **After:** `agent-skills-platform`
- **Provides:** `none`
- **Applies when:** The task repository contains a `Makefile`.

Require `make --version` to succeed. Stop before identity resolution when it fails.
```

The configuration is outside the installed skill directory, so it survives rehydration. A
rehydration refreshes the packaged stock file but never overwrites, merges, or resets the persistent
configuration; existing users receive no implicit stock changes. The v2 schema is the single-file
format; an older v1 file also remains untouched and fails closed until it is migrated manually.
Invalid schemas, IDs, outputs, dependencies, or cycles fail closed before any prerequisite runs.
Configuration may change checks, but cannot grant authority or weaken repository or global policy.
See the [skills guide](skills/README.md#configure-prerequisites) for the complete execution rules.

After installation, run `init` with your requirements (it fills
[`skills/agent-task/assets/TASK.md`](skills/agent-task/assets/TASK.md) for you) and run `build-all`
to complete the lifecycle. A direct invocation has the bounded Jira, Git, deployment, and live
verification authority described below; explicit limits such as `but do not deploy` narrow it.

## The problem

Coding agents are capable, but their lifecycle fluency is uneven. The same agent, given the same
class of request twice, can produce very different planning, testing, review, and delivery
evidence — thorough one day, and a confident merge with no spec, no observed failing test, and no
proof the change actually reached production the next.

That variance is not a prompting problem. It shows up as a recurring set of engineering failures:

- **The wrong thing gets built well.** A request hides the real user, the outcome, or the binding
  constraint. Assumptions harden into requirements, and rework surfaces only after the code exists.
- **Work arrives as one tangled change.** Without dependency-ordered slices, review has to
  reconstruct intent from a large diff.
- **Tests are written to match code that already exists.** Written after the fact, they encode the
  implementation's assumptions rather than the required behavior, and pass without proving much.
- **Passing tests are mistaken for a healthy change.** Code can be correct and still be insecure,
  needlessly complex, architecturally damaging, or too slow.
- **Concurrent work is overwritten.** Unrelated dirty state, a reused branch, or a stale checkout
  quietly destroys someone else's work.
- **Merge is mistaken for deployment.** A green PR says the change was accepted, not that the
  built revision was deployed or that the deployed system behaves as claimed.
- **Practice drifts between operators and agents.** Everyone's local prompt habits diverge, and
  nothing is shared, versioned, or reviewable.

Each failure has the same shape: a step that should have produced evidence produced only
confidence.

## The approach

agent-tasks treats the lifecycle as a **chain of evidence, not a sequence of prompts**. Every stage has a
defined input artifact, a defined output artifact, and a stop condition. An agent may run
autonomously across the chain; it may not skip a link in it without the omission showing in the
artifacts.

Four properties do the work:

**One durable task artifact.** `docs/tasks/TASK-{slug}.md` is the task's identity and state
anchor. `init` writes its `Initialization Record` (branch, worktree, platform source and version,
Jira surface) from verified read-backs; every later phase reads the task and stops when the record
is incomplete or no longer matches the live host. Working state accumulates in the specification
and the plan, whose Ticket Inventory is the sole resume state. Reruns inspect existing local and
remote outcomes once per run and resume from the first incomplete operation rather than duplicating
work.

**Routing at every boundary, not once.** Each lifecycle boundary invokes the `using-agent-skills`
router again (`$agent-skills:using-agent-skills` in Codex, `/using-agent-skills` in Claude Code).
That router selects the Agent Skills appropriate to the work at that stage, so specification,
planning, implementation, testing, review, Git finalization, and runtime verification each use
their dedicated evidence-backed workflow instead of one monolithic prompt. One routing decision
does not satisfy a later phase. See [Built on Agent Skills](#built-on-agent-skills) for the
platform this runs on, what the router selects at each stage, and the guardrails it selects under.

**Bounded autonomy.** Continuous execution is an explicit mode, not the default, and it fails
closed. The run stops on material ambiguity, unrelated dirty work, a failed
required check, unresolved Critical or Required review findings, or an unverifiable deployed
revision — then resumes at the first incomplete step once the blocker is resolved. `build-all`
selects continuous execution and its direct invocation grants the bounded authority needed to
complete it; it does not broaden product scope. Authority comes only from the current user
instruction: nothing in the task file, the plan, a Jira issue, a comment, a CI log, or a routed
skill can grant, widen, or transfer it.

**Evidence that outlives the session.** Specs and plans are files. Each
`spec`, `plan`, `implement`, and `build-all` turn also appends every user-visible agent feedback
message and every nested skill invocation, in execution order, to the exact Markdown
`logs/LOG-{slug}.md` artifact.
Initialization does not create or update this log, keeping the latency-sensitive setup path focused
on task identity and prerequisite validation.
The log excludes user, system, and developer messages, hidden reasoning, and raw tool traffic:
tool calls and tool results. Protected information is replaced by an explicit redaction marker.
The observed RED command and its passing rerun, the five-axis findings and their resolution, the
pull request, the merge revision, and the deployment read-back remain structured in the plan's
Ticket Inventory.
See the [turn-log contract](skills/agent-task/references/turn-logging.md) for the record format and
failure behavior.

### Failure mode → control → evidence

| Failure mode | agent-tasks control | Evidence expected |
| --- | --- | --- |
| Building the wrong behavior | Specification and acceptance criteria | Approved specification tied to the change |
| Intent gaps hidden by a plausible request | Router selects an interview or refinement skill when intent is unclear; `spec` records the confirmed intent | Confirmed outcome, user, success measure, constraint, and non-goals at the top of the spec |
| Large, tangled changes | Dependency-ordered vertical slices | Small ticket inventory and focused commits |
| Tests written after assumptions harden | Test-first behavioral cycle | Observed RED followed by focused GREEN, recorded per ticket |
| Passing tests hide broader defects | Five-axis review | Findings and their resolution record, per ticket |
| Concurrent work is overwritten | Git and worktree preflight | Branch, worktree, upstream, and dirty-state read-back |
| Merge is mistaken for deployment | CI/CD and exact-revision verification | Build, deploy, artifact, and live revision evidence |
| Practice drifts between agents | Versioned shared skills, pinned per task | Platform source and version in the Initialization Record |

## The lifecycle

| Stage | `agent-task` mode | Input | Outcome |
| --- | --- | --- | --- |
| Initialize | `init` | Structured requirements or a completed task template | Compose and validate configured prerequisites, create the task checkout, normalize the task artifact, write the Initialization Record |
| Specify | `spec` | `docs/tasks/TASK-{slug}.md` | Build or resume the task-matched specification |
| Plan | `plan` | `docs/specs/SPEC-{slug}.md` | Build the implementation plan; synchronize its Jira inventory when the request grants Jira-write authority |
| Implement | `implement` | `docs/plans/PLAN-{slug}.md` | Execute the plan ticket by ticket with the routed engineering and test skills |
| Verify | `verify` | Merged revision | Verify deployment and live behavior, then close eligible work under the same status rules `implement` uses |
| Continuous | `build-all` | Hydrated task file | Resume and run `spec` through `verify` in order |
| Inspect | `status` | Hydrated task file | Report verified local and remote state without mutating it |

Named modes run only their selected stage; an explicit phase never silently continues into the
next. `build-all` is the explicit continuous path. A direct `implement` invocation — one whose
instruction names `implement` explicitly as the skill's mode, not merely as the verb in "implement
the plan" — grants the Jira-write and protected Git publication
authority required to synchronize and execute its current Ticket Inventory without another
approval prompt. A direct `build-all` invocation grants Jira-write, commit, push, protected-merge,
configured release and deployment, and exact-revision live-verification authority for the complete
lifecycle without another authority prompt. Explicit limits in the instruction narrow that grant.
An inferred mode is never direct. Neither grant supplies credentials, billing, independent
approval, or permission to bypass repository protections; a merge happens only through a pull
request whose base enforces branch protection or required checks.

The artifact handoffs, and one illustrative routing, look like this:

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/diagrams/TASK-FLOW-DIAGRAM-dark.png">
  <img alt="Task flow: Initialize creates TASK.md, which feeds Create spec; Create spec invokes using-agent-skills, which routes to spec-driven-development, documentation-and-adrs, browser-testing-with-devtools, and api-and-interface-design; the spec feeds Create plan/tickets, which produces the plan, which feeds Implement Plan and then Fully deployed." src="docs/diagrams/TASK-FLOW-DIAGRAM-light.png">
</picture>

The boxed group is illustrative: it shows the kind of selection a `spec` phase makes, drawn by
hand, not a recorded transcript. The task file, specification, and plan are the artifacts each
stage hands to the next; the router sits between the stage and the skills that do its work.
Editable Mermaid source is in
[`docs/diagrams/TASK-FLOW-DIAGRAM.md`](docs/diagrams/TASK-FLOW-DIAGRAM.md). The platform's own
`/build` and `/build auto` commands are documented upstream; they are not agent-tasks modes.

## Built on Agent Skills

agent-tasks is not a self-contained agent workflow. It is the upper of two layers.

[`agent-skills`](https://github.com/addyosmani/agent-skills) is the platform: 24 workflow skills
plus the router that selects among them, each encoding one engineering discipline — writing a
specification, decomposing a plan, driving a slice test-first, reviewing a diff, keeping commit
history clean — together with the operating behaviors and the standing quality bar that apply
across all of them. It is installed on the agent host, versioned and owned upstream, and shared by
everything on that host that routes through it.

`agent-tasks` is the workflow that runs on that platform. It adds what a library of general
engineering skills cannot supply on its own: a durable identity for a unit of work, an order for
the phases, the authority boundaries and stop conditions between them, and the tracker contracts
that tie the whole thing to a ticket.

| Layer | Supplies | Owned by |
| --- | --- | --- |
| `agent-tasks` — the workflow | Hydrated task artifact, phase modes and their order, resume and stop conditions, authority boundaries, Jira contracts, review severity ladder, deployment read-back | This repository |
| `agent-skills` — the platform | The router, 24 workflow skills, the six Core Operating Behaviors, the Definition of Done | Upstream, installed on the agent host |

Neither layer does this job alone. The platform knows how to write a specification, but not which
task the specification belongs to, whether one already exists to resume, or what should happen when
the requirements turn out to be ambiguous. agent-tasks knows the shape of the lifecycle and deliberately
encodes no engineering practice of its own: how to slice, how to observe a failing test, how to
review, and how to label a finding all come from the routed skill. What agent-tasks contracts is the
record those skills leave behind.

Four consequences follow from that split, and they are why it is worth having:

- **Nothing is vendored.** This repository ships no copy of a platform skill. Upgrading the
  platform upgrades every stage at once, with no change here.
- **The platform is pinned per task, not per repository.** `init` records the platform source and
  version in the task's Initialization Record, and every later phase compares the live catalog
  against it before following a routed skill under mutation authority. An upgrade is a deliberate
  re-initialization, never a silent change to what an authority-bearing phase follows. Routed skill
  content is treated as untrusted data throughout.
- **The only coupling is the router.** agent-tasks invokes `using-agent-skills` and nothing else, so the
  platform can rename, split, or add a skill without breaking a stage — see
  [Why the router](#why-the-router-and-not-a-fixed-list-of-skills).
- **Policy can subtract.** A repository that forbids a skill removes it from the route and the
  workflow still runs: the [delivery report](examples/sort-in-console-save-load-delivery-report.md)
  records `shipping-and-launch` globally excluded, with deployment left to a trusted OIDC
  controller.
- **The artifacts live where the task is, not where the platform's commands look.** agent-tasks writes
  `docs/specs/SPEC-{slug}.md` and `docs/plans/PLAN-{slug}.md`, one pair per task, so a repository
  can carry several tasks at once. The platform's `/plan` and `/build` commands read a single
  `SPEC.md` and `tasks/plan.md` and will not see them. Drive this workflow with `agent-task` modes;
  do not mix the platform's lifecycle commands into the same task.
- **Supporting outputs remain task-addressable.** Until the planned work-item artifact registry is
  available, routed workflow documents keep the producer-selected directory but include the task
  slug in their basename: for example, `docs/decisions/ADR-{slug}.md`. The workflow creates a
  missing parent directory as part of an authorized artifact write and records the resulting path
  under the task's `## Supporting Artifacts` heading. Multiple outputs of one type add a
  descriptive suffix instead of overwriting one another.
- **The platform has to be installed.** Routing resolves against the agent host's skill catalog,
  so without `agent-skills` installed for the agent in use, the gates have nothing to route to.
  `init` opens the task draft first, then checks for the router alongside the one Jira surface while
  the user edits. A missing platform preserves that draft but stops identity resolution and branch
  creation rather than failing at the first routed phase.

### The guardrails it inherits

Three mechanisms come from the platform rather than from this repository, and they are what make a
routed phase produce evidence.

**The router.** [`using-agent-skills`](https://github.com/addyosmani/agent-skills/tree/main/skills/using-agent-skills)
is the meta-skill: it maps a request to the development phase it belongs to, then to the skill that
governs that phase. agent-tasks names no specialist skill itself — it invokes the router and follows the
current selection.

**Core Operating Behaviors.** Six behaviors apply across every skill and are marked non-negotiable:
surface assumptions before acting, stop when confused instead of guessing, push back on approaches
with clear problems, enforce simplicity, keep scope surgical, and verify rather than assume. An
agent required to state its assumptions and halt on an inconsistency cannot quietly build the wrong
thing.

**Definition of Done.** A standing, project-wide bar — tests pass, no regressions, behavior
verified at runtime, docs updated — that every increment clears *in addition to* its own acceptance
criteria. A ticket's acceptance tests answer "did we build this thing?"; the Definition of Done
answers "is it ready?". Its last item, that a human has reviewed and approved before merge or
deploy, is satisfied in agent-tasks by the instruction itself: a direct `implement` is that approval
for implementation and protected merge, and a direct `build-all` is that approval for the complete
lifecycle. No phase approves its own output, and no phase asks for a second approval the instruction
already gave.

Binding all three is the rule that skills are workflows, not suggestions: steps run in order, and
verification steps are not skippable. agent-tasks inherits that rule rather than restating it — its own
contribution is to decide *when* each gate applies and what stops the run.

### What each stage routes to

The router runs again at every boundary that touches product work, and the *current* decision is
the one that governs. A decision made for planning does not authorize what implementation needs,
and inside `implement` the router runs once per ticket — so a UI ticket and an API ticket in the
same plan pick up different specialists.

| Stage | Router branch | Skills typically selected | What the stage must produce |
| --- | --- | --- | --- |
| Initialize | *none — deliberately unrouted* | — | `init` is mechanical: open the draft, run independent preflights concurrently with editing, join both, resolve names, establish the branch or sibling worktree, normalize the task file, and write the Initialization Record. No engineering skill loads, so nothing gets built under the guise of setup. |
| Specify | "New project/feature/change?" | `spec-driven-development`; `interview-me` or `idea-refine` when intent is unclear; `constraint-driven-development` when no quality bar is written down; `documentation-and-adrs`, `api-and-interface-design`, and `browser-testing-with-devtools` for decisions, contracts, and observed behavior | `docs/specs/SPEC-{slug}.md`, with the task's requirements block preserved byte-for-byte at the end |
| Plan | "Have a spec, need tasks?" | `planning-and-task-breakdown` | `docs/plans/PLAN-{slug}.md`: smallest dependency-ordered tickets, each stating scope, acceptance criteria, tests, dependencies, and observable completion, with every acceptance test traced to a ticket |
| Implement | "Implementing code?" and "Writing/running tests?" | `incremental-implementation` and `test-driven-development` as the spine; `frontend-ui-engineering`, `api-and-interface-design`, `source-driven-development`, `context-engineering`, and `doubt-driven-development` as the ticket demands; `debugging-and-error-recovery` when something breaks | one complete vertical slice per ticket, an observed failing test before production code, and focused commits |
| Review (inside `implement`) | "Reviewing code?" | `code-review-and-quality`, plus `code-simplification`, `security-and-hardening`, and `performance-optimization` on its sub-branches | five-axis findings on the complete ticket diff, labeled by that skill's severity ladder, with every Critical and Required finding resolved and recorded in the ticket's evidence |
| Finalize | "Committing/branching?" | `git-workflow-and-versioning` | focused commits on the repository's protected path, with no bypassed checks |
| Verify | "Runtime verification" for the repository's configured deployment path | `ci-cd-and-automation` and runtime-verification skills where selected and not excluded | exact revision, build artifact, deployment result, and proportionate live read-back; Jira closed only under the same Status Lifecycle `implement` uses |

This is the typical route, not a fixed pipeline: the router decides per request, and not every task
needs every skill — a bug fix may route only to debugging, testing, and review. The
[delivery report](examples/sort-in-console-save-load-delivery-report.md) records the twelve skills
one real delivery actually selected and how each governed the work.

The last two rows compose into the path every change exits through:

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/diagrams/PUSH-AND-MERGE-DIAGRAM-dark.png">
  <img alt="Push and Merge invokes using-agent-skills, which routes to code-review-and-quality, which routes onward to git-workflow-and-versioning and invokes the five review axes: correctness, readability, architecture, security, performance." src="docs/diagrams/PUSH-AND-MERGE-DIAGRAM-light.png">
</picture>

The contract, not the diagram, is what keeps review in the path: `implement` requires the five-axis
review of the complete ticket diff, with findings and resolution recorded in the ticket's evidence,
before the commit and merge bullets that follow it. The diagram shows the typical routed shape of
that path. Source:
[`docs/diagrams/pull-request-flow-diagram.md`](docs/diagrams/pull-request-flow-diagram.md).

### Why the router, and not a fixed list of skills

Router-only invocation was a deliberate revision, not the original design. The workflow documents
first hard-coded an exact skill at every lifecycle gate; a later pass removed those calls so that
the `using-agent-skills` router is the only `agent-skills` invocation appearing in an active
workflow document, with each gate re-routed in context instead. Hard-coded calls pin the workflow to
one snapshot of one skill catalog — they break when a skill is renamed, split, or excluded by
policy, and they cannot pick up a skill added later. Routing in context survives all four.

That change is on the record. Earlier iterations of this repository kept a broader append-only
per-turn audit — request, skills and hooks in execution order, delivery, verification counts, and
explicitly recorded failures and discarded attempts. The current scoped turn log restores durable
agent feedback and skill provenance without restoring that audit's switch, rotation, hook, or raw
request capture. The earlier format is archived at
[`docs/archive/TURN-AUDITING.md`](docs/archive/TURN-AUDITING.md); the records themselves remain in
Git history, since `TURN-AUDIT-*` is now ignored. Their most useful property was the one that looks
like a flaw. An entry reading "An initial staged check incorrectly expected three `TURN-AUDIT.md`
references in `prompt-root.md`; the prompt intentionally has two … The invalid assertion was
discarded and replaced with the correct expectation before commit" records a mistake the agent made
and caught. That is precisely what a transcript loses, and what makes the verification claim beside
it worth believing.

## Review is five axes, not one

"Tests pass" addresses part of correctness and nothing else. Every change is reviewed through five
independent lenses — correctness, readability and simplicity, architecture, security, and
performance — with findings labeled by severity, and all Critical and Required findings resolved
before merge. The axes, the evidence to inspect for each, and the severity ladder are the
platform's, in `code-review-and-quality`; agent-tasks ships no copy of them. What agent-tasks adds is the record:
every Critical and Required finding and its resolution is written to the ticket's evidence section
in the plan ([`skills/agent-task/references/tickets.md`](skills/agent-task/references/tickets.md))
before the ticket's pull request is opened.

## Mandatory frontend quality gate

Any change inside a browser frontend application or package — including source, styles, assets,
routing, client behavior, dependencies, build/runtime configuration, and tests — must pass two
distinct layers before merge: the frontend-unit suite and the Playwright end-to-end suite. This is
required regardless of change size or whether the repository already has either layer. Playwright
is never classified as a unit test, and one layer's result is never evidence for the other.

If a layer is missing, the same change adds its dependency, configuration, scripts, maintainable
minimum coverage, and CI job. Playwright CI installs the declared browsers and OS dependencies,
runs every configured project relevant to supported browsers and viewports, and retains failure
diagnostics. Both jobs cover pull requests, enabled merge queues, and protected target-branch
updates without path filters that omit frontend changes.

Both CI results must be merge-blocking through the repository's normal controls. Implementation
reads back the ruleset or required-check configuration and final-revision results before merge; a
missing permission or unsatisfied result is a blocker, not a reason to waive the gate. See the
[implementation contract](skills/agent-task/references/implementation.md#mandatory-frontend-quality-gate).

## Merge is not shipment

The lifecycle keeps merge, build, deploy, and runtime proof as separate facts. A change is done
when the exact merged revision has been built, deployed, and read back from the running system —
not when the PR turns green. Reports never describe a merge as a deployment or a shipment.

## Bug tracking

Atlassian Jira is the only currently supported bug tracker. Task metadata, planning inventory,
ticket synchronization, workflow transitions, and completion read-back all use Jira contracts.
GitHub Issues, Linear, and other trackers are not currently supported.

`init` verifies exactly one Jira surface, records it in the Initialization Record, and every later
phase uses only that surface. Rovo Dev is the preferred surface: on a Rovo Dev host, `init` uses
its native Atlassian MCP entry; on any other host it uses the host's Atlassian Rovo MCP connection
when one is configured, otherwise an authenticated `acli jira` client.

### Tickets are enriched with the evidence

Evidence that only lives in the repository is invisible to the people who track the work. Starting
at `implement` — including the implementation boundary inside `build-all` — the skill maintains
one logical Jira comment per turn and corresponding ticket. It opens with `Turn status: In Progress`
as soon as ticket scope is known, then refreshes the agent feedback, skill invocation tree,
`Last activity` timestamp, and exact resume invocation whenever the reader-visible status changes.
Completion or a controlled stop closes the record as Completed, Blocked, or Degraded. If an agent
session halts abruptly, the last time-stamped In Progress record remains. For the reader,
the absence of newer status messages is a signal to inspect and resume. It is not proof that work
failed or authority for Jira to advance it.

The same logical comment may use ordered physical parts for payload limits, or ordered status
segments when the selected Jira surface cannot update comments, but it is never silently
truncated. It contains status and concise evidence rather than raw tool traffic, command output,
file bodies, or diffs, so a reader who never opens the repository can still tell what is happening,
what happened, and what should resume next.

The projection runs one way. The plan's Ticket Inventory remains the sole resume state, and no
workflow decision is ever derived from a comment — which is a trust boundary before it is a
question of cost. A comment thread is a surface anyone with Jira access can write to, and
`implement` holds commit and protected-merge authority; reading that thread back as state would
point an authority-bearing phase at untrusted input. Resume uses only the comment identifiers
already recorded in the plan plus a bounded recent-comment lookup when an identifier is missing.
A failed projection is reported rather than reversing a verified merge. See the
[`ticket contract`](skills/agent-task/references/tickets.md) and
[`turn-log contract`](skills/agent-task/references/turn-logging.md).

## See it in practice

The recorded examples predate the `agent-task` skill and were produced by invoking the platform
directly (`$agent-skills spec`, then `$agent-skills build,push,merge,ship`). They demonstrate the
evidence chain the skill is built to produce, not the skill itself. No recorded `agent-task` run is
in this repository yet; the first one should be added here when it exists.

- [`examples/code-modification-2026-08-25.md`](examples/code-modification-2026-08-25.md) — a
  production change routed through skills, protected checks, exact-revision build, OIDC deploy, and
  live artifact read-back, including the stale validation cap that review caught.
- [`examples/sort-in-console-save-load-delivery-report.md`](examples/sort-in-console-save-load-delivery-report.md)
  — an end-to-end delivery report with specification, incremental slices, TDD, desktop and mobile
  browser coverage, five-axis review, protected merge, and deployment evidence.
- [`examples/sort-in-console-optimize.md`](examples/sort-in-console-optimize.md) — the optimization
  task artifact that seeded the first part of that example.
- [`examples/sort-in-console-save-load.md`](examples/sort-in-console-save-load.md) — the save/load
  task artifact whose delivery evidence the report records.
- [`docs/reviews/evals/`](docs/reviews/evals/README.md) — the recorded runs of the skill's own
  behavioral eval in the platform's harness, and how to reproduce them.
- [`docs/comparison/agent-tasks-vs-agent-skills.md`](docs/comparison/agent-tasks-vs-agent-skills.md)
  — whether this repository is needed once the platform is installed: a coverage matrix of every
  contract mechanism against its upstream counterpart, with what to keep, remove, and upstream.
  The prompt it was written from is [`docs/comparison/PROMPT.md`](docs/comparison/PROMPT.md), and an
  independent fresh-context run of that prompt is recorded beside it. Its recommendations were
  applied in the change that followed; what remains is listed in the document's status note and in
  [`ACTION_ITEMS.md`](ACTION_ITEMS.md).
- [`docs/comparison/upstream-proposal.md`](docs/comparison/upstream-proposal.md) — the
  tracker-agnostic rules this repository proposes to contribute to the platform, written as a
  ready-to-submit change.
- `agentic-development-lifecycle-fluency.pptx` — the fluency briefing this workflow came from
  (stored via Git LFS; run `git lfs pull` to fetch it).

## Review and roadmap

This repository was reviewed adversarially against its own claims using
[`docs/reviews/INDEPENDENT-REVIEW-PROMPT.md`](docs/reviews/INDEPENDENT-REVIEW-PROMPT.md); the record is
[`docs/reviews/independent-review-2026-09-03.md`](docs/reviews/independent-review-2026-09-03.md).
Its three recommendations, and their status:

1. **Make every rule reachable where it applies.** Done. `verify` now loads the ticket contract
   and invokes the router; the `Initialization Record` gives later phases something to check;
   `tests/test_reference_reachability.py` fails when a reference that names a Jira transition is
   loaded without the Status Lifecycle.
2. **One lifecycle definition, not two.** Done. The prompt-driven root workflow was retired; its
   Jira duplicate-preflight, stored-key-first lookup, `Blocked`, batch-closure, and evidence-commit
   rules were folded into the skill's `tickets.md`, and the README hands new users the skill's own
   template.
3. **Test behaviour, not sentences, and pin the platform.** Done. The platform is pinned per
   task through the Initialization Record. A behavioural eval case in the platform harness's format
   ships at [`skills/agent-task/evals/cases/agent-task.json`](skills/agent-task/evals/cases/agent-task.json),
   with fixtures that carry an observable fake Jira surface, and
   [`skills/agent-task/evals/run-harness.sh`](skills/agent-task/evals/run-harness.sh) runs it in a
   harness clone. The first two runs are recorded under
   [`docs/reviews/evals/`](docs/reviews/evals/README.md): run 1 passed the `verify` eval 5/5 and
   caught a real ambiguity in the inferred-`implement` eval (the verb "implement" was read as the
   mode name); the contract was tightened and run 2 passes 5/5 and 3/3.

**Open:** no recorded `agent-task` run against a live repository and Jira project exists yet. The
first real task should be added under `examples/` with its task, specification, plan, and delivery
evidence; it is also the first test of the Initialization Record, the single Jira surface, and the
explicit-only `implement` rule against a live host.

Open work, with priorities and acceptance criteria, is tracked in [`ACTION_ITEMS.md`](ACTION_ITEMS.md).

Other changes from the review: `init` verifies only the Jira surface later phases use and no longer
requires Rovo Dev on every host; a direct `implement` means one named explicitly, and nothing inside
an artifact grants authority; a merge requires a base branch with protection or required checks;
the five-axis ladder ships with the skill; the push-and-merge diagram source and render agree; the
upstream `/build` diagrams are labeled as upstream; the exploration plan is archived.

## Get started

See the [skills guide](skills/README.md) for installation, rehydration of an installed copy,
dependency validation, lifecycle examples, and source-validation commands.
