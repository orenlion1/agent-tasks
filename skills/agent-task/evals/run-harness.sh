#!/bin/sh
# Internal compatibility entry point for deterministic harness staging and execution.
set -eu

fail() {
  echo "error: $*" >&2
  exit 2
}

here=$(CDPATH='' cd -- "$(dirname -- "$0")" && pwd -P) ||
  fail "cannot resolve the eval runner directory"
python_path=$(command -v python3 2>/dev/null) || fail "missing required command: python3"
case "$python_path" in
  /*) ;;
  *) fail "python3 must resolve to an absolute executable" ;;
esac

exec "$python_path" -I -S -E "$here/run-local.py" --internal-harness "$@"
