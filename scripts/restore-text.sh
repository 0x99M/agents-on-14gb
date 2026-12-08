#!/usr/bin/env bash
# Put every backed-up file back under $HOME. Run from a clone of the backup repo:
#   ./restore.sh            show what would be written
#   ./restore.sh --apply    write it (existing files are kept as <name>.before-restore)
set -euo pipefail
cd "$(dirname "$0")"
apply=${1:-}
git ls-files | grep -v -E '^(README.md|RESTORE.md|restore.sh|.gitignore)$' | while IFS= read -r f; do
  dst="$HOME/$f"
  if [ "$apply" = "--apply" ]; then
    mkdir -p "$(dirname "$dst")"
    [ -e "$dst" ] && ! cmp -s "$f" "$dst" && cp -p "$dst" "$dst.before-restore"
    cp -p "$f" "$dst"
  else
    echo "$dst"
  fi
done
[ "$apply" = "--apply" ] && echo "Restored. Next: see RESTORE.md." || echo "(dry run: add --apply to write)"
