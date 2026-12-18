#!/usr/bin/env python3
"""A gate for agents that act on an outside service with your account (posts, replies, likes, follows, uploads).

    pace-gate.py check              GO, or WAIT and why. Run it before every action; act only on GO.
    pace-gate.py done [N]           record the action you just took (N requests it made, default 1)
    pace-gate.py take [N]           check and record in one step, under a lock: GO means the slot is yours
    pace-gate.py rest MINUTES       a rest window for the account: every agent gets WAIT until it ends
    pace-gate.py stop "<reason>"    stop everything: a check page, a 403, a rate-limit message, a failed send
    pace-gate.py status             what the gate knows

Options (before the command): --gap SECONDS (default 150), --day-max N (default 80),
--hour-max N (requests in any 60 minutes, default: no limit), --hours 7-21 (local hours actions may run in),
--dir DIR (default ~/.local/share/pace-gate/default).

One account, one DIR: every agent that acts on that account uses the same DIR, so the spacing, the
maxima, the rest windows and the stop count all of them. Two agents should use `take`, not `check` + `done`:
the lock means only one of them gets GO for a slot.

A stop stays until a person deletes DIR/STOP after looking at the account themselves. The agent never
clears it and never touches the service's check page.
"""
import argparse
import datetime as dt
import fcntl
import pathlib
import sys

p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
p.add_argument("--gap", type=int, default=150, help="seconds between two actions")
p.add_argument("--day-max", type=int, default=80, help="requests per local day")
p.add_argument("--hour-max", type=int, default=0, help="requests in any 60 minutes (0: no limit)")
p.add_argument("--hours", default="7-21", help="local hours, start-end")
p.add_argument("--dir", default="~/.local/share/pace-gate/default")
p.add_argument("command", choices=["check", "done", "take", "rest", "stop", "status"])
p.add_argument("arg", nargs="?", default="")
a = p.parse_args()

d = pathlib.Path(a.dir).expanduser()
d.mkdir(parents=True, exist_ok=True)
log, stop, rest = d / "log.txt", d / "STOP", d / "REST"
lock = (d / "lock").open("w")
fcntl.flock(lock, fcntl.LOCK_EX)  # one agent at a time reads and writes the gate

now = dt.datetime.now().astimezone()
n = int(a.arg) if a.command in ("done", "take") and a.arg else 1
times = []  # (time, requests)
if log.exists():
    for line in log.read_text().splitlines():
        if line.strip():
            t, *c = line.split()
            times.append((dt.datetime.fromisoformat(t), int(c[0]) if c else 1))
today = sum(c for t, c in times if t.date() == now.date())
hour = sum(c for t, c in times if (now - t).total_seconds() < 3600)
start, end = (int(h) for h in a.hours.split("-"))


def record():
    with log.open("a") as f:
        f.write(f"{now.isoformat(timespec='seconds')} {n}\n")


def why_wait():
    if stop.exists():
        return f"stopped since {stop.read_text().strip()}"
    if rest.exists():
        until = dt.datetime.fromisoformat(rest.read_text().split()[0])
        if now < until:
            return f"resting until {until.strftime('%H:%M')}"
    if not start <= now.hour < end:
        return f"outside hours {a.hours}"
    if today + n > a.day_max:
        return f"day max {a.day_max} reached ({today} today)"
    if a.hour_max and hour + n > a.hour_max:
        return f"hour max {a.hour_max}: {hour} in the last 60 min, this needs {n}"
    if times:
        left = a.gap - (now - times[-1][0]).total_seconds()
        if left > 0:
            return f"{int(left) + 1} s until the next slot"
    return ""


if a.command == "done":
    record()
    print(f"logged: {today + n} today")
elif a.command == "rest":
    until = now + dt.timedelta(minutes=int(a.arg))
    rest.write_text(until.isoformat(timespec="seconds") + "\n")
    print(f"REST until {until.strftime('%H:%M')} for every agent on this account")
elif a.command == "stop":
    stop.write_text(f"{now.isoformat(timespec='seconds')} {a.arg or 'stopped'}\n")
    print(f"STOPPED: {a.arg or 'stopped'}. A person deletes {stop} to resume.")
elif a.command == "status":
    last = times[-1][0].isoformat(timespec="seconds") if times else "never"
    print(f"today {today}/{a.day_max}, last 60 min {hour}, last action {last}, "
          f"rest: {rest.read_text().strip() if rest.exists() else 'none'}, "
          f"stop: {stop.read_text().strip() if stop.exists() else 'none'}")
else:
    w = why_wait()
    if w:
        print(f"WAIT {w}")
        sys.exit(1)
    if a.command == "take":
        record()
    print(f"GO ({today + (n if a.command == 'take' else 0)} today of {a.day_max})")
