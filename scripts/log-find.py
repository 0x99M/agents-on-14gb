#!/usr/bin/env python3
"""Find text in a huge log (an agent's session transcript, a JSON Lines file) without loading it.

  log-find.py "out of memory" session.jsonl            line number, time and a short clip of each hit
  log-find.py "out of memory" session.jsonl --max 50   more hits (20 by default)
  log-find.py --lines 1200-1260 session.jsonl          those lines, each cut to --width characters

It reads one line at a time as bytes, so memory stays near the size of the longest line, whatever the
size of the file. Plain text, no regular expressions; upper and lower case count. Read only.
"""
import argparse
import re
import sys

STAMP = re.compile(rb'"timestamp":"([^"]{19})')


def main():
    p = argparse.ArgumentParser(description="Find text in a huge log without loading it.")
    p.add_argument("args", nargs="+", metavar="TEXT FILE", help="the text to find and the file (only the file with --lines)")
    p.add_argument("--lines", metavar="A-B", help="print lines A to B instead of searching")
    p.add_argument("--max", type=int, default=20, help="stop after this many lines printed (20; no limit with 0)")
    p.add_argument("--width", type=int, default=300, help="characters to print per line (300)")
    a = p.parse_args()
    if len(a.args) != (1 if a.lines else 2):
        p.error("give a text and a file, or --lines A-B and a file")
    first, last, text = 1, None, b""
    if a.lines:
        m = re.fullmatch(r"(\d+)-(\d+)", a.lines)
        if not m:
            p.error("--lines wants two line numbers, like 1200-1260")
        first, last = int(m[1]), int(m[2])
    else:
        text = a.args[0].encode()
        if not text:
            p.error("the text is empty")

    shown = 0
    with open(a.args[-1], "rb") as f:
        for n, line in enumerate(f, 1):
            if last and n > last:
                break
            if n < first:
                continue
            at = line.find(text)
            if at < 0:
                continue
            if a.max and shown >= a.max:
                print(f"stopped at {a.max} lines, there are more: raise --max or narrow the search", file=sys.stderr)
                break
            start = max(0, at - a.width // 3)
            clip = line[start:start + a.width].decode("utf-8", "replace").strip()
            stamp = STAMP.search(line)
            print(f"{n}  {stamp[1].decode() if stamp else '-'}  {'…' if start else ''}{clip}")
            shown += 1
    return 0 if shown else 1


if __name__ == "__main__":
    try:
        sys.exit(main())
    except BrokenPipeError:
        sys.exit(0)
