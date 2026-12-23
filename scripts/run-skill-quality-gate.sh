#!/usr/bin/env bash
# The gate is owned by the carried skill-ownership skill. This entry point evaluates this
# repository's catalog, adding the agent-task cases and fixtures kept beside that skill.
set -euo pipefail
repo_root=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
inputs=$(mktemp -d)
trap 'rm -rf "$inputs"' EXIT
mkdir "$inputs/cases" "$inputs/fixtures" "$inputs/skills"
# skills/ also holds a README, which the gate would treat as a skill.
for skill in "$repo_root"/skills/*/; do cp -R "${skill%/}" "$inputs/skills/"; done
cp "$repo_root"/skill_evals/cases/*.json "$inputs/cases/"
cp -R "$repo_root/skills/agent-task/evals/fixtures/." "$inputs/fixtures/"
# The agent-task negatives name owners in the separate agent-skills catalog, which its own runner
# stages. Here, use negatives owned by skills in this repository.
python3 - "$repo_root" "$inputs/cases/agent-task.json" <<'PY'
import json
from pathlib import Path
import sys

root = Path(sys.argv[1])
cases = json.loads((root / "skills/agent-task/evals/cases/agent-task.json").read_text(encoding="utf-8"))
cases["trigger"]["negative"] = json.loads(
    (root / "skill_evals/agent-task-negatives.json").read_text(encoding="utf-8"))
Path(sys.argv[2]).write_text(json.dumps(cases), encoding="utf-8")
PY
"$repo_root/skills/skill-ownership/scripts/run-skill-quality-gate.sh" \
  --repository "$repo_root" --skills-dir "$inputs/skills" \
  --cases-dir "$inputs/cases" --fixtures-dir "$inputs/fixtures" "$@"
