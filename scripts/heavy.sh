#!/usr/bin/env bash
# One heavy job at a time. Usage:
#   heavy.sh render <command…>   waits for any other render, then runs the command
#   heavy.sh gradle <command…>   waits for any other Gradle run, runs it, then stops the Gradle daemon
#   heavy.sh test <command…>     waits for any other test suite run, then runs the command
# The locks live in $XDG_RUNTIME_DIR (or /tmp), shared by every terminal and agent on the machine.
set -euo pipefail
kind=${1:-}; shift || true
case "$kind" in render|gradle|test) ;; *) echo "usage: heavy.sh render|gradle|test <command…>" >&2; exit 2;; esac
[ $# -gt 0 ] || { echo "heavy.sh: no command given" >&2; exit 2; }
lock="${XDG_RUNTIME_DIR:-/tmp}/heavy-$kind.lock"
exec 9>"$lock"
if ! flock -n 9; then
  echo "waiting for the $kind lock…" >&2
  flock 9
fi
status=0
"$@" || status=$?
if [ "$kind" = gradle ] && [ -x ./gradlew ]; then ./gradlew --stop >/dev/null 2>&1 || true; fi
exit $status
