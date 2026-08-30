#!/usr/bin/env sh
#
# Turn Watcher
#
# Poll a file every 5 seconds and re-render the latest snapshot only when it changes.
#
# Usage:
#   <small>sh TURN-WATCHER.md FILE</small>
#
# Example:
#   <small>sh TURN-WATCHER.md TURN-AUDIT-003.md</small>
#
# This keeps polling in the same terminal session and refreshes the display
# whenever the watched file changes.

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
