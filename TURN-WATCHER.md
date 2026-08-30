#!/usr/bin/env sh
#
# Turn Watcher
#
# Poll a file every 5 seconds and re-render the latest snapshot in the same format.
#
# Usage:
#   sh TURN-WATCHER.md FILE

file="${1:?usage: sh TURN-WATCHER.md FILE}"

while true; do
  clear
  echo "Following: $file"
  echo "Last checked: $(date '+%Y-%m-%d %H:%M:%S')"
  echo "Press Ctrl+C to stop."
  echo
  tail -n 60 "$file" || exit 1
  sleep 5
done
