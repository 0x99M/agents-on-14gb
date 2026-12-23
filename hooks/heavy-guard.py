#!/usr/bin/env python3
"""PreToolUse(Bash) guard: heavy commands must go through heavy-run (scripts/heavy-run, installed on the PATH),
the machine-wide queue, so parallel Claude sessions and agents cannot overload the laptop.

Quote-aware: only words in a command position count, so `grep vitest`, `git commit -m "npm test"`
or a heredoc body never trigger it. `bash -c '...'` / `sh -c '...'` bodies are checked too."""
import json
import re
import shlex
import sys

WRAPPERS = {"sudo", "nice", "ionice", "env", "time", "nohup", "command", "exec", "stdbuf", "chrt", "taskset"}
SEPARATORS = {";", "&&", "||", "|", "&", "|&", "(", ")", "\n"}
PM = {"npm", "pnpm", "yarn", "bun"}
PM_SUB = {"ci", "i", "install", "add", "test", "t"}
PM_RUN = re.compile(r"^(test|build|typecheck|type-check|lint|check)")
DIRECT = {"phpunit", "pest", "vitest", "jest", "tsc", "vue-tsc", "gradle", "gradlew", "mvn"}
BUILDERS = {"vite", "next", "nest", "nuxt", "astro"}
# First words that already queue the command. Add your own wrapper scripts here if they call heavy-run inside.
QUEUED = {"heavy-run", "heavy.sh"}


def strip_heredocs(cmd):
    out, lines, i = [], cmd.split("\n"), 0
    while i < len(lines):
        line = lines[i]
        out.append(line)
        m = re.search(r"<<-?\s*['\"]?(\w+)['\"]?", line)
        i += 1
        if m:
            tag = m.group(1)
            while i < len(lines) and lines[i].strip() != tag:
                i += 1
            i += 1
    return "\n".join(out)


def segments(cmd):
    lex = shlex.shlex(cmd.replace("\n", " ; "), posix=True, punctuation_chars=";&|()")
    lex.whitespace_split = True
    seg = []
    for tok in lex:
        if tok in SEPARATORS or set(tok) <= set(";&|()"):
            if seg:
                yield seg
            seg = []
        else:
            seg.append(tok)
    if seg:
        yield seg


def heavy(words, depth=0):
    w = list(words)
    while w and re.match(r"^[A-Za-z_][A-Za-z0-9_]*=", w[0]):
        w.pop(0)
    while w and w[0].rsplit("/", 1)[-1] in WRAPPERS:
        w.pop(0)
        while w and (w[0].startswith("-") or w[0].isdigit()):
            w.pop(0)
    if w and w[0] == "timeout":
        w = w[1:]
        while w and (w[0].startswith("-") or re.match(r"^\d", w[0])):
            w.pop(0)
    if w and w[0].rsplit("/", 1)[-1] in ("flock", "xargs"):
        is_flock = w[0].rsplit("/", 1)[-1] == "flock"
        w = w[1:]
        while w and w[0].startswith("-"):
            w.pop(0)
        if is_flock and w:
            w.pop(0)  # the lock file
        if w and w[0] == "-c" and len(w) > 1:
            return check(w[1], depth + 1)
        return heavy(w, depth + 1) if depth < 3 else False
    if not w:
        return False
    name = w[0].rsplit("/", 1)[-1]
    args = w[1:]
    if name in QUEUED:
        return False
    if name in ("bash", "sh", "zsh") and "-c" in args and depth < 3:
        i = args.index("-c")
        if i + 1 < len(args):
            return check(args[i + 1], depth + 1)
        return False
    if name in ("npx", "bunx") or (name in ("pnpm", "yarn") and args[:1] in (["dlx"], ["exec"])):
        rest = args[1:] if name in ("pnpm", "yarn") else args
        rest = [a for a in rest if not a.startswith("-")]
        return heavy(rest, depth) if rest else False
    if name in DIRECT:
        return True
    if name == "php":
        return "artisan" in args and "test" in args[args.index("artisan") + 1:args.index("artisan") + 2]
    if name == "playwright":
        return args[:1] == ["test"]
    if name in PM:
        a = [x for x in args if not x.startswith("-")]
        if not a:
            return name in ("yarn", "bun")  # bare `yarn` installs
        if a[0] in PM_SUB:
            return True
        if a[0] == "run" and len(a) > 1 and PM_RUN.match(a[1]):
            return True
        return name == "yarn" and bool(PM_RUN.match(a[0]))
    if name in BUILDERS:
        return "build" in args[:2]
    if name == "composer":
        return bool(args) and args[0] in ("install", "update", "require")
    if name == "docker":
        a = [x for x in args if not x.startswith("-")]
        if a[:1] in (["run"], ["build"], ["buildx"]):
            return True
        if a[:1] == ["compose"]:
            return any(x in ("up", "run", "build") for x in a[1:])
        return False
    if name == "cargo":
        return args[:1] in (["build"], ["test"])
    return False


def check(cmd, depth=0):
    try:
        return any(heavy(seg, depth) for seg in segments(strip_heredocs(cmd)))
    except ValueError:  # unbalanced quotes: judge each line's first words without quoting
        return any(heavy(line.split(), depth) for line in re.split(r"[;&|\n]+", cmd))


def main():
    try:
        cmd = json.load(sys.stdin).get("tool_input", {}).get("command") or ""
    except Exception:
        return
    if cmd and check(cmd):
        reason = (
            "Blocked: this is a heavy command (test/build/typecheck/install/docker/gradle). Heavy work must "
            "run through the machine-wide queue so only one heavy job runs at a time on this laptop. Re-run it "
            f"prefixed with heavy-run, e.g.: heavy-run {cmd}   (for pipelines or cd: heavy-run bash -c "
            "'<command>'). For docker run also pass --memory and --cpus. Do not run heavy commands in parallel."
        )
        print(json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse",
                                                 "permissionDecision": "deny",
                                                 "permissionDecisionReason": reason}}))


if __name__ == "__main__":
    main()
