#!/usr/bin/env sh
#
# Turn Watcher
#
# Codex prompt:
# Poll a Markdown file in the current working directory every 5 seconds and
# print a visible snapshot of its last 50 lines in this same session until stopped.
#
# Usage:
#   `sh TURN-WATCHER.md FILE`
#
# Example:
#   `sh TURN-WATCHER.md TURN-AUDIT-001.md`
#
# The FILE argument is read relative to the directory where you run the
# command, not from `~/dev/adlc`.

file="${1:?usage: sh TURN-WATCHER.md FILE}"
last_mtime=""
startup_pending=true
CDPATH=
export CDPATH

case "$file" in
  *.md) ;;
  *)
    echo "TURN-WATCHER only watches Markdown files (*.md)" >&2
    exit 2
    ;;
esac

absolute_file=$(cd "$(dirname "$file")" && pwd -P)/$(basename "$file") || exit 1

while true; do
  if [ ! -e "$file" ]; then
    if [ "$startup_pending" = true ]; then
      printf '\n=== TURN-WATCHER startup: waiting for file ===\n'
      printf '%s\n\n' "$absolute_file"
      startup_pending=false
    fi
    sleep 5
    continue
  fi

  current_mtime=$(stat -f %m "$file") || exit 1
  snapshot_status=unchanged
  if [ "$startup_pending" = true ]; then
    snapshot_status=startup
    startup_pending=false
    last_mtime="$current_mtime"
  elif [ "$current_mtime" != "$last_mtime" ]; then
    snapshot_status=changed
    last_mtime="$current_mtime"
  fi
  printf '\n=== TURN-WATCHER snapshot: %s ===\n' "$snapshot_status"
  printf '%s\n\n' "$absolute_file"
  tail -n 50 "$file" || exit 1

  sleep 5
done
