---
name: disk-cleanup
description: Free disk space safely. Measure first, clear only caches that rebuild themselves, ask before anything else, measure again. Use when the person says "clean some space", "the disk is full", "free up disk", or df shows the disk over 85% used.
---

# Cleaning the disk safely

The disk once fell to 19 GB free, and later to 31 GB free, mostly from Docker's build cache. Clearing caches that
rebuild themselves got most of it back both times. Nothing the person made was deleted, and nothing was guessed.

## 1. Measure

```sh
df -h /
scripts/disk-report.sh      # read only: caches, Docker, node_modules, Trash
```

`disk-report.sh` is in this repo's `scripts/`. Without it: `du -sh ~/.cache ~/.npm ~/.gradle 2>/dev/null`.

If Docker is installed, `docker system df` shows images, containers, volumes and build cache, with RECLAIMABLE.

## 2. Check nothing is using the caches right now

```sh
pgrep -af 'docker (build|compose)|buildx|npm (install|ci)|pnpm install' | grep -v pgrep
```

If a build or install is running, wait for it to finish, or ask the person. Clearing a cache under a running build
can make that build fail.

## 3. Clear what rebuilds itself (no need to ask)

The person asked for space, and these come back on their own the next time they're needed:

```sh
docker builder prune -af    # Docker's build cache: rebuilt on the next docker build
docker image prune -f       # dangling images only (<none>:<none>), not tagged ones
npm cache clean --force     # npm's download cache; leaves ~/.npm/_npx alone
```

The same rule covers other package caches (pnpm, pip, uv): clear a cache only with its own tool's clean command,
never with `rm -rf` on its folder.

## 4. Never without the person's yes

Give the size and what would be lost, then wait for the answer:

- **Docker volumes**: they can hold local database data. Deleting them can't be undone.
- **Tagged Docker images**: images built locally may take a long time to rebuild. Images pulled from a registry
  download again.
- **Running containers**, and the images they use.
- **`~/.npm/_npx`**: tools started with npx, such as MCP servers, may be running from it right now.
- **Gradle's JDKs and wrappers**: builds point at them. Gradle's caches only between projects, not mid-work.
- **The Trash**, Downloads, Videos, projects, and anything else the person made.
- Anything that needs sudo (`apt clean`, `journalctl --vacuum-size`): give the command, don't run it.

## 5. Measure again and report

```sh
df -h /
docker system df
```

Report: free space before and after, what was cleared and how big each was, what was left alone and why, and what
else could go with its size, for the person to decide.
