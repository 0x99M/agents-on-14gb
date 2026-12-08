#!/usr/bin/env python3
"""Nightly backup of an agent's text (skills, memory, settings, notes) into a private git repo.

Copies small text files (< 1 MB, no NUL bytes) from the folders in paths.txt into ./repo,
mirroring their path under $HOME, removes copies whose source is gone, scans what changed for
secrets and pushes. Any secret-looking line stops the run before the commit (see last-run.txt).
"""
import fnmatch, glob, os, re, shutil, subprocess, sys, datetime

HOME = os.path.expanduser('~')
BASE = os.environ.get('AGENT_BACKUP_DIR', os.path.join(HOME, '.local/share/agent-backup'))
REPO = os.path.join(BASE, 'repo')
MAX = 1_000_000
TEXT_EXT = {'.md', '.txt', '.py', '.js', '.cjs', '.mjs', '.ts', '.tsx', '.json', '.jsonl', '.csv', '.tsv',
            '.html', '.css', '.sh', '.yml', '.yaml', '.toml', '.ini', '.cfg', '.service', '.timer', ''}
SKIP_DIRS = {'node_modules', '.git', '__pycache__', 'cache', '.cache', 'dist', 'build', '.next', 'venv', '.venv'}
SKIP_FILES = ['cookies.txt', '*recovery-codes*', 'cloudflare-*.txt', '.env', '.env.*', '*.env', 'keystore.properties',
              'local.properties', '*.pem', '*.key', 'id_*', '*credentials*.json', '*service-account*.json',
              'client_secret*.json', '*.jks', '*.keystore', '*.p12', 'hosts.yml', '.netrc', '*secret*']
SECRETS = [
    (r'AKIA[0-9A-Z]{16}', 'AWS key'),
    (r'\b(ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9]{30,}', 'GitHub token'),
    (r'github_pat_[A-Za-z0-9_]{40,}', 'GitHub token'),
    (r'sk-ant-[A-Za-z0-9_\-]{20,}', 'Anthropic key'),
    (r'\bsk-[A-Za-z0-9]{32,}', 'OpenAI-style key'),
    (r'AIza[0-9A-Za-z_\-]{35}', 'Google API key'),
    (r'GOCSPX-[A-Za-z0-9_\-]{20,}', 'Google OAuth secret'),
    (r'xox[baprs]-[A-Za-z0-9\-]{10,}', 'Slack token'),
    (r'\b(sk|rk)_live_[A-Za-z0-9]{20,}', 'Stripe key'),
    (r'\bpdl_(live|sdbx)_[A-Za-z0-9_]{20,}', 'payment provider key'),
    (r'-----BEGIN [A-Z ]*PRIVATE KEY-----', 'private key'),
    (r'(?i)\b(password|passwd|storePassword|keyPassword)\s*[:=]\s*["\']?[^\s"\'<>{}$]{6,}', 'password'),
    (r'(?i)\bauthorization:\s*bearer\s+[A-Za-z0-9._\-]{30,}', 'bearer token'),
]
SECRET_RE = [(re.compile(p), n) for p, n in SECRETS]


def skip_file(name):
    return any(fnmatch.fnmatch(name, p) for p in SKIP_FILES)


def is_text(path):
    try:
        if os.path.getsize(path) > MAX or os.path.islink(path):
            return False
        ext = os.path.splitext(path)[1].lower()
        if ext not in TEXT_EXT:
            return False
        with open(path, 'rb') as f:
            head = f.read(8192)
        if b'\0' in head:
            return False
        head.decode('utf-8')
        return True
    except (OSError, UnicodeDecodeError):
        return False


def sources():
    out = set()
    for line in open(os.path.join(BASE, 'paths.txt')):
        line = line.strip()
        if not line or line.startswith('#'):
            continue
        for top in glob.glob(os.path.join(HOME, line)):
            if os.path.isfile(top):
                if not skip_file(os.path.basename(top)) and is_text(top):
                    out.add(os.path.relpath(top, HOME))
                continue
            for root, dirs, files in os.walk(top):
                dirs[:] = [d for d in dirs if d not in SKIP_DIRS and not d.startswith('.git')]
                for fn in files:
                    p = os.path.join(root, fn)
                    if not skip_file(fn) and is_text(p):
                        out.add(os.path.relpath(p, HOME))
    return out


def scan(paths):
    hits = []
    for rel in paths:
        try:
            for i, line in enumerate(open(os.path.join(REPO, rel), encoding='utf-8', errors='replace'), 1):
                for rx, name in SECRET_RE:
                    if rx.search(line):
                        hits.append(f'{rel}:{i}: {name}')
        except OSError:
            pass
    return hits


def git(*a, check=True):
    return subprocess.run(['git', '-C', REPO, *a], check=check, capture_output=True, text=True)


def main():
    now = datetime.datetime.now().strftime('%Y-%m-%d %H:%M')
    log = open(os.path.join(BASE, 'last-run.txt'), 'w')
    src = sources()
    git('clean', '-fdq')  # copies left by a stopped run
    have = set(git('ls-files').stdout.split('\n')) - {''}
    keep = {'README.md', 'RESTORE.md', 'restore.sh', '.gitignore'}
    for rel in have - src - keep:
        try:
            os.remove(os.path.join(REPO, rel))
        except FileNotFoundError:
            pass
    for rel in src:
        dst = os.path.join(REPO, rel)
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        shutil.copy2(os.path.join(HOME, rel), dst)
    git('add', '-A')
    changed = [l for l in git('diff', '--cached', '--name-only', '--diff-filter=AM').stdout.split('\n') if l]
    allow = os.path.join(BASE, 'allow.txt')
    allowed = set(open(allow).read().split('\n')) if os.path.exists(allow) else set()
    hits = [h for h in scan(changed) if h.rsplit(': ', 1)[0] not in allowed]
    if hits:
        git('reset', '-q')
        log.write(f'{now} STOPPED: {len(hits)} secret-looking line(s), nothing committed or pushed.\n' + '\n'.join(hits) + '\n')
        print('STOPPED, see', os.path.join(BASE, 'last-run.txt'))
        sys.exit(2)
    if not git('diff', '--cached', '--quiet', check=False).returncode:
        log.write(f'{now} OK: no changes ({len(src)} files).\n')
        return
    git('commit', '-q', '-m', f'Backup {now} ({len(changed)} changed, {len(src)} files)')
    p = git('push', '-q', 'origin', 'HEAD', check=False)
    if p.returncode:
        log.write(f'{now} COMMITTED, PUSH FAILED (will retry next run):\n{p.stderr}\n')
        sys.exit(3)
    log.write(f'{now} OK: pushed {len(changed)} changed file(s), {len(src)} in total.\n')


if __name__ == '__main__':
    main()
