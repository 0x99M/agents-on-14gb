#!/usr/bin/env python3
"""A gate for an agent that acts on an outside service with your account (posts, replies, likes, follows).

    pace-gate.py check              GO, or WAIT and why. Run it before every action; act only on GO.
    pace-gate.py done               record the action you just took
    pace-gate.py stop "<reason>"    stop everything: a check page, a 403, a rate-limit message, a failed send
    pace-gate.py status             what the gate knows

Options (before the command): --gap SECONDS (default 150), --day-max N (default 80),
--hours 7-21 (local hours actions may run in), --dir DIR (default ~/.local/share/pace-gate/default).

A stop stays until a person deletes DIR/STOP after looking at the account themselves. The agent never
clears it and never touches the service's check page.
"""
import argparse
import datetime as dt
import pathlib
import sys

p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
p.add_argument("--gap", type=int, default=150, help="seconds between two actions")
p.add_argument("--day-max", type=int, default=80, help="actions per local day")
p.add_argument("--hours", default="7-21", help="local hours, start-end")
p.add_argument("--dir", default="~/.local/share/pace-gate/default")
p.add_argument("command", choices=["check", "done", "stop", "status"])
p.add_argument("reason", nargs="?", default="")
a = p.parse_args()

d = pathlib.Path(a.dir).expanduser()
d.mkdir(parents=True, exist_ok=True)
log, stop = d / "log.txt", d / "STOP"
now = dt.datetime.now().astimezone()
times = [dt.datetime.fromisoformat(x) for x in log.read_text().split()] if log.exists() else []
today = [t for t in times if t.date() == now.date()]
start, end = (int(h) for h in a.hours.split("-"))

if a.command == "done":
    with log.open("a") as f:
        f.write(now.isoformat(timespec="seconds") + "\n")
    print(f"logged: {len(today) + 1} today")
elif a.command == "stop":
    stop.write_text(f"{now.isoformat(timespec='seconds')} {a.reason or 'stopped'}\n")
    print(f"STOPPED: {a.reason or 'stopped'}. A person deletes {stop} to resume.")
elif a.command == "status":
    last = times[-1].isoformat(timespec="seconds") if times else "never"
    print(f"today {len(today)}/{a.day_max}, last action {last}, stop: {stop.read_text().strip() if stop.exists() else 'none'}")
else:
    if stop.exists():
        print(f"WAIT stopped since {stop.read_text().strip()}")
        sys.exit(1)
    if not start <= now.hour < end:
        print(f"WAIT outside hours {a.hours}")
        sys.exit(1)
    if len(today) >= a.day_max:
        print(f"WAIT day max {a.day_max} reached")
        sys.exit(1)
    if times:
        left = a.gap - (now - times[-1]).total_seconds()
        if left > 0:
            print(f"WAIT {int(left) + 1} s until the next slot")
            sys.exit(1)
    print(f"GO ({len(today)} today of {a.day_max})")
