#!/usr/bin/env python3
"""Check a git repository for things you would regret making public.

Usage: preflight.py [REPO] [--history] [--json]

Looks at every tracked file for credentials, private keys, home paths and
private addresses, then at repo hygiene: tracked .env files, large files,
missing license, author emails. --history also scans every past commit, which
matters because publishing a repo publishes all of it.

Each secret is shown with its line, redacted, so nobody has to open the file to
judge it. Nothing leaves your machine.
Exit codes: 0 no blockers, 1 blockers found, 2 usage error. Read-only.
"""
import argparse
import collections
import json
import math
import re
import subprocess
import sys
from pathlib import Path

RULES = [
    ("AWS access key", r"\b(?:AKIA|ASIA)[0-9A-Z]{16}\b"),
    ("GitHub token", r"\b(?:gh[pousr]_[A-Za-z0-9]{36,}|github_pat_[A-Za-z0-9_]{60,})"),
    ("Anthropic API key", r"\bsk-ant-[A-Za-z0-9_-]{24,}"),
    ("OpenAI API key", r"\bsk-(?:proj-|svcacct-)?[A-Za-z0-9_-]{32,}"),
    ("Google API key", r"\bAIza[0-9A-Za-z_-]{35}\b"),
    ("Stripe live key", r"\b[rs]k_live_[0-9A-Za-z]{20,}"),
    ("Slack token", r"\bxox[abprs]-[0-9A-Za-z-]{20,}"),
    ("npm token", r"\bnpm_[A-Za-z0-9]{36}\b"),
    ("private key", r"-----BEGIN (?:[A-Z]+ )*PRIVATE KEY-----"),
    ("password in URL", r"\b[a-z][a-z0-9+]*://[^\s:/@'\"<>{}$]+:([^\s:/@'\"<>{}$]{6,})@[\w.-]+"),
    ("hardcoded secret", r"(?i)\b[\w-]*(?:api[_-]?key|secret(?:[_-]?(?:access[_-]?)?key(?:[_-]?base)?)?|passwd|password|auth[_-]?token|access[_-]?token)\b['\"]?\s*[:=]\s*['\"]([^'\"\s]{12,})['\"]"),
]
RULES = [(n, re.compile(p)) for n, p in RULES]
PERSONAL = [("home path", re.compile(r"(?:/Users/|/home/|C:\\Users\\)(?!(?:runner|user|username|you|me|node|app|ubuntu|name)\b)[A-Za-z0-9._-]+")),
            ("private IP", re.compile(r"\b(?:10\.\d{1,3}|192\.168|172\.(?:1[6-9]|2\d|3[01]))\.\d{1,3}\.\d{1,3}\b"))]
PLACEHOLDER = re.compile(r"(?i)example|placeholder|change[_-]?me|your[_-]|xxx|dummy|redacted|<[^>]+>|\$\{|\{\{|process\.env|os\.environ|test[_-]?(?:key|secret|token)")
BAD_NAMES = re.compile(r"(?:^|/)(?:\.env(?:\.(?!example|sample|template|dist)[\w.]+)?|id_(?:rsa|ed25519|ecdsa|dsa)|.*\.(?:pem|p12|pfx|keystore|jks)|credentials\.json|service[-_]?account.*\.json|\.netrc|\.npmrc|\.pypirc|.*\.(?:sqlite3?|dump))$", re.I)


def git(repo, *args):
    r = subprocess.run(["git", "-C", str(repo), "-c", "core.quotepath=off"] + list(args), capture_output=True)
    if r.returncode:
        print("git %s failed: %s" % (args[0], r.stderr.decode("utf-8", "replace").strip()), file=sys.stderr)
        sys.exit(2)
    return r.stdout.decode("utf-8", "replace")


def entropy(s):
    return -sum(c / len(s) * math.log2(c / len(s)) for c in collections.Counter(s).values())


def redact(s):
    # The first letters help to recognise a long key, but give away too much of a short password.
    return (s[:4] if len(s) >= 20 else "") + "*" * 12


def redact_line(line):
    """The line with every secret masked, also ones that no rule reported."""
    for _, rx in RULES:
        line = rx.sub(lambda m: m.group(0).replace(m.group(m.lastindex or 0), redact(m.group(m.lastindex or 0))), line)
    line = re.sub(r"[A-Za-z0-9+/_=-]{16,}", lambda m: redact(m.group(0)) if re.search(r"\d", m.group(0)) and re.search(r"[A-Za-z]", m.group(0)) else m.group(0), line).strip()
    start = max(0, line.find("****") - 60)
    return ("..." if start else "") + line[start:start + 100] + ("..." if len(line) > start + 100 else "")


def around(line, start, end):
    """A very long line, cut down to the hit. Half a secret at a cut would escape the masks, so it is dropped."""
    if len(line) <= 5000:
        return line
    left, right = line[max(0, start - 400):start], line[end:end + 400]
    if start > 400:
        left = re.sub(r"^[^\s'\"]*['\"]?", "", left)
    if end + 400 < len(line):
        right = re.sub(r"['\"]?[^\s'\"]*$", "", right)
    return left + line[start:end] + right


def scan_line(line):
    """(rule, redacted secret, redacted line, secret) for the first secret in the line, or None."""
    for name, rx in RULES:
        # Overlapping pieces: a minified file must not hide a key, or stall a rule.
        for at in range(0, max(1, len(line) - 300), 4700):
            for m in rx.finditer(line, at, at + 5000):
                secret = m.group(m.lastindex or 0)
                if PLACEHOLDER.search(secret) or (name in ("hardcoded secret", "OpenAI API key") and entropy(secret) < 3.2):
                    continue
                if name == "private key":
                    return name, "private key block", "", secret
                return name, redact(secret), redact_line(around(line, *m.span())), secret
    return None


def scan_tree(repo):
    blockers, warnings, tracked = [], [], git(repo, "ls-files").splitlines()
    for name in tracked:
        f = repo / name
        if BAD_NAMES.search(name):
            blockers.append({"where": name, "what": "sensitive file is tracked"})
        if f.is_symlink() or not f.is_file():
            continue
        size = f.stat().st_size
        if size > 5 * 1024 * 1024:
            warnings.append({"where": name, "what": "large file, %.1f MB, not scanned" % (size / 1048576)})
            continue
        data = f.read_bytes()
        if b"\0" in data[:8000]:
            continue
        seen = set()
        for i, line in enumerate(data.decode("utf-8", "replace").splitlines(), 1):
            hit = scan_line(line)
            if hit:
                blockers.append({"where": "%s:%d" % (name, i), "what": "%s  %s" % hit[:2], "line": hit[2]})
            for label, rx in PERSONAL:
                m = rx.search(line)
                if m and (label, m.group(0)) not in seen:
                    seen.add((label, m.group(0)))
                    warnings.append({"where": "%s:%d" % (name, i), "what": "%s  %s" % (label, m.group(0))})
    lower = {n.lower() for n in tracked}
    if not any(re.match(r"(licen[sc]e|copying)(\.|$)", n) for n in lower):
        blockers.append({"where": "(repo)", "what": "no LICENSE file: without one, nobody may legally reuse the code"})
    if not any(n.startswith("readme") for n in lower):
        warnings.append({"where": "(repo)", "what": "no README"})
    if ".gitignore" not in lower:
        warnings.append({"where": "(repo)", "what": "no .gitignore"})
    return blockers, warnings


def scan_history(repo):
    found, commit, name, seen = [], "", "", set()
    for line in git(repo, "log", "--all", "-p", "--unified=0", "--no-color", "--no-ext-diff", "--src-prefix=a/", "--dst-prefix=b/", "--format=commit %h").splitlines():
        if line.startswith("commit "):
            commit = line[7:]
        elif line.startswith("+++ b/"):
            name = line[6:].rstrip("\t")
            if BAD_NAMES.search(name) and name not in seen:
                seen.add(name)
                found.append({"where": "%s (commit %s)" % (name, commit), "what": "sensitive file in history"})
        elif line.startswith("+") and not line.startswith("+++"):
            hit = scan_line(line[1:])
            if hit and (name, hit[3]) not in seen:
                seen.add((name, hit[3]))
                found.append({"where": "%s (commit %s)" % (name, commit), "what": "%s  %s" % hit[:2], "line": hit[2]})
    return found


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("repo", nargs="?", default=".")
    ap.add_argument("--history", action="store_true", help="also scan every past commit")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()
    repo = Path(args.repo).resolve()
    if not repo.is_dir():
        ap.error("not a folder: %s" % repo)
    repo = Path(git(repo, "rev-parse", "--show-toplevel").strip())
    blockers, warnings = scan_tree(repo)
    history = scan_history(repo) if args.history else []
    if args.history and git(repo, "rev-parse", "--is-shallow-repository").strip() == "true":
        warnings.append({"where": "(repo)", "what": "shallow clone: most of the history is not here. Run git fetch --unshallow and scan again"})
    has_commits = bool(git(repo, "rev-list", "--all", "-n", "1").strip())
    emails = sorted(set(git(repo, "log", "--all", "--format=%ae").split())) if has_commits else []
    public = [e for e in emails if not e.endswith("noreply.github.com")]
    if public:
        warnings.append({"where": "(commits)", "what": "author emails become public: " + ", ".join(public[:5])})
    result = {"blockers": blockers, "history": history, "warnings": warnings}
    if args.json:
        print(json.dumps(result, indent=2))
    else:
        for title, rows in (("BLOCKERS", blockers), ("BLOCKERS IN HISTORY", history), ("CHECK THESE", warnings)):
            if rows:
                print("%s (%d)" % (title, len(rows)))
                width = min(44, max(len(r["where"]) for r in rows))
                for r in rows:
                    print("  %-*s  %s" % (width, r["where"], r["what"]))
                    if r.get("line"):
                        print("      " + r["line"])
                print()
        n = len(blockers) + len(history)
        print("NOT safe to publish: %d blocker(s)." % n if n else "No blockers found.")
        if not args.history:
            print("History was not scanned. Run again with --history before you make the repo public.")
    return 1 if blockers or history else 0


if __name__ == "__main__":
    sys.exit(main())
