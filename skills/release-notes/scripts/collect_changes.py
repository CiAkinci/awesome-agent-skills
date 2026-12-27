#!/usr/bin/env python3
"""Collect the raw material for release notes from git history.

Usage: collect_changes.py [--from TAG] [--to HEAD] [--json]

Without --from it starts at the most recent tag before --to. Groups commits,
finds breaking changes, links pull requests, and suggests the next version.
Exit codes: 0 fine, 2 usage or git error. Read-only.
"""
import argparse
import json
import re
import subprocess
import sys

TITLE = re.compile(r"^(?P<type>[a-zA-Z]+)(?:\((?P<scope>[^)]*)\))?(?P<bang>!)?:\s*(?P<text>.+)$")
GROUPS = [("breaking", "Breaking changes"), ("feat", "New"), ("fix", "Fixed"), ("perf", "Faster"),
          ("security", "Security"), ("other", "Unsorted (read these)"), ("internal", "Internal (usually leave out)")]
INTERNAL = {"chore", "ci", "build", "test", "tests", "refactor", "style", "docs", "doc"}
NOISE = re.compile(r"^(?:merge (?:branch|pull request|remote)|wip\b|fixup!|squash!|bump version|v?\d+\.\d+\.\d+$)", re.I)


def git(*args, check=True):
    r = subprocess.run(["git"] + list(args), capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode:
        if check:
            print("git %s failed: %s" % (args[0], r.stderr.strip()), file=sys.stderr)
            sys.exit(2)
        return ""
    return r.stdout


def classify(subject, body):
    m = TITLE.match(subject)
    kind, scope, text, breaking = "other", "", subject, bool(re.search(r"^BREAKING[ -]CHANGE:", body, re.M))
    if m and m.group("type").lower() in INTERNAL | {"feat", "fix", "perf", "security", "revert"}:
        t = m.group("type").lower()
        kind = "internal" if t in INTERNAL else "other" if t == "revert" else t
        scope, text, breaking = m.group("scope") or "", m.group("text"), breaking or bool(m.group("bang"))
    return ("breaking" if breaking else kind), scope, text


def bump(tag, groups):
    m = re.match(r"^(.*?)(\d+)\.(\d+)\.(\d+)$", tag or "")
    if not m:
        return None
    pre, (a, b, c) = m.group(1), map(int, m.groups()[1:])
    if groups["breaking"]:
        return "%s%d.0.0" % (pre, a + 1) if a else "%s0.%d.0" % (pre, b + 1)
    return "%s%d.%d.0" % (pre, a, b + 1) if groups["feat"] else "%s%d.%d.%d" % (pre, a, b, c + 1)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--from", dest="start", help="tag or commit to start after (default: latest tag)")
    ap.add_argument("--to", default="HEAD")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()
    git("rev-parse", "--verify", args.to + "^{commit}")
    start = args.start
    if not start:
        start = git("describe", "--tags", "--abbrev=0", args.to, check=False).strip()
        if start and git("rev-list", "-n1", start) == git("rev-list", "-n1", args.to):
            start = git("describe", "--tags", "--abbrev=0", args.to + "^", check=False).strip()
    span = "%s..%s" % (start, args.to) if start else args.to
    groups, people, skipped = {k: [] for k, _ in GROUPS}, {}, 0
    for rec in git("log", span, "--no-merges", "--format=%h%x1f%an%x1f%s%x1f%b%x1e").split("\x1e"):
        if not rec.strip():
            continue
        sha, author, subject, body = (rec.strip("\n").split("\x1f") + [""] * 3)[:4]
        if NOISE.match(subject):
            skipped += 1
            continue
        people[author] = people.get(author, 0) + 1
        kind, scope, text = classify(subject, body)
        pr = re.search(r"\(#(\d+)\)\s*$", text)
        item = {"sha": sha, "text": re.sub(r"\s*\(#\d+\)\s*$", "", text), "scope": scope, "pr": int(pr.group(1)) if pr else None,
                "issues": sorted(set(re.findall(r"(?i)\b(?:fix(?:es|ed)?|close[sd]?|resolve[sd]?) #(\d+)", body)), key=int)}
        note = re.search(r"^BREAKING[ -]CHANGE:\s*(.+?)(?:\n\n|\Z)", body, re.M | re.S)
        if note:
            item["migration"] = " ".join(note.group(1).split())
        groups[kind].append(item)
    is_release = bool(start) and not any(c in start for c in "~^")
    result = {"from": start or None, "to": args.to, "suggested_version": bump(start, groups) if is_release else None,
              "changes": groups, "contributors": people, "skipped_noise": skipped}
    if args.json:
        print(json.dumps(result, indent=2, ensure_ascii=False))
        return 0
    print("%s to %s: %d commits" % (start or "first commit", args.to, sum(map(len, groups.values()))))
    if result["suggested_version"]:
        print("suggested version: %s" % result["suggested_version"])
    for key, title in GROUPS:
        if groups[key]:
            print("\n" + title)
            for c in groups[key]:
                refs = " ".join(["#%d" % c["pr"]] if c["pr"] else [c["sha"]]) + "".join(" closes #" + i for i in c["issues"])
                print("  - %s%s  (%s)" % (c["scope"] + ": " if c["scope"] else "", c["text"], refs))
                if c.get("migration"):
                    print("      migration: " + c["migration"])
    print("\ncontributors: " + ", ".join(sorted(people, key=lambda p: -people[p])))
    return 0


if __name__ == "__main__":
    sys.exit(main())
