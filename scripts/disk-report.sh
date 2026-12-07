#!/usr/bin/env bash
# Read only: what is using the disk. Deletes nothing.
set -uo pipefail
df -h / | sed 1d | awk '{print "disk: " $4 " free of " $2 " (" $5 " used)"}'
echo
size() { [ -e "$1" ] && du -sh "$1" 2>/dev/null | awk -v n="$2" '{printf "%8s  %s\n", $1, n}'; }
echo "caches you can rebuild:"
size ~/.gradle/caches      "Gradle caches (~/.gradle/caches)"
size ~/.gradle/wrapper     "Gradle wrappers (~/.gradle/wrapper)"
size ~/.npm                "npm cache (~/.npm)"
size ~/.local/share/pnpm   "pnpm store (~/.local/share/pnpm)"
size ~/.cache/pip          "pip cache (~/.cache/pip)"
size ~/.cache/ms-playwright "Playwright browsers (~/.cache/ms-playwright)"
size ~/.cache              "everything in ~/.cache"
echo
echo "things to look at before deleting:"
size ~/.android/avd        "Android emulator images (~/.android/avd)"
size ~/Android/Sdk         "Android SDK (~/Android/Sdk)"
size ~/.local/share/Trash  "Trash"
echo
echo "largest node_modules under ~ (top 5):"
find ~ -xdev -type d -name node_modules -prune -not -path '*/node_modules/*/node_modules' 2>/dev/null \
  | head -200 | xargs -r -d '\n' du -sh 2>/dev/null | sort -rh | head -5
echo
if command -v docker >/dev/null 2>&1 && docker info >/dev/null 2>&1; then
  echo "docker (the build cache is usually the safe one: docker builder prune -af):"
  docker system df
fi
command -v journalctl >/dev/null && { echo; journalctl --disk-usage 2>/dev/null; }
