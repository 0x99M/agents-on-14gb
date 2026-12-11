#!/usr/bin/env bash
# Run one command under a memory ceiling of its own, then say how much it used at its highest.
#   mem-cap.sh 4G npx vitest run --maxWorkers=2
#   mem-cap.sh 3G ./gradlew :app:test
# The command runs in its own systemd scope with MemoryMax and no swap. If it outgrows the ceiling,
# the kernel stops the command, not the desktop app or the agents next to it.
# Where there is no systemd user session, the command runs as it is, with a line saying so.
set -uo pipefail

if [ "${1:-}" = --inside ]; then
  shift; max=$1; shift
  status=0
  "$@" || status=$?
  dir="/sys/fs/cgroup$(sed -n 's/^0:://p' /proc/self/cgroup)"
  if [ -r "$dir/memory.peak" ]; then
    peak=$(cat "$dir/memory.peak")
    kills=$(awk '/^oom_kill /{print $2}' "$dir/memory.events" 2>/dev/null)
    line=$(awk -v p="$peak" -v m="$max" 'BEGIN{
      if (p < 1073741824) printf "memory: at most %d MB of %s", p/1048576, m;
      else printf "memory: at most %.1f GB of %s", p/1073741824, m }')
    [ "${kills:-0}" -gt 0 ] && line="$line; $kills process(es) stopped for going over it"
    echo "  $line" >&2
  fi
  exit $status
fi

max=${1:-}; shift || true
case "$max" in [1-9]*[MG]) ;; *) echo "usage: mem-cap.sh <size, e.g. 4G or 1500M> <command…>" >&2; exit 2;; esac
[ $# -gt 0 ] || { echo "mem-cap.sh: no command given" >&2; exit 2; }

if ! systemd-run --user --scope --quiet --collect true >/dev/null 2>&1; then
  echo "  memory: no ceiling (no systemd user session to set one in)" >&2
  exec "$@"
fi
exec systemd-run --user --scope --quiet --collect \
  --property "MemoryMax=$max" --property MemorySwapMax=0 --property OOMPolicy=continue \
  -- "$0" --inside "$max" "$@"
