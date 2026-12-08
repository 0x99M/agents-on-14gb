---
name: nightly-backup
description: Set up or check the nightly backup of the agent's text files (skills, memory, settings, runbooks) to a private git repo. Use when asked to back up the agent setup, restore it on a new machine, or when the backup reports STOPPED.
---

# Nightly backup of the agent's text

Files: `scripts/backup-text.py`, `scripts/restore-text.sh`, `configs/backup-paths.example.txt`, `configs/systemd/`.

## Set up (once)
1. `mkdir -p ~/.local/share/agent-backup` and copy `backup-text.py` and `restore-text.sh` there.
2. Copy `backup-paths.example.txt` to `paths.txt` there and list the folders that hold the agent's rules and notes.
   Ask the user which folders matter. Never add folders of keys, `.env` files, browser data or session transcripts.
3. Create a PRIVATE repo (`gh repo create <you>/agent-backup --private`), clone it to
   `~/.local/share/agent-backup/repo`, and add the restore script and a RESTORE.md (what to install, then
   `./restore-text.sh --apply`, then where the keys come from: a password manager, never the repo).
4. Run `python3 -I backup-text.py` once. If it prints STOPPED, read `last-run.txt`: look at each line with the value
   masked; real credentials never go in (remove the file from the list), examples and demo data go in `allow.txt`
   as `path:line`. Run again until it pushes.
5. Copy the two systemd files to `~/.config/systemd/user/`, then
   `systemctl --user daemon-reload && systemctl --user enable --now agent-backup.timer`.
   Start the service once by hand and check `last-run.txt` says pushed (proves git can push without a terminal).

## Check
`systemctl --user list-timers agent-backup.timer` shows the next run; `last-run.txt` shows the last result.
A STOPPED run commits nothing: fix it the same day.
