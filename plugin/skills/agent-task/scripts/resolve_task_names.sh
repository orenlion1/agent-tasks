#!/bin/bash
set -e

fail() {
  echo "resolve_task_names.sh: $1" >&2
  exit 2
}

require_value() {
  if [ "$#" -lt 2 ]; then
    fail "argument $1 requires a value"
  fi
  case "$2" in
    --*) fail "argument $1 requires a value" ;;
  esac
}

script_dir=$(CDPATH='' cd -- "$(dirname -- "$0")" && pwd)
helper="$script_dir/resolve_artifact_names.py"

normalize() {
  python3 "$helper" "--normalize-title=$1"
}

title=""
epic=""
repository=""
target_repository_root="$PWD"
title_set=false
epic_set=false
repository_set=false

while [ "$#" -gt 0 ]; do
  case "$1" in
    --title)
      require_value "$@"
      title=$2
      title_set=true
      shift 2
      ;;
    --epic)
      require_value "$@"
      epic=$2
      epic_set=true
      shift 2
      ;;
    --repository-root)
      require_value "$@"
      target_repository_root=$2
      shift 2
      ;;
    --repository)
      require_value "$@"
      repository=$2
      repository_set=true
      shift 2
      ;;
    *)
      fail "unrecognized argument: $1"
      ;;
  esac
done

$title_set || fail "the following argument is required: --title"
$epic_set || fail "the following argument is required: --epic"
$repository_set || fail "the following argument is required: --repository"

slug=$(normalize "$title")
epic_or_ticket_id=$(normalize "$epic") || fail "epic normalizes to an empty value"
repository=$(printf '%s' "$repository" | sed -E 's/^[[:space:]]+//; s/[[:space:]]+$//')

[ -n "$slug" ] || fail "title normalizes to an empty value"
[ -n "$epic_or_ticket_id" ] || fail "epic normalizes to an empty value"

case "$repository" in
  ""|.|..|*/*)
    fail "repository must be a non-empty basename"
    ;;
  *[!A-Za-z0-9._-]*)
    fail "repository basename must be filesystem-safe"
    ;;
esac

artifact=$(python3 "$helper" "--title=$title" --type TASK --repository-root "$target_repository_root")
task_path=$(printf '%s' "$artifact" | python3 -c 'import json,sys; print(json.load(sys.stdin)["path"])')

python3 -c 'import json,sys
identity,slug,task,repository=sys.argv[1:]
print(json.dumps({"branch":"feature/"+identity,"epic_or_ticket_id":identity,"slug":slug,"task":task,"worktree":"../"+repository+"-"+identity},separators=(",",":")))' \
  "$epic_or_ticket_id" "$slug" "$task_path" "$repository"
