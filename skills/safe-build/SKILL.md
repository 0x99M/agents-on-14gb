---
name: safe-build
description: Build, test or render on this small machine without running it out of memory. Use before any Gradle, emulator, video render or other heavy command.
---

# Building safely on a 14 GB machine

The machine once ran out of memory and shut down with the emulator, the Gradle daemon and the Kotlin daemon
running together. Every rule here prevents that.

- **One heavy job at a time, through the queue**: `heavy-run <command>` (or `heavy-run bash -c '<pipeline>'`) for
  every test, build, type check, install, docker or Gradle command. It waits for free RAM and caps the job at 4 GB
  and 4 cores. The `heavy-guard.py` hook refuses these commands without it. Never work around it. Never two in
  parallel, never in two agents at once.
- **Targeted tasks only**: the modules you touched (`./gradlew :feature:test`), not the whole build. The full suite
  once, at the end, only when a change spans many modules.
- **Tests count too**: a test runner starts a worker per core. Cap it (`--maxWorkers=2`) and run one suite at a
  time under a memory ceiling: `heavy-run <command>`.
- **Never start the emulator**, and never alongside Gradle. Ask first if a device test is truly needed.
- **Keep gradle.properties** (in-process Kotlin compile, 3 GB heap, 2 workers, 10-minute idle timeout).
- **No Gradle daemon left behind**: `heavy-run` runs Gradle without one. Outside it, finish with `./gradlew --stop`.
  Don't kill daemons with pkill.
- Before starting, check `free -h`: if less than 3 GB is available, say so and wait instead of starting.
- One agent that builds, tests or installs at a time, at most 2 agents in all.
