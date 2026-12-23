#!/usr/bin/env python3
"""Pipe test for hooks/heavy-guard.py: each command goes in as Claude Code's hook input, and the hook must
deny the heavy ones and let the rest through.  Run: python3 tests/test_heavy_guard.py"""
import json
import pathlib
import subprocess
import sys

HOOK = pathlib.Path(__file__).resolve().parent.parent / "hooks" / "heavy-guard.py"

DENY = [
    "cd /x && npm ci", "npx vitest run", "npx tsc --noEmit", "docker run --rm x", "flock /tmp/l ./gradlew :a:jvmTest",
    "php -d memory_limit=1G artisan test", "npm install", "npm run build:stg", "composer update --lock", "FOO=1 npm test",
    "bash -c 'cd a && npm run type-check'", "timeout 60 npx vitest", "docker compose -f x.yml up -d", "cargo test",
    "yarn", "pnpm exec tsc", "nice -n 5 vendor/bin/phpunit", "ls; mvn package",
]
ALLOW = [
    "ls", "docker ps", "npm run dev", "git commit -m 'run npm test'", "heavy-run npm run build",
    "heavy-run bash -c 'cd app && ./gradlew :core:test'", "scripts/heavy.sh render node render.cjs",
    "cat f | jq .", "python3 x.py", "grep -r tsc src",
    "ps -eo pid,args | grep -E 'vitest|gradle|java|node' | grep -v grep",
    "cat > f <<'EOF2'\nnpm test\nvitest\nEOF2\necho ok", "echo \"use npm install\"", "rg 'docker run'",
    "node -e 'x'", "git log --grep=vitest",
]

bad = 0
for cmd, want in [(c, True) for c in DENY] + [(c, False) for c in ALLOW]:
    out = subprocess.run([sys.executable, "-I", str(HOOK)], input=json.dumps({"tool_input": {"command": cmd}}),
                         capture_output=True, text=True)
    got = '"deny"' in out.stdout
    if got != want or out.stderr:
        bad += 1
        print("WRONG", "deny" if want else "allow", repr(cmd), out.stderr[-200:])
total = len(DENY) + len(ALLOW)
print(f"{total - bad} of {total} right")
sys.exit(1 if bad else 0)
