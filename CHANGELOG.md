# Changelog

## 2026-12-23
- Lesson 14: one queue for all heavy work, and a hook that enforces it. `scripts/heavy-run` (new),
  `hooks/heavy-guard.py` (new), `configs/claude-settings.hooks.json` (new) and `tests/test_heavy_guard.py` (new, 34
  cases). "Heavy work" and "Agents" lines in `CLAUDE.md.example` and `skills/safe-build/`. From 22 Dec: the kernel
  killed the desktop app for memory while several sessions ran tests, builds and Gradle at once. The per-kind locks
  of lesson 4 let them overlap, and nothing stopped a command typed without them.

## 2026-12-19
- Lesson 12: two agents on one account get one gate. `scripts/pace-gate.py` gains `take` (check and record in one
  step, under a lock) and `rest MINUTES`; "Outside services" lines in `CLAUDE.md.example`. From 13 to 18 Dec: a
  second agent on the same account waited out the first one's rest windows (93 actions, no check), and on 18 Dec got
  18 of its 25 done in four parts.
- Lesson 13: count requests, not items. `pace-gate.py take N` and `--hour-max`. From 15 Dec: 5 items at 17 uploads
  each, about 85 uploads in 70 minutes, got HTTP 429 on every upload; at most 4 uploads per item since, no 429.
- `pace-gate.py` still reads logs from the old version; `check`, `done` and `stop` work as before.
- `measurements/2026-12-19.md`: weekly snapshot. No out-of-memory kill this week outside last week's test.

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
