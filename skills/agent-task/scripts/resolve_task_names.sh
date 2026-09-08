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

normalize() {
  LC_ALL=C printf '%s' "$1" \
    | tr '[:upper:]' '[:lower:]' \
    | sed -E 's/[^a-z0-9]+/-/g; s/^-+//; s/-+$//'
}

title=""
epic=""
repository=""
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
epic_or_ticket_id=$(normalize "$epic")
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

printf '{"branch":"feature/%s","epic_or_ticket_id":"%s","slug":"%s","task":"docs/tasks/TASK-%s.md","worktree":"../%s-%s"}\n' \
  "$epic_or_ticket_id" \
  "$epic_or_ticket_id" \
  "$slug" \
  "$slug" \
  "$repository" \
  "$epic_or_ticket_id"
