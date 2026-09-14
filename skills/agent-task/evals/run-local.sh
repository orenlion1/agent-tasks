#!/bin/sh
# Run every current agent-task behavioral eval locally and archive immutable evidence.
set -eu

usage() {
  echo "usage: run-local.sh [--check] [--harness PATH] [--output-root PATH]" >&2
}

fail() {
  echo "error: $*" >&2
  exit 2
}

mode=run
harness_source=
output_root=

while [ "$#" -gt 0 ]; do
  case "$1" in
    --check)
      mode=check
      shift
      ;;
    --harness)
      [ "$#" -ge 2 ] || fail "--harness requires a path"
      harness_source=$2
      shift 2
      ;;
    --output-root)
      [ "$#" -ge 2 ] || fail "--output-root requires a path"
      output_root=$2
      shift 2
      ;;
    --help|-h)
      usage
      exit 0
      ;;
    *)
      usage
      fail "unknown argument: $1"
      ;;
  esac
done

here=$(CDPATH='' cd -- "$(dirname -- "$0")" && pwd)
runner=$here/run-harness.sh
cases=$here/cases/agent-task.json
repo_root=$(git -C "$here" rev-parse --show-toplevel 2>/dev/null) ||
  fail "run this script from a git checkout of agent-tasks"

[ -f "$runner" ] || fail "missing harness helper: $runner"
[ -f "$cases" ] || fail "missing eval cases: $cases"

[ -n "$output_root" ] || fail "--output-root is required; choose where immutable eval evidence should be written"
[ -d "$output_root" ] || fail "output root is not an existing directory: $output_root"
[ -w "$output_root" ] || fail "output root is not writable: $output_root"
output_root=$(CDPATH='' cd -- "$output_root" && pwd)

for command in git node python3 claude; do
  command -v "$command" >/dev/null 2>&1 || fail "missing required command: $command"
done

auth_json=$(claude auth status --json 2>/dev/null) ||
  fail "Claude authentication check failed; run: claude auth login"
if ! printf '%s' "$auth_json" | python3 -c \
  'import json, sys; raise SystemExit(0 if json.load(sys.stdin).get("loggedIn") is True else 1)'
then
  fail "Claude is not logged in; run: claude auth login"
fi
unset auth_json

if [ -n "$harness_source" ]; then
  [ -d "$harness_source" ] || fail "harness path is not a directory: $harness_source"
  git -C "$harness_source" rev-parse --is-inside-work-tree >/dev/null 2>&1 ||
    fail "harness path is not a git checkout: $harness_source"
  [ -f "$harness_source/scripts/run-evals.js" ] ||
    fail "harness path has no scripts/run-evals.js: $harness_source"
  harness_source=$(CDPATH='' cd -- "$harness_source" && pwd)
else
  harness_source=https://github.com/addyosmani/agent-skills.git
  git ls-remote "$harness_source" HEAD >/dev/null 2>&1 ||
    fail "cannot reach the upstream agent-skills repository"
fi

claude_version=$(claude --version 2>/dev/null) || fail "cannot read Claude Code version"
node_version=$(node --version 2>/dev/null) || fail "cannot read Node.js version"
echo "Git checkout: ready"
echo "Node.js: $node_version"
echo "Claude Code: $claude_version"
echo "Claude authentication: ready"
echo "Harness source: $harness_source"

if [ "$mode" = check ]; then
  echo "Preflight complete; no files were written."
  exit 0
fi

echo "Behavioral eval: starting all current cases; this spends tokens."
workspace=$(mktemp -d "${TMPDIR:-/tmp}/agent-task-eval.XXXXXX") ||
  fail "could not create a temporary workspace"
cleanup() {
  case "$workspace" in
    */agent-task-eval.*) rm -rf -- "$workspace" ;;
    *) echo "warning: refused to remove unexpected temporary path: $workspace" >&2 ;;
  esac
}
trap cleanup EXIT
trap 'exit 130' INT
trap 'exit 143' HUP TERM

harness=$workspace/harness
raw_log=$workspace/run.log
git clone --quiet "$harness_source" "$harness" || fail "could not clone the harness source"
harness_revision=$(git -C "$harness" rev-parse HEAD)
repository_revision=$(git -C "$repo_root" rev-parse HEAD)

set +e
sh "$runner" "$harness" --behavioral >"$raw_log" 2>&1
run_status=$?
set -e

results=$harness/evals/results
validate_results() {
  python3 - "$cases" "$1" <<'PY'
import json
from pathlib import Path
import sys

case_file = Path(sys.argv[1])
results = Path(sys.argv[2])
try:
    ids = [case["id"] for case in json.loads(case_file.read_text(encoding="utf-8"))["evals"]]
    for eval_id in ids:
        path = results / f"agent-task.eval-{eval_id}.grading.json"
        grading = json.loads(path.read_text(encoding="utf-8"))
        summary = grading["summary"]
        if summary["failed"] != 0 or summary["passed"] != summary["total"]:
            raise ValueError(f"eval {eval_id} did not pass every expectation")
except (FileNotFoundError, KeyError, TypeError, ValueError, json.JSONDecodeError) as error:
    print(f"result validation failed: {error}", file=sys.stderr)
    raise SystemExit(1)
PY
}

if [ "$run_status" -eq 0 ]; then
  if ! validate_results "$results" >>"$raw_log" 2>&1
  then
    run_status=1
  fi
fi

run_date=$(date +%Y-%m-%d)
run_number=1
while [ "$run_number" -le 9999 ]; do
  run_dir=$output_root/$run_date-run-$run_number
  if mkdir "$run_dir" 2>/dev/null; then
    break
  fi
  run_number=$((run_number + 1))
done
[ "$run_number" -le 9999 ] || fail "could not allocate a new evidence directory"

archive_status=0
if [ -d "$results" ]; then
  for grading in "$results"/agent-task.eval-*.grading.json; do
    [ -f "$grading" ] || continue
    if ! cp "$grading" "$run_dir/"; then
      echo "evidence copy failed: $(basename "$grading")" >>"$raw_log"
      archive_status=1
    fi
  done
fi
if [ "$run_status" -eq 0 ] && [ "$archive_status" -ne 0 ]; then
  run_status=1
fi
if [ "$run_status" -eq 0 ] && ! validate_results "$run_dir" >>"$raw_log" 2>&1; then
  run_status=1
fi

if [ "$run_status" -eq 0 ]; then
  recorded_status=passed
else
  recorded_status=failed
fi

{
  echo "status: $recorded_status"
  echo "repository_revision: $repository_revision"
  echo "harness_revision: $harness_revision"
  echo "executor: $claude_version"
  echo
  cat "$raw_log"
} >"$run_dir/run.log"

echo "Evidence: $run_dir"
if [ "$run_status" -ne 0 ]; then
  echo "Behavioral eval failed; degraded evidence was preserved. Review run.log and grading files." >&2
  exit "$run_status"
fi

echo "Behavioral eval passed. Review every grading file and attach or link the evidence in the"
echo "pull request; this script does not declare its own evidence valid."
