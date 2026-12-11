# Changelog

## 2026-12-12
- Lesson 10: give every test run a memory ceiling. `scripts/mem-cap.sh` (new), a `test` lock in `scripts/heavy.sh`,
  "Tests" lines in `CLAUDE.md.example` and `skills/safe-build/`. From 5 Dec: parallel test runs (28 vitest workers)
  ran the machine out of memory twice and killed the desktop app.
- Lesson 11: pace an agent that uses your accounts, and stop at the first check. `scripts/pace-gate.py` (new),
  "Outside services" lines in `CLAUDE.md.example`. From 7 Dec: 15 replies at one a minute, then a security check.
- `measurements/2026-12-12.md`: the first weekly snapshot.

## 2026-12-10
- Lesson 7: `skills/disk-cleanup/`, a skill that frees disk space safely (measure, clear rebuildable caches,
  ask before the rest, measure again). Today's run: 31 GB free to 81 GB.

## 2026-12-08
- Lesson 9: back up the agent's brain every night. `scripts/backup-text.py`, `scripts/restore-text.sh`,
  `configs/backup-paths.example.txt`, `configs/systemd/agent-backup.{service,timer}`, `skills/nightly-backup/`.

## 2026-12-07
- First version: lessons 0 to 8.
