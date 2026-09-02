# ADLC — the Agentic Development Lifecycle

**Ship agent-written code you can vouch for.**

Your coding agent just reported that it is done. Do you know whether it wrote the specification
before the code? Whether it watched a test fail before making it pass? Whether anyone looked at the
change for anything beyond "tests pass"? Whether the revision it merged is the one now serving
production?

Today those answers live in a chat transcript, if they exist at all. ADLC turns them into artifacts
in your repository — a spec, a plan, an observed RED→GREEN cycle, a five-axis review record, an
exact-revision read-back — produced by gates the agent cannot skip. It is a task workflow that
takes a structured problem to a specified, planned, implemented, and verified change, keeping one
hydrated task file as its durable identity and state anchor while the
[`adlc-task`](skills/adlc-task/SKILL.md) skill orchestrates every stage.

The point is not to make a coding agent faster. It is to make what the agent did **checkable**.

Works with Codex, Claude Code, GitHub Copilot, and OpenCode. Installing it is one command:

```bash
npx skills add orenlion1/agent-tasks --skill adlc-task --global --agent claude-code --yes
```

Then hand it a filled-in [`TASK.md`](TASK.md) and run `build-all`.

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

ADLC treats the lifecycle as a **chain of evidence, not a sequence of prompts**. Every stage has a
defined input artifact, a defined output artifact, and a stop condition. An agent may run
autonomously across the chain; it may not skip a link in it.

Four properties do the work:

**One durable task artifact.** `docs/tasks/TASK-{slug}.md` is the task's identity and state anchor.
Every phase reads it and writes back to it, so a resumed or re-routed run recovers state from the
repository instead of from conversation history. Reruns inspect existing local and remote outcomes
and resume from the first incomplete operation rather than duplicating work.

**Routing at every boundary, not once.** Each lifecycle boundary invokes
`$agent-skills:using-agent-skills` again. That router selects the Agent Skills appropriate to the
work at that stage, so specification, planning, implementation, testing, review, Git finalization,
and runtime verification each use their dedicated evidence-backed workflow instead of one
monolithic prompt. One routing decision does not satisfy a later phase. See
[Built on Agent Skills](#built-on-agent-skills) for the platform this runs on, what the router
selects at each stage, and the guardrails it selects under.

**Bounded autonomy.** Continuous execution is an explicit mode, not the default, and it fails
closed. The run stops on material ambiguity, unrelated dirty work, missing authority, a failed
required check, unresolved Critical or Required review findings, or an unverifiable deployed
revision — then resumes at the first incomplete step once the blocker is resolved. `build-all`
selects continuous execution; it does not broaden scope or grant authority the invoking instruction
did not.

**Evidence that outlives the session.** Specs, plans, ticket inventories, observed RED→GREEN
cycles, five-axis review findings, commits, protected merges, and exact-revision read-back are all
artifacts in the repository. The record of what happened does not depend on a transcript.

### Failure mode → control → evidence

| Failure mode | ADLC control | Evidence expected |
| --- | --- | --- |
| Building the wrong behavior | Specification and acceptance criteria | Approved specification tied to the change |
| Intent gaps hidden by a plausible request | Interview before specifying | Confirmed outcome, user, success measure, constraint, and non-goals |
| Large, tangled changes | Dependency-ordered vertical slices | Small ticket inventory and focused commits |
| Tests written after assumptions harden | Test-first behavioral cycle | Observed RED followed by focused GREEN |
| Passing tests hide broader defects | Five-axis review | Findings and their resolution record |
| Concurrent work is overwritten | Git and worktree preflight | Branch, worktree, upstream, and dirty-state read-back |
| Merge is mistaken for deployment | CI/CD and exact-revision verification | Build, deploy, artifact, and live revision evidence |
| Practice drifts between agents | Versioned shared skills | Source, version, owner, and validation status |

## The lifecycle

| Stage | `adlc-task` mode | Input | Outcome |
| --- | --- | --- | --- |
| Initialize | `init` | Completed `TASK.md` | Validate dependencies, create the task checkout, and normalize the task artifact |
| Specify | `spec` | `docs/tasks/TASK-{slug}.md` | Build or resume the task-matched specification |
| Plan | `plan` | `docs/specs/SPEC-{slug}.md` | Build the implementation plan and synchronize its Jira inventory |
| Implement | `implement` | `docs/plans/PLAN-{slug}.md` | Execute the plan ticket by ticket with the routed engineering and test skills |
| Verify | `verify` | Merged revision | Verify deployment and live behavior, then close eligible work |
| Continuous | `build-all` | Hydrated task file | Resume and run `spec` through `verify` in order |
| Inspect | `status` | Hydrated task file | Report verified local and remote state without mutating it |

Named modes run only their selected stage; an explicit phase never silently continues into the
next. `build-all` is the explicit continuous path. A direct `implement` invocation grants the
Jira-write and protected Git publication authority required to synchronize and execute its current
Ticket Inventory without another approval prompt. Other modes still require the current instruction
to grant external mutation authority. No mode independently grants release or deployment authority
or bypasses repository protections.

The artifact handoffs, and one recorded routing, look like this:

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/diagrams/TASK-FLOW-DIAGRAM-dark.png">
  <img alt="Task flow: Initialize creates TASK.md, which feeds Create spec; Create spec invokes using-agent-skills, which routes to spec-driven-development, documentation-and-adrs, browser-testing-with-devtools, and api-and-interface-design; the spec feeds Create plan/tickets, which produces the plan, which feeds Implement Plan and then Fully deployed." src="docs/diagrams/TASK-FLOW-DIAGRAM-light.png">
</picture>

The boxed group is not an illustration of what *could* be selected — it is the completed routing
from a real `spec` phase. The task file, specification, and plan are the artifacts each stage hands
to the next; the router sits between the stage and the skills that do its work. Editable Mermaid
source is in [`docs/diagrams/TASK-FLOW-DIAGRAM.md`](docs/diagrams/TASK-FLOW-DIAGRAM.md), and
[`docs/build-all-command/`](docs/build-all-command/) and
[`docs/build-command/`](docs/build-command/) diagram the autonomous and single-task command paths
with their gates and stop conditions.

## Built on Agent Skills

ADLC is not a self-contained agent workflow. It is the upper of two layers.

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
| `agent-tasks` — the workflow | Hydrated task artifact, phase modes and their order, resume and stop conditions, authority boundaries, Jira contracts, deployment read-back | This repository |
| `agent-skills` — the platform | The router, 24 workflow skills, the six Core Operating Behaviors, the Definition of Done | Upstream, installed on the agent host |

Neither layer does this job alone. The platform knows how to write a specification, but not which
task the specification belongs to, whether one already exists to resume, or what should happen when
the requirements turn out to be ambiguous. ADLC knows the shape of the lifecycle but deliberately
encodes no engineering practice of its own — it never tells an agent how to review a diff, only
that the diff is reviewed before the stage may advance.

Four consequences follow from that split, and they are why it is worth having:

- **Nothing is vendored.** This repository ships no copy of a skill. Upgrading the platform
  upgrades every stage at once, with no change here.
- **The only coupling is the router.** ADLC invokes `$agent-skills:using-agent-skills` and nothing
  else, so the platform can rename, split, or add a skill without breaking a stage — see
  [Why the router](#why-the-router-and-not-a-fixed-list-of-skills).
- **Policy can subtract.** A repository that forbids a skill removes it from the route and the
  workflow still runs: the [delivery report](examples/sort-in-console-save-load-delivery-report.md)
  records `shipping-and-launch` globally excluded, with deployment left to a trusted OIDC
  controller.
- **The platform has to be installed.** Routing resolves against the agent host's skill catalog,
  so without `agent-skills` installed for the agent in use, the gates have nothing to route to.
  `init` checks for the router in its fail-closed preflight, alongside the Atlassian surfaces, so a
  missing platform stops the run before a task is created rather than at the first routed phase.

### The guardrails it inherits

Three mechanisms come from the platform rather than from this repository, and they are what make a
routed phase produce evidence.

**The router.** [`using-agent-skills`](https://github.com/addyosmani/agent-skills/tree/main/skills/using-agent-skills)
is the meta-skill: it maps a request to the development phase it belongs to, then to the skill that
governs that phase. ADLC names no specialist skill itself — it invokes the router and follows the
current selection.

**Core Operating Behaviors.** Six behaviors apply across every skill and are marked non-negotiable:
surface assumptions before acting, stop when confused instead of guessing, push back on approaches
with clear problems, enforce simplicity, keep scope surgical, and verify rather than assume. An
agent required to state its assumptions and halt on an inconsistency cannot quietly build the wrong
thing.

**Definition of Done.** A standing, project-wide bar — tests pass, no regressions, behavior
verified at runtime, docs updated — that every increment clears *in addition to* its own acceptance
criteria. A ticket's acceptance tests answer "did we build this thing?"; the Definition of Done
answers "is it ready?".

Binding all three is the rule that skills are workflows, not suggestions: steps run in order, and
verification steps are not skippable. ADLC inherits that rule rather than restating it — its own
contribution is to decide *when* each gate applies and what stops the run.

### What each stage routes to

The router runs again at every boundary that touches product work, and the *current* decision is
the one that governs. A decision made for planning does not authorize what implementation needs,
and inside `implement` the router runs once per ticket — so a UI ticket and an API ticket in the
same plan pick up different specialists.

| Stage | Router branch | Skills typically selected | What the stage must produce |
| --- | --- | --- | --- |
| Initialize | *none — deliberately unrouted* | — | `init` is mechanical: resolve names, establish the branch or sibling worktree, normalize the task file. It is barred from inspecting application code or entering the production-code lifecycle, so no engineering skill loads and nothing gets built under the guise of setup. |
| Specify | "New project/feature/change?" | `spec-driven-development`; `interview-me` or `idea-refine` when intent is unclear; `constraint-driven-development` when no quality bar is written down; `documentation-and-adrs`, `api-and-interface-design`, and `browser-testing-with-devtools` for decisions, contracts, and observed behavior | `docs/specs/SPEC-{slug}.md`, with the task's requirements block preserved byte-for-byte at the end |
| Plan | "Have a spec, need tasks?" | `planning-and-task-breakdown` | `docs/plans/PLAN-{slug}.md`: smallest dependency-ordered tickets, each stating scope, acceptance criteria, tests, dependencies, and observable completion, with every acceptance test traced to a ticket |
| Implement | "Implementing code?" and "Writing/running tests?" | `incremental-implementation` and `test-driven-development` as the spine; `frontend-ui-engineering`, `api-and-interface-design`, `source-driven-development`, `context-engineering`, and `doubt-driven-development` as the ticket demands; `debugging-and-error-recovery` when something breaks | one complete vertical slice per ticket, an observed failing test before production code, and focused commits |
| Review (inside `implement`) | "Reviewing code?" | `code-review-and-quality`, plus `code-simplification`, `security-and-hardening`, and `performance-optimization` on its sub-branches | five-axis findings on the complete ticket diff, with every blocking finding resolved |
| Finalize | "Committing/branching?" | `git-workflow-and-versioning` | focused commits on the repository's protected path, with no bypassed checks |
| Verify | the repository's configured deployment path, not a skill | `ci-cd-and-automation` and runtime-verification skills where selected and not excluded | exact revision, build artifact, deployment result, and proportionate live read-back |

This is the typical route, not a fixed pipeline: the router decides per request, and not every task
needs every skill — a bug fix may route only to debugging, testing, and review. The
[delivery report](examples/sort-in-console-save-load-delivery-report.md) records the twelve skills
one real delivery actually selected and how each governed the work.

The last two rows compose into the path every change exits through:

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/diagrams/PUSH-AND-MERGE-DIAGRAM-dark.png">
  <img alt="Push and Merge invokes using-agent-skills, which routes to code-review-and-quality, which routes onward to git-workflow-and-versioning and invokes the five review axes: correctness, readability, architecture, security, performance." src="docs/diagrams/PUSH-AND-MERGE-DIAGRAM-light.png">
</picture>

Review is not a step the agent can decide to skip on its way to a commit: publication is routed,
the router reaches `git-workflow-and-versioning` only through `code-review-and-quality`, and that
skill invokes all five axes. Source:
[`docs/diagrams/pull-request-flow-diagram.md`](docs/diagrams/pull-request-flow-diagram.md).

### Why the router, and not a fixed list of skills

Router-only invocation was a deliberate revision, not the original design. The workflow documents
first hard-coded an exact skill at every lifecycle gate; a later pass removed those calls so that
`$agent-skills:using-agent-skills` is the only `agent-skills` invocation appearing in an active
workflow document, with each gate re-routed in context instead. Hard-coded calls pin the workflow to one
snapshot of one skill catalog — they break when a skill is renamed, split, or excluded by policy,
and they cannot pick up a skill added later. Routing in context survives all four.

That change is on the record. Earlier iterations of this repository kept an append-only per-turn
audit — request, skills and hooks in execution order, delivery, verification counts, and explicitly
recorded failures and discarded attempts. The format is archived at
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
before merge. [`docs/five-axis-review.md`](docs/five-axis-review.md) defines the axes, the evidence
to inspect for each, and the severity ladder.

## Merge is not shipment

The lifecycle keeps merge, build, deploy, and runtime proof as separate facts. A change is done
when the exact merged revision has been built, deployed, and read back from the running system —
not when the PR turns green. Reports never describe a merge as a deployment or a shipment.

## Bug tracking

Atlassian Jira is the only currently supported bug tracker. Task metadata, planning inventory,
ticket synchronization, workflow transitions, and completion read-back all use Jira contracts.
GitHub Issues, Linear, and other trackers are not currently supported.

### Tickets are enriched with the evidence

Evidence that only lives in the repository is invisible to the people who track the work. When a
ticket reaches its terminal state, `implement` posts one comment to it: the outcome, the five-axis
review result, the verification evidence, and links to the pull request, merge revision, and check
run. A reader who never opens the repository still sees what was built and what proved it.

The projection runs one way. The plan's Ticket Inventory remains the sole resume state, and no
workflow decision is ever derived from a comment — which is a trust boundary before it is a
question of cost. A comment thread is a surface anyone with Jira access can write to, and
`implement` holds commit and protected-merge authority; reading that thread back as state would
point an authority-bearing phase at untrusted input. Comments summarize and link rather than
pasting diffs or logs, a failed comment is reported rather than reversing a verified merge, and
nothing re-reads a growing thread on resume. See
[`skills/adlc-task/references/tickets.md`](skills/adlc-task/references/tickets.md).

## See it in practice

- [`examples/code-modification-2026-08-25.md`](examples/code-modification-2026-08-25.md) — a
  production change routed through skills, protected checks, exact-revision build, OIDC deploy, and
  live artifact read-back, including the stale validation cap that review caught.
- [`examples/sort-in-console-save-load-delivery-report.md`](examples/sort-in-console-save-load-delivery-report.md)
  — an end-to-end delivery report with specification, incremental slices, TDD, desktop and mobile
  browser coverage, five-axis review, protected merge, and deployment evidence.
- [`comparison/codex/`](comparison/codex/) — paired ticket, specification, and plan artifacts for
  the same scenario with and without the lifecycle, for judging the difference directly.
- [`docs/agent-skills-evals.md`](docs/agent-skills-evals.md) — how skills themselves are evaluated:
  structural validity, routing accuracy, and whether an agent actually follows a selected skill.
- `agentic-development-lifecycle-fluency.pptx` — the fluency briefing this workflow came from
  (stored via Git LFS; run `git lfs pull` to fetch it).

## Get started

See the [skills guide](skills/README.md) for installation, dependency validation, lifecycle
examples, and source-validation commands.
