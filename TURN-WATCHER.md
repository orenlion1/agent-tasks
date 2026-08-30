#!/usr/bin/env sh
#
# Turn Watcher
#
# Codex prompt:
# Poll a file in the current working directory every 5 seconds and post the
# most recent changes in this same session until stopped.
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

while true; do
  if [ ! -e "$file" ]; then
    clear
    echo "Following: $file"
    echo "Last checked: $(date '+%Y-%m-%d %H:%M:%S')"
    echo "Press Ctrl+C to stop."
    echo
    echo "Waiting for file to appear..."
    sleep 5
    continue
  fi

  current_mtime=$(stat -f %m "$file") || exit 1
  if [ "$current_mtime" != "$last_mtime" ]; then
    clear
    echo "Following: $file"
    echo "Last checked: $(date '+%Y-%m-%d %H:%M:%S')"
    echo "Press Ctrl+C to stop."
    echo
    tail -n 60 "$file" || exit 1
    last_mtime="$current_mtime"
  fi

  sleep 5
done
