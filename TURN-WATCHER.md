#!/usr/bin/env sh
#
# Turn Watcher
#
# Codex prompt:
# Poll a Markdown file in the current working directory every 5 seconds and
# post its most recent changes in this same session until stopped.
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
CDPATH=
export CDPATH

case "$file" in
  *.md) ;;
  *)
    echo "TURN-WATCHER only watches Markdown files (*.md)" >&2
    exit 2
    ;;
esac

while true; do
  if [ ! -e "$file" ]; then
    sleep 5
    continue
  fi

  current_mtime=$(stat -f %m "$file") || exit 1
  if [ "$current_mtime" != "$last_mtime" ]; then
    absolute_file=$(cd "$(dirname "$file")" && pwd -P)/$(basename "$file") || exit 1
    clear
    printf '%s\n\n' "$absolute_file"
    tail -n 60 "$file" || exit 1
    last_mtime="$current_mtime"
  fi

  sleep 5
done
