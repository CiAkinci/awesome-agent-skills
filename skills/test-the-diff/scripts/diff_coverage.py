#!/usr/bin/env python3
"""List the lines you changed that no test runs.

Usage: diff_coverage.py REPORT [--base main] [--min 80] [--json]

REPORT is any of: lcov.info (Jest, Vitest, c8, gcov, cargo-llvm-cov, Flutter),
Cobertura XML (coverage.py xml, PHPUnit, .NET), coverage.py JSON, or a Go
cover profile. Compares the working tree with the merge base of --base.

Exit codes: 0 fine, 1 below --min, 2 usage error. Read-only.
"""
import argparse
import json
import re
import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path


CODE = re.compile(r"\.(py|[cm]?[jt]sx?|go|rs|rb|java|kt|swift|cc?|cpp|hpp?|cs|php|scala|dart|vue|svelte|exs?)$")
TEST = re.compile(r"(^|/)(tests?|__tests__|spec|e2e)/|[._](test|spec)\.\w+$|(^|/)(test_|conftest)[^/]*\.py$|_test\.(go|py)$")


def fail(message):
    print("error: " + message, file=sys.stderr)
    sys.exit(2)


def git(*args):
    r = subprocess.run(["git", "-c", "core.quotepath=off"] + list(args), capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode:
        fail("git %s failed: %s" % (args[0], r.stderr.strip()))
    return r.stdout


def load(path):
    """Return {file: {line: hits}} from any supported report."""
    text = path.read_text(encoding="utf-8", errors="replace")
    cov = {}
    head = text.lstrip()[:200]
    if head.startswith("mode:"):
        for l in text.splitlines()[1:]:
            m = re.match(r"(.+):(\d+)\.\d+,(\d+)\.\d+ \d+ (\d+)$", l)
            if m:
                lines = cov.setdefault(m.group(1), {})
                for n in range(int(m.group(2)), int(m.group(3)) + 1):
                    lines[n] = max(lines.get(n, 0), int(m.group(4)))
    elif head.startswith("{"):
        for name, f in json.loads(text).get("files", {}).items():
            cov[name] = {**{n: 1 for n in f.get("executed_lines", [])}, **{n: 0 for n in f.get("missing_lines", [])}}
    elif head.startswith("<"):
        for c in ET.fromstring(text).iter("class"):
            lines = cov.setdefault(c.get("filename", ""), {})
            for l in c.iter("line"):
                n = int(l.get("number"))
                lines[n] = max(lines.get(n, 0), int(l.get("hits", 0)))
    else:
        cur = None
        for l in text.splitlines():
            if l.startswith("SF:"):
                cur = cov.setdefault(l[3:].strip(), {})
            elif l.startswith("DA:") and cur is not None:
                n, hits = l[3:].split(",")[:2]
                cur[int(n)] = max(cur.get(int(n), 0), int(float(hits)))
    if not cov:
        fail("no coverage data found in %s" % path)
    return cov


def changed_lines(base):
    fork = git("merge-base", base, "HEAD").strip()
    out, cur = {}, None
    for l in git("diff", "--unified=0", "--no-color", "--no-ext-diff", "--diff-filter=d", "--src-prefix=a/", "--dst-prefix=b/", fork).splitlines():
        if l.startswith("+++ "):
            cur = l[6:].rstrip("\t") if l.startswith("+++ b/") else None
        elif l.startswith("@@") and cur:
            m = re.search(r"\+(\d+)(?:,(\d+))?", l)
            start, count = int(m.group(1)), int(m.group(2) or 1)
            out.setdefault(cur, set()).update(range(start, start + count))
    return out


def match(name, cov):
    """Reports use absolute, package or repo paths; take the longest shared suffix."""
    name_parts, best, score = name.split("/")[::-1], None, 0
    for key in cov:
        parts, n = key.replace("\\", "/").split("/")[::-1], 0
        for a, b in zip(name_parts, parts):
            if a != b:
                break
            n += 1
        if n > score and (n == len(name_parts) or n == len([p for p in parts if p not in ("", ".")])):
            best, score = key, n
    return best


def ranges(nums):
    out = []
    for n in sorted(nums):
        if out and n == out[-1][1] + 1:
            out[-1][1] = n
        else:
            out.append([n, n])
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("report", type=Path)
    ap.add_argument("--base", default="main", help="branch or commit to compare with (default: main)")
    ap.add_argument("--min", type=float, default=0, help="fail when diff coverage is below this percent")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()
    if not args.report.is_file():
        ap.error("no such report: %s (run your tests with coverage first)" % args.report)
    try:
        cov = load(args.report)
    except (ValueError, TypeError, AttributeError, ET.ParseError) as e:
        fail("cannot read %s: %s" % (args.report, e))
    root = Path(git("rev-parse", "--show-toplevel").strip())
    rows, unmeasured, hit, total = [], [], 0, 0
    for name, lines in sorted(changed_lines(args.base).items()):
        key = match(name, cov)
        if key is None:
            if CODE.search(name) and not TEST.search(name):
                unmeasured.append(name)
            continue
        code = {n for n in lines if n in cov[key]}
        missed = {n for n in code if cov[key][n] == 0}
        hit, total = hit + len(code) - len(missed), total + len(code)
        if missed:
            src = (root / name).read_text(encoding="utf-8", errors="replace").splitlines()
            rows.append({"file": name, "missed": len(missed), "ranges": [
                {"from": a, "to": b, "code": [s for s in src[a - 1:b]][:6]} for a, b in ranges(missed)]})
    # Nothing measured is only fine when no code changed. If no test loads the changed files, that is 0%.
    pct = 100.0 * hit / total if total else 0.0 if unmeasured else 100.0
    unknown = [n for n in git("-C", str(root), "ls-files", "--others", "--exclude-standard").splitlines() if CODE.search(n) and not TEST.search(n)]
    if args.json:
        print(json.dumps({"diff_coverage": round(pct, 1), "covered": hit, "measured": total, "missed": rows, "not_in_report": unmeasured, "untracked": unknown}, indent=2))
    else:
        print("diff coverage vs %s: %d of %d changed lines run by tests (%.0f%%)" % (args.base, hit, total, pct))
        for r in sorted(rows, key=lambda r: -r["missed"]):
            print("\n%s  %d line(s) never run" % (r["file"], r["missed"]))
            for g in r["ranges"]:
                for i, s in enumerate(g["code"]):
                    print("  %5d  %s" % (g["from"] + i, s))
                if g["to"] - g["from"] >= 6:
                    print("         ... to line %d" % g["to"])
        if unmeasured:
            print("\nchanged, but no test loads these files: " + ", ".join(unmeasured))
        if unknown:
            print("\nnew files git does not know yet, so they were not compared: " + ", ".join(unknown[:10]) + "\nrun git add -N on them, then run this again")
    return 1 if pct < args.min else 0


if __name__ == "__main__":
    sys.exit(main())
