#!/bin/sh
# Bundle the agent-task skill into a clone of the agent-skills eval harness and run its tiers.
#
# Usage:
#   sh skills/agent-task/evals/run-harness.sh <harness-clone>               # tiers 1, 2, and a tier-3 dry run
#   sh skills/agent-task/evals/run-harness.sh <harness-clone> --behavioral  # also the real tier-3 run (spends tokens)
#
# The harness is https://github.com/addyosmani/agent-skills. The script copies the skill into
# skills/agent-task, the case file into evals/cases, and the fixtures into evals/fixtures/agent-task.
# Because the harness injects only SKILL.md into the headless agent, each execution fixture also
# receives a generated ./skill/ copy of the references and template so the agent can follow the
# links SKILL.md makes. That copy is generated here and never tracked in this repository.
set -eu
harness="${1:?usage: run-harness.sh <harness-clone> [--behavioral]}"
mode="${2:-}"
here="$(cd "$(dirname "$0")" && pwd)"
skill="$(cd "$here/.." && pwd)"
test -f "$harness/scripts/run-evals.js" || { echo "not an agent-skills clone: $harness" >&2; exit 2; }

rm -rf "$harness/skills/agent-task" "$harness/evals/fixtures/agent-task"
mkdir -p "$harness/skills/agent-task" "$harness/evals/cases" "$harness/evals/fixtures"
cp "$skill/SKILL.md" "$harness/skills/agent-task/"
cp -R "$skill/references" "$skill/assets" "$skill/scripts" "$skill/agents" "$harness/skills/agent-task/"
cp "$here/cases/agent-task.json" "$harness/evals/cases/agent-task.json"
cp -R "$here/fixtures/agent-task" "$harness/evals/fixtures/agent-task"
for fixture in "$harness"/evals/fixtures/agent-task/*/; do
  mkdir -p "$fixture/skill"
  cp -R "$skill/references" "$skill/assets" "$fixture/skill/"
done

cd "$harness"
node scripts/validate-skills.js
node scripts/run-evals.js --min-rank1 80
node scripts/run-evals.js --behavioral agent-task --dry-run
if [ "$mode" = "--behavioral" ]; then
  node scripts/run-evals.js --behavioral agent-task
fi
