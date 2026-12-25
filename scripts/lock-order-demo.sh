#!/usr/bin/env bash
# Two jobs, two locks: what happens when they take them in opposite orders, and in the same order.
# Uses two temporary lock files of its own, never your real ones, and time limits, so it always ends (about 5 s).
set -uo pipefail
dir=$(mktemp -d)
trap 'rm -f "$dir/heavy" "$dir/render"; rmdir "$dir"' EXIT

# job <name> <first lock> <second lock> <seconds to wait for the second>
job() {
  (
    flock 8
    echo "  $1 has the $2 lock, wants the $3 lock"
    sleep 1
    if flock -w "$4" 9; then echo "  $1 has both locks: done"
    else echo "  $1 gave up after $4 s: the $3 lock never came free"; fi
  ) 8>"$dir/$2" 9>"$dir/$3"
}

echo "opposite orders:"
job "job A" heavy render 5 &
job "job B" render heavy 2 &
wait
echo "same order, heavy first:"
job "job A" heavy render 5 &
job "job B" heavy render 2 &
wait
