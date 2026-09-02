# ADLC Skills

These skills run the ADLC task lifecycle without copying workflow instructions from the root
`TASK.md`. The installed skill owns orchestration; each hydrated
`docs/tasks/TASK-{slug}.md` remains the durable task record.

The current set contains:

- [`adlc-task`](adlc-task/SKILL.md): initialize, specify, plan, ticket, implement, and verify an
  ADLC task, or run those phases continuously.

## Install in Codex

Codex discovers personal skills under `${CODEX_HOME:-$HOME/.codex}/skills`. The following commands
install every skill in this directory as a symbolic link. They do not overwrite an existing file,
directory, or link with the same name.

Run from anywhere inside this repository:

```bash
ADLC_REPO_ROOT="$(git rev-parse --show-toplevel)"
ADLC_SKILLS_SOURCE="$ADLC_REPO_ROOT/skills"
ADLC_CODEX_SKILLS_DIR="${CODEX_HOME:-$HOME/.codex}/skills"

mkdir -p "$ADLC_CODEX_SKILLS_DIR"

for ADLC_SKILL_SOURCE in "$ADLC_SKILLS_SOURCE"/*; do
  [ -f "$ADLC_SKILL_SOURCE/SKILL.md" ] || continue
  ADLC_SKILL_NAME="${ADLC_SKILL_SOURCE##*/}"
  ADLC_SKILL_TARGET="$ADLC_CODEX_SKILLS_DIR/$ADLC_SKILL_NAME"

  if [ -e "$ADLC_SKILL_TARGET" ] || [ -L "$ADLC_SKILL_TARGET" ]; then
    echo "Skipped existing skill: $ADLC_SKILL_TARGET"
    continue
  fi

  ln -s "$ADLC_SKILL_SOURCE" "$ADLC_SKILL_TARGET"
  echo "Installed skill: $ADLC_SKILL_TARGET"
done
```

The links use absolute paths. Keep the repository at the same location after installation. If a
target is skipped, inspect the installed and repository versions before deciding how to reconcile
them; the installer intentionally makes no destructive replacement.

Start a new Codex session after installation so its skill catalog is refreshed. Use `/skills` to
confirm discovery, then explicitly invoke the task skill as `$adlc-task`.

### Verify the installation

From the repository root:

```bash
ADLC_REPO_ROOT="$(git rev-parse --show-toplevel)"
ADLC_SKILLS_SOURCE="$ADLC_REPO_ROOT/skills"
ADLC_CODEX_SKILLS_DIR="${CODEX_HOME:-$HOME/.codex}/skills"

for ADLC_SKILL_SOURCE in "$ADLC_SKILLS_SOURCE"/*; do
  [ -f "$ADLC_SKILL_SOURCE/SKILL.md" ] || continue
  ADLC_SKILL_NAME="${ADLC_SKILL_SOURCE##*/}"
  ADLC_SKILL_TARGET="$ADLC_CODEX_SKILLS_DIR/$ADLC_SKILL_NAME"
  test -f "$ADLC_SKILL_TARGET/SKILL.md" || {
    echo "Missing skill: $ADLC_SKILL_NAME" >&2
    exit 1
  }
  echo "Verified skill: $ADLC_SKILL_NAME"
done
```

Successful filesystem verification proves that Codex can read the installed packages. Confirm
actual discovery in a new session with `/skills`.

## Follow the Former `TASK.md` Flow

The skill exposes the same lifecycle as named modes:

| Former task step | Skill mode | Primary outcome |
| --- | --- | --- |
| Initialize defect or enhancement | `start` | Branch, worktree, and `docs/tasks/TASK-{slug}.md` |
| Create specification | `spec` | `docs/specs/SPEC-{slug}.md` |
| Create plan and tickets | `plan` | `docs/plans/PLAN-{slug}.md` and verified Jira inventory |
| Implement plan | `implement` | Ticket-scoped implementation and verification evidence |
| Verify deployment | `verify` | Exact-revision deployment and live read-back evidence |
| Steps 2 through 5 continuously | `build-all` | Resumable execution of `spec` through `verify` |

### 1. Start a task

Provide the mandatory task fields and any known optional fields:

```text
Use $adlc-task in start mode.

Title: Scheduled Maintenance
Problem: Maintenance details are not visible to users.
Acceptance tests:
- Users can open the maintenance navigation item.
- Users can see the configured maintenance-window details.
Jira project: Example Project (DEMO)
Epic: Maintenance Window
Affected repositories: example-service
```

The skill resolves the title slug and Epic identifier independently, establishes the task checkout,
and writes the data-only task artifact. It does not append workflow instructions to that artifact.

### 2. Create the specification

```text
Use $adlc-task in spec mode for docs/tasks/TASK-scheduled-maintenance.md.
```

### 3. Create the plan and Jira inventory

```text
Use $adlc-task in plan mode for docs/tasks/TASK-scheduled-maintenance.md.
```

Planning does not imply Jira-write authority. Add that authority explicitly when Jira issues should
be created or updated:

```text
Use $adlc-task in plan mode for docs/tasks/TASK-scheduled-maintenance.md. Create or update the Jira
Epic and child tickets, then persist verified read-back evidence in the plan.
```

### 4. Implement the plan

```text
Use $adlc-task in implement mode for docs/tasks/TASK-scheduled-maintenance.md.
```

This mode follows the repository lifecycle ticket by ticket. It does not merge or deploy unless the
current instruction grants that authority.

### 5. Verify deployment

```text
Use $adlc-task in verify mode for docs/tasks/TASK-scheduled-maintenance.md.
```

Verification distinguishes written, committed, merged, deployed, and live-verified state.

## Run the Continuous Flow

Use `build-all` after initialization to run specification through deployment verification in order:

```text
Use $adlc-task in build-all mode for docs/tasks/TASK-scheduled-maintenance.md.
```

`build-all` is resumable, but it does not independently authorize commits, Jira writes, merges, or
deployment. State the desired terminal authority in the same request:

```text
Use $adlc-task in build-all mode for docs/tasks/TASK-scheduled-maintenance.md. Commit the focused
changes, push them, raise and merge the protected PR, but do not deploy.
```

Use `ship` only when the configured release and deployment path should also run:

```text
Use $adlc-task in build-all mode for docs/tasks/TASK-scheduled-maintenance.md and ship it.
```

## Resume or Inspect a Task

Each mode inspects its expected local and remote outcome before mutation. Reissuing the same mode
resumes the first incomplete operation rather than intentionally duplicating completed work.

For a read-only summary:

```text
Use $adlc-task in status mode for docs/tasks/TASK-scheduled-maintenance.md.
```

An explicit named phase runs only that phase. For example, `spec` does not silently continue into
planning, and `implement` does not silently continue into deployment.

## Validate the Skill Source

From the repository root:

```bash
python3 ~/.codex/skills/.system/skill-creator/scripts/quick_validate.py skills/adlc-task
PYTHONDONTWRITEBYTECODE=1 python3 skills/adlc-task/tests/test_resolve_task_names.py
PYTHONDONTWRITEBYTECODE=1 python3 tests/test_jira_sync_contract.py
```

The first command requires Codex's bundled `skill-creator` skill. The remaining commands use only
Python's standard library.

## Sources

- [OpenAI Developers](https://developers.openai.com/) describes skills as a way to extend Codex.
- The installed Codex `skill-creator` guidance defines `${CODEX_HOME:-$HOME/.codex}/skills` as the
  default discoverable personal-skill location.
