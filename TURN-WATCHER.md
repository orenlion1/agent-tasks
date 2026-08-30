#!/usr/bin/env sh
#
# Turn Watcher
#
# Follow a file continuously and refresh the read interval every 5 seconds.
#
# Usage:
#   sh TURN-WATCHER.md FILE

file="${1:?usage: sh TURN-WATCHER.md FILE}"

clear
echo "Following: $file"
echo "Press Ctrl+C to stop."
echo
tail -n 60 -f "$file"
