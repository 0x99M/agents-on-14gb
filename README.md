# Running Claude Code agents on a 14 GB laptop

I build an Android app, two web apps and a daily batch of marketing videos with Claude Code agents, all on one
laptop: 8 cores, 16 GB of RAM (14 GiB usable) and a 233 GB disk, on Ubuntu. It once ran out of memory and shut down
mid-build.

These are the rules that came out of that, each from something that really happened. Every lesson has the
rule, the file to copy, and how to check it works.

> Numbers are from my machine, dated. Yours will differ: measure before and after.

## Lessons

0. [Write the rules where the agent reads them](#0-write-the-rules-where-the-agent-reads-them)
1. [Always see the machine](#1-always-see-the-machine)
2. [Never run the emulator next to a build](#2-never-run-the-emulator-next-to-a-build)
3. [Tune Gradle for a small machine](#3-tune-gradle-for-a-small-machine)
4. [One heavy job at a time, enforced by a lock](#4-one-heavy-job-at-a-time-enforced-by-a-lock)
5. [At most 3 agents building at once](#5-at-most-3-agents-building-at-once)
6. [The browser: one tab, three renderers](#6-the-browser-one-tab-three-renderers)
7. [Find what eats the disk before deleting anything](#7-find-what-eats-the-disk-before-deleting-anything)
8. [Don't poll. Trigger.](#8-dont-poll-trigger)
9. [Back up the agent's brain every night](#9-back-up-the-agents-brain-every-night)
10. [Give every test run a memory ceiling](#10-give-every-test-run-a-memory-ceiling)
11. [Pace an agent that uses your accounts, and stop at the first check](#11-pace-an-agent-that-uses-your-accounts-and-stop-at-the-first-check)
12. [Two agents on one account get one gate](#12-two-agents-on-one-account-get-one-gate)
13. [Count requests, not items](#13-count-requests-not-items)
14. [One queue for all heavy work, and a hook that enforces it](#14-one-queue-for-all-heavy-work-and-a-hook-that-enforces-it)
15. [Two locks, one order](#15-two-locks-one-order)
16. [Never load the whole log](#16-never-load-the-whole-log)

---

### 0. Write the rules where the agent reads them

**What happened:** rules I said once in chat were followed in that chat and forgotten in the next one.

**The rule:** machine limits go in `CLAUDE.md` (read at the start of every session) and in skills (read when the task
starts). Not in chat.

**The file:** [`CLAUDE.md.example`](CLAUDE.md.example): paste its block into your own `~/.claude/CLAUDE.md` or a
project's `CLAUDE.md`, and fix the numbers. [`skills/safe-build/SKILL.md`](skills/safe-build/SKILL.md) is a
build skill with the same rules.

**Check:** start a new session and ask "how many builds may run at once here?". It should answer from the file.

### 1. Always see the machine

**What happened:** before the crash, nothing on screen said memory was running out.

**The rule:** CPU, RAM and disk are on screen in every session, so you (and the agent's output) can see trouble
coming.

**The file:** [`statusline/statusline.sh`](statusline/statusline.sh), Claude Code's status line:

```json
{ "statusLine": { "type": "command", "command": "~/.claude/statusline.sh" } }
```

in `~/.claude/settings.json`, after `cp statusline/statusline.sh ~/.claude/ && chmod +x ~/.claude/statusline.sh`.

**Check:** `echo '{}' | ~/.claude/statusline.sh` prints something like `cpu 12% · ram 6.8/14.8G · disk 55G free`.

### 2. Never run the emulator next to a build

**What happened:** the Android emulator, the Gradle daemon and the Kotlin compile daemon were all running at once.
The laptop ran out of memory and shut down.

**The rule:** never start the emulator while a build runs, and never start it without asking. I test on my own
phone instead. Screenshot tests (Compose goldens) cover most of what I used the emulator for.

**The file:** the "Builds" lines of [`CLAUDE.md.example`](CLAUDE.md.example).

**Check:** `pgrep -fa 'qemu-system|emulator'` is empty while a build runs.

### 3. Tune Gradle for a small machine

**What happened:** after the crash, I capped what one build may take.

**The rule:** one JVM with a fixed heap, the Kotlin compiler inside it (not a second daemon), two workers, and a
daemon that exits when idle. Stop it when the work is done.

**The file:** [`configs/gradle.properties`](configs/gradle.properties):

```properties
kotlin.compiler.execution.strategy=in-process
org.gradle.jvmargs=-Xmx3g -XX:MaxMetaspaceSize=768m -XX:+UseParallelGC -Dfile.encoding=UTF-8
org.gradle.workers.max=2
org.gradle.daemon.idletimeout=600000
org.gradle.parallel=false
```

and finish every build with `./gradlew --stop`. Run only the tasks of the modules you touched, not the whole build.

**Check:** during a build, `ps -eo rss,cmd | grep -c '[K]otlinCompileDaemon'` is 0, and `free -h` keeps a few GB
available.

### 4. One heavy job at a time, enforced by a lock

**What happened:** with several agents working at once, nothing stopped two of them from starting a video render or a
Gradle build at the same moment. Asking them to take turns isn't enough: they can't see each other.

**The rule:** every heavy command runs under `flock` on a shared lock file, so the second one waits instead of
running alongside.

**The file:** [`scripts/heavy.sh`](scripts/heavy.sh):

```sh
scripts/heavy.sh render node render.cjs …         # waits for any other render
scripts/heavy.sh gradle ./gradlew :app:test        # waits for any other Gradle run, then stops the daemon
```

**Check:** start two at once in two terminals; the second prints `waiting for the render lock…` and starts when the
first ends.

### 5. At most 3 agents building at once

**What happened:** a batch of jobs launched as parallel agents, each running a build or a render, is the fastest way
back to lesson 2.

**The rule:** at most 3 background agents that build, render or record run at once. Start the next only when one
finishes. Text-only agents don't count. Background agents also keep the main session's context small: it gets their
summary, not their file dumps.

**The file:** the "Agents" lines of [`CLAUDE.md.example`](CLAUDE.md.example).

**Check:** `pgrep -c -f 'gradle|ffmpeg|chrome-headless'` stays low while a batch runs.

### 6. The browser: one tab, three renderers

**What happened:** the agent's Chrome left tabs open on X, YouTube Studio and the Play Console after each run, and
each kept a renderer process alive.

**The rule:** Chrome is for the agent only. It works in one tab, navigates it from site to site, and closes it when
done. Chrome starts with a cap on renderer processes.

**The file:** [`configs/google-chrome`](configs/google-chrome), a wrapper in `~/.local/bin` (put it before
`/usr/bin` in `PATH`):

```sh
exec /usr/bin/google-chrome-stable --renderer-process-limit=3 "$@"
```

Add the same flag to the `Exec=` lines of your `.desktop` launcher if you start Chrome from the dock.

**Check:** `pgrep -c -f 'chrome.*--type=renderer'` after a run. Delete the wrapper to undo.

### 7. Find what eats the disk before deleting anything

**What happened:** the disk was down to 19 GB free. Docker's build cache alone was holding about 63 GB. One command
took the disk to 82 GB free (December 2026). On 10 Dec 2026 it was down to 31 GB free again: the build cache (45 GB)
and npm's download cache (8.5 GB) took it back to 81 GB free, with nothing of mine deleted.

**The rule:** measure first, delete the biggest safe thing, then measure again. Caches you can rebuild (build cache,
package caches) go first; images, volumes and your own files only with a reason.

**The file:** [`scripts/disk-report.sh`](scripts/disk-report.sh): read only, lists the usual suspects with their
sizes. Then, for Docker:

```sh
docker system df            # what Docker holds
docker builder prune -af    # the build cache only: rebuilt on the next build
```

The skill [`skills/disk-cleanup/SKILL.md`](skills/disk-cleanup/SKILL.md) gives the agent the whole procedure:
measure, check nothing is building, clear only what rebuilds itself, ask before volumes, images or anyone's files,
measure again.

**Check:** `df -h /` before and after.

### 8. Don't poll. Trigger.

**What happened:** I had a timer check every 4 minutes whether I'd tapped something on a page. Each check was a turn
in the chat: the session filled with "nothing new", and each turn cost tokens.

**The rule:** if work waits on a person, let the person start it: a slash command or skill they run when they're
ready. Keep timers for things on a clock (a morning job), and make them rare.

**The file:** a skill the person runs with a slash command when they're ready
([Claude Code's skills docs](https://code.claude.com/docs/en/skills)). It does the whole run at once, then stops.

**Check:** a quiet day leaves no "nothing new" turns in the session.

### 9. Back up the agent's brain every night

**What happened:** I asked what I'd lose if the laptop broke today. The code was safe on GitHub. The agent's skills,
memory, settings and runbooks were not: weeks of rules it follows every day, only on this disk. Two of the files it
needs to ship apps (signing keys) were only there too.

**The rule:** every night, copy the text side of the agent (skills, memory, settings, runbooks, logs) to a private
git repo. Text only: under 1 MB a file, no images, no videos, no session transcripts. Never keys, `.env` files or
tokens, even in a private repo: the script scans each change and stops before the commit if a line looks like one.
Keys go in a password manager. A system timer runs it, not the agent's own timer, which stops when the session closes.

**The file:** [`scripts/backup-text.py`](scripts/backup-text.py) with your list of folders
([`configs/backup-paths.example.txt`](configs/backup-paths.example.txt)), the timer in
[`configs/systemd/`](configs/systemd/), [`scripts/restore-text.sh`](scripts/restore-text.sh) for a new machine, and
the skill [`skills/nightly-backup/SKILL.md`](skills/nightly-backup/SKILL.md) that sets it up. On my machine the first
run copied 3,322 files, 12.7 MB, out of 6.9 GB in the agent's folder (almost all of it transcripts).

**Check:** `systemctl --user list-timers agent-backup.timer` shows tonight's run, and
`~/.local/share/agent-backup/last-run.txt` says `pushed`. Once, clone the repo somewhere else and run
`./restore-text.sh` (a dry run) to see that everything would come back.

### 10. Give every test run a memory ceiling

**What happened:** on 5 Dec 2026 one project had about seven background agents at work, each in its own git worktree,
each running its backend tests in Docker and its frontend tests with vitest. By default vitest starts a worker for
every core but one: 7 here. At 11:49 the machine ran out of memory: four test runs were going at once, 28 vitest
workers holding about 7.7 GB, with swap full and the load near 32 on 8 cores. The kernel killed the desktop app the
agents run in, and every background agent stopped with it. They were restarted as they were, and at 14:04 it happened
again (8.6 GB in vitest workers). The rule from lesson 5 counted agents, but one agent's test run was seven processes.

That afternoon: one test suite at a time behind a lock, the Docker test container capped at 3 GB and 2 CPUs, vitest at
2 workers, at most 2 building agents. With one backend and one frontend run going, 9.3 GB stayed available. The kernel
log has no out-of-memory kill since (checked 12 Dec).

On 8 Dec, in another project that runs every heavy step in a 4 GB scope, a check over 490 built pages ran out of Node
heap (2.2 GB at its peak). Only that step failed; nothing else on the machine noticed. It kept every parsed page in
memory. A quick probe showed 1,662 MB of heap after 400 pages, and 22 MB when each page was closed once checked. With
that change the check ran in 0.5 GB, 490 pages, 0 errors. The limit stayed where it was.

**The rule:** count workers, not agents. Every test run caps its workers (2), one suite runs at a time, and each runs
under a memory ceiling with no swap, so the run is what stops, not the app. When a step hits its ceiling, find what it
holds before you raise the ceiling.

**The file:** [`scripts/mem-cap.sh`](scripts/mem-cap.sh) runs a command in a systemd scope of its own and prints its
peak; [`scripts/heavy.sh`](scripts/heavy.sh) now has a `test` lock. Together:

```sh
scripts/heavy.sh test scripts/mem-cap.sh 4G npx vitest run --maxWorkers=2 --minWorkers=1
docker run --rm --memory=3g --memory-swap=3g --cpus=2 …    # a test suite in a container
```

and the "Tests" lines of [`CLAUDE.md.example`](CLAUDE.md.example).

**Check:** `scripts/mem-cap.sh 300M python3 -c "b=bytearray(600*1024*1024)"` ends with `memory: at most 300 MB of
300M; 1 process(es) stopped for going over it` and nothing else on the machine notices. `journalctl -k | grep -c 'Out
of memory'` stays at 0 while a batch of agents runs.

### 11. Pace an agent that uses your accounts, and stop at the first check

**What happened:** an agent posts replies from my X account. On 7 Dec 2026 it sent 27 replies, each with a like,
before 10:00, the last 15 at one a minute because I had approved 20 at once. The 16th stayed in the reply box with no
error, and X sent the tab to its security verification page; the phone app showed me a human check too. The agent left
that page alone, closed the tab and stopped. The automatic runs stayed paused until the next morning; the 13 replies I
asked for later that day went out 2.5 minutes apart with no error. Since 8 Dec: one action about every 2.5 minutes,
batches of up to 25 with a 2 to 2.5 hour break, and a daily maximum (79, 82, 92 and 81 actions on 8 to 11 Dec). The
daily reviews for 8, 9 and 10 Dec record no 403 and no check.

**The rule:** to the service, the agent is you. Space actions minutes apart, not seconds, keep a daily maximum and
fixed hours, and never drain a backlog in one go. At the first sign (a check page, a 403, a limit message, text left
in the box) the agent stops everything and tells you. You clear the check yourself; the agent never touches it and
never resumes on its own.

**The file:** [`scripts/pace-gate.py`](scripts/pace-gate.py): the agent runs `check` before each action and acts only
on `GO`, runs `done` after it, and `stop "<reason>"` at the first sign. A stop stays until you delete the `STOP` file.

**Check:** right after a `done`, `check` prints `WAIT 150 s until the next slot`; after a `stop`, every `check` prints
`WAIT stopped since …` until the file is gone.

### 12. Two agents on one account get one gate

**What happened:** from 13 Dec 2026 a second agent acts on my X account: it unfollows accounts that don't follow
back, 15 a day (25 from 18 Dec), 2 to 3 minutes apart. The reply agent from lesson 11 was already there, posting in
batches with a rest of 2 to 2.5 hours between them. Each agent pacing itself is not enough: to X it is one account,
and two well-paced agents can still act seconds apart. So before every unfollow the second agent reads the first
one's files: nothing during its rest window or its pause, and at least 75 s after its last reply. From 13 to 18 Dec
it unfollowed 93 accounts with no check, no 403 and no error, and the reply agent's daily reviews for 15, 16 and 17
Dec record no 403 and no check.

The cost lands on the second agent: it only gets the gaps the first one leaves. On 14, 15 and 16 Dec a rest window
split its 15 into two runs. On 18 Dec the reply agent moved to batches of 10 with the same rests, the windows between
rests got shorter, and the 25 unfollows ran in four parts (8, 4, 2 and 4): 18 done, 7 carried over to the next day.

**The rule:** one account, one gate. Every agent that acts on the account goes through the same log, the same rest
window and the same stop, and takes its slot under a lock, so two agents never both get GO. Decide which agent comes
first, size the other one's daily number from the gaps it really gets, and let the rest carry over instead of
squeezing it in.

**The file:** [`scripts/pace-gate.py`](scripts/pace-gate.py) now has `take` (check and record in one step, under a
lock) and `rest MINUTES`. Every agent on one account uses the same `--dir`. On my machine this is still two sets of
files that each agent reads; the gate puts it in one place.

```sh
scripts/pace-gate.py --dir ~/.local/share/pace-gate/x take       # before each reply or unfollow; act only on GO
scripts/pace-gate.py --dir ~/.local/share/pace-gate/x rest 135   # after a batch: every agent on the account waits
```

**Check:** start two `take` at the same moment on one `--dir`: one prints `GO`, the other `WAIT 150 s until the next
slot`. After `rest 30`, every `take` prints `WAIT resting until …`.

### 13. Count requests, not items

**What happened:** on 15 Dec 2026 an agent was filling listing forms on a print-on-demand site, one design at a time,
for me to check and save. Each design carried 17 image files, one sized for each product. After 5 designs, about 85
uploads in about 70 minutes, the site answered every upload with HTTP 429 (Too Many Requests) and the form showed an
error on each product. The agent tried twice, a minute apart, got the same answer, discarded the form so nothing
broken could be saved, closed the tab and stopped. A try about 1 h 45 min later went through. The pace was set in
designs; the site counted uploads.

The fix was fewer requests per design, not a slower loop: the site can copy an earlier listing's settings, so a
design now needs its main file plus only the product files that really change the result, at most 4 uploads instead
of 17. On 16 Dec 9 designs went out that way with no 429.

**The rule:** count what the service counts. Before a batch, work out what one item costs in requests (uploads, page
loads, API calls) and budget those per hour, not the items. Cut the cost per item first, then pace what is left. On
a 429, stop: retrying in a loop only keeps the block going.

**The file:** [`scripts/pace-gate.py`](scripts/pace-gate.py): `take N` records N requests, and `--hour-max` caps the
requests in any 60 minutes. 40 below is my own margin under where the block came, not a published number.

```sh
scripts/pace-gate.py --dir ~/.local/share/pace-gate/shop --gap 0 --hour-max 40 take 4   # one design, 4 uploads
```

**Check:** with `--gap 0 --hour-max 40`, `take 17` prints `GO` twice, then `WAIT hour max 40: 34 in the last 60 min,
this needs 17`; a `take 4` still gets `GO`.
### 14. One queue for all heavy work, and a hook that enforces it

**What happened:** on 22 Dec 2026 at 11:13 the kernel ran out of memory and killed the Claude desktop app, with every
session in it. Several sessions and their agents were running tests, builds and Gradle at the same time. Lessons 4
and 10 were already in place, but they had two gaps. The locks were per kind (render, Gradle, test), so a test suite,
a Gradle build and a render could still all run at once. And the rules lived in `CLAUDE.md`, so a command typed
without the wrapper simply ran.

**The rule:** one queue for every heavy command, whatever its kind, and a hook that refuses heavy commands outside it.
The queue starts a job only when enough RAM is free, and runs it under hard caps for memory, swap and CPU, at low
CPU and disk priority, so an overrun kills the job and not the desktop. Only one agent that builds or tests at a
time, at most 2 agents in all.

**The files:**
- [`scripts/heavy-run`](scripts/heavy-run) is the queue. Put it on your PATH (`~/.local/bin/heavy-run`).
  - It uses one `flock` across every terminal, session and agent.
  - It waits for `HEAVY_MIN_FREE_GB` (3) of available RAM, and gives up with exit 75 after `HEAVY_WAIT_MEM_SECS` (600).
  - It runs the job in a `systemd-run --user --scope` with `MemoryMax` 4G, `MemorySwapMax` 512M and `CPUQuota` 400%,
    under `nice 10` and `ionice -c3`.
  - It sets a 2 GB Node heap and Gradle with 2 workers and no daemon.
  - A `heavy-run` inside a `heavy-run` just runs.
- [`hooks/heavy-guard.py`](hooks/heavy-guard.py) is a Claude Code `PreToolUse` hook for Bash. Copy it to
  `~/.claude/hooks/` and add [`configs/claude-settings.hooks.json`](configs/claude-settings.hooks.json) to
  `~/.claude/settings.json`.
  - It denies heavy commands not started through `heavy-run`, and tells the agent how to re-run them: test runners
    (vitest, jest, phpunit, pest, `artisan test`, `playwright test`), `tsc`, package installs and build, test, lint
    and type-check scripts, `vite`/`next` builds, composer, `docker run`/`build`/`compose up`, Gradle, Maven and
    `cargo build`/`test`.
  - It reads the command the way the shell does, so `grep vitest`, a commit message saying "npm test", `echo` text
    and heredoc bodies don't trigger it, while `bash -c '…'`, `flock …` and `xargs …` are looked inside.
- [`tests/test_heavy_guard.py`](tests/test_heavy_guard.py) checks 34 commands against the hook.
- New lines in [`CLAUDE.md.example`](CLAUDE.md.example) and [`skills/safe-build/`](skills/safe-build/SKILL.md).

```sh
heavy-run npx vitest run --maxWorkers=1
heavy-run bash -c 'cd app && ./gradlew :core:test'
HEAVY_MEM_MAX=6G heavy-run npm run build      # a bigger cap for one job
```

**Check:** `python3 tests/test_heavy_guard.py` prints `34 of 34 right`. Ask an agent to run `npm test`: the hook
blocks it and the agent re-runs it as `heavy-run npm test`. Start two `heavy-run` jobs in two terminals: the second
prints `another heavy job is running; waiting in the queue...`.

### 15. Two locks, one order

**What happened:** on 23 Dec 2026 two agents stopped each other for about 3 and a half minutes. There were two locks:
the heavy-work queue from lesson 14, set up the evening before, and the older render lock from lesson 4. A build
script was started inside the queue and took the render lock for its steps. Another agent started its render the other
way round: render lock first, then the queue. At 04:16:35 that render got the render lock while the build held the
queue. The build's next step then waited for the render lock, and the render waited for the queue. Nothing failed:
from outside it looked like a normal wait. A third job was already waiting in the queue behind them.

The render's agent checked on its job, looked at who held each lock (`fuser -v` on the lock files, `pstree -pa` on the
holder), saw the circle and at 04:20:00 stopped its own job, not the other agent's. The build went on at once. The
render then ran with the locks in the other order. The instructions had said to use both locks, but not which one
comes first.

**The rule:** if a job needs two locks, every job takes them in the same order, written down where the agents read it.
Here: the queue first, then the render lock. Don't take a lock again inside a script that already runs under it: a
second `flock` on the same file waits for the first one forever. When everything of one kind already goes through the
queue, the second lock isn't needed at all.

```sh
heavy-run flock /tmp/render.lock node render.cjs …     # right: queue first, then the render lock
flock /tmp/render.lock heavy-run node render.cjs …     # wrong: this is the one that got stuck
flock -w 600 /tmp/render.lock node render.cjs …        # with a time limit: gives up after 10 minutes, exit code 1
```

**The file:** [`scripts/lock-order-demo.sh`](scripts/lock-order-demo.sh) shows both orders with two temporary locks
and time limits, so it always ends. The order is also in the "Heavy work" lines of
[`CLAUDE.md.example`](CLAUDE.md.example).

**Check:** `scripts/lock-order-demo.sh` prints `job B gave up after 2 s` for the opposite orders and `done` twice for
the same order. For your own scripts, `grep -rnE 'flock .*heavy-run' ~/.claude/skills` lists the lines to look at.

### 16. Never load the whole log

**What happened:** on 24 Dec 2026 an agent wanted to find something said earlier in its own session. The session's
transcript was one file of 1.05 GB. Two searches that read it line by line went fine. The third was a short Python
script that began with `open(f).read().splitlines()`. Six seconds after it started, at 09:53:09, the machine was out
of memory with swap full, and the kernel killed the script. It was holding 6.9 GiB, about 7 times the size of the file.

This time the kernel picked the right process, and the desktop app still went down. The script was a child of the app,
in the app's systemd scope, and seven seconds later systemd logged that scope as `Failed with result 'oom-kill'`. The
likely reason is `OOMPolicy=stop`, which I found on the app's scopes when I looked two days later: when the kernel
kills one process in a scope for memory, systemd stops the rest. The laptop was restarted half a minute after the kill. The hook from lesson 14 didn't stop the script,
because it looks for test runners and builds, and this was about 20 lines of Python.

After the restart the agent asked the same question with `grep -n -F` and a narrow `sed` range. `grep` went through the
whole file in about a second.

**The rule:** check the size before you open a file, and never read a big one whole. Find the line numbers first, with
the output cut short, then read only those lines. Python makes it worse than the file size suggests: the text is one
string where a single emoji makes every character take 4 bytes, and `splitlines()` then makes a second copy. A script
that really needs a lot of memory goes through `heavy-run`, which gives it a scope of its own, so if it is killed the
app isn't stopped with it.

```sh
ls -lh session.jsonl                                   # how big is it?
grep -n -F 'the words' session.jsonl | cut -c1-200     # which lines? (cut: one line can be megabytes)
sed -n '1200,1260p' session.jsonl | cut -c1-2000       # only those
```

**The file:** [`scripts/log-find.py`](scripts/log-find.py) does the same in one command: it reads line by line, prints
the line number, the time and a short clip around each hit, and stops after 20. The "Big files" lines of
[`CLAUDE.md.example`](CLAUDE.md.example) hold the rule.

```sh
scripts/log-find.py "out of memory" session.jsonl
scripts/log-find.py --lines 1200-1260 session.jsonl
```

**Check:** `/usr/bin/time -v scripts/log-find.py "some words" big.jsonl` shows a small "Maximum resident set size". On
my 1.09 GB transcript it was 24 MB, in 0.7 s. To see what your desktop app would do,
`systemctl --user show '<its scope>' -p OOMPolicy` (find the scope with `systemctl --user list-units --type=scope`).

---

## Files

```
CLAUDE.md.example        the machine rules to paste into your CLAUDE.md
configs/gradle.properties
configs/google-chrome    Chrome wrapper with --renderer-process-limit=3
scripts/heavy.sh         flock wrapper: one render / one Gradle run at a time
scripts/disk-report.sh   read-only disk report
skills/safe-build/       a build skill with the same rules
statusline/statusline.sh CPU, RAM and disk in Claude Code's status line
scripts/backup-text.py   nightly text backup to a private repo, stops on anything that looks like a key
scripts/restore-text.sh  puts the backed-up files back on a new machine
configs/backup-paths.example.txt  the folders to back up
configs/systemd/         the 00:00 timer
skills/nightly-backup/   a skill that sets the backup up
skills/disk-cleanup/     a skill that frees disk space safely
scripts/mem-cap.sh       runs a command under a memory ceiling of its own, prints its peak
scripts/pace-gate.py     one gate per account: spacing, hourly and daily maxima, rest windows, a lock, a stop switch
scripts/heavy-run        one queue for all heavy work: waits for free RAM, runs under memory, swap and CPU caps
hooks/heavy-guard.py     Claude Code hook: refuses heavy commands that don't go through heavy-run
configs/claude-settings.hooks.json  the hook's entry for ~/.claude/settings.json
tests/test_heavy_guard.py  34 commands the hook must deny or allow
scripts/lock-order-demo.sh  two jobs and two locks: opposite orders get stuck, the same order doesn't
scripts/log-find.py      finds text in a huge log line by line, without loading it
measurements/            a dated snapshot of the machine each week
```

## Contributing

Have a lesson from a small machine? Open an issue with what happened, the rule, and how you checked it.

## License

MIT
