#!/usr/bin/env sh
#
# Turn Watcher
#
# Poll a file every 5 seconds and display the latest content in your terminal session.
#
# Usage:
#   sh TURN-WATCHER.md FILE

file="${1:?usage: sh TURN-WATCHER.md FILE}"

while true; do
  clear
  echo "Last checked: $(date '+%Y-%m-%d %H:%M:%S')"
  tail -n 60 "$file"
  sleep 5
done
