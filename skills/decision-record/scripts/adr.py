#!/usr/bin/env python3
"""Create, list and check decision records (ADRs) kept as Markdown files.

Usage:
  adr.py new "Use Postgres for the job queue" [--supersedes 3]
  adr.py list
  adr.py check
Options: --dir DIR (default: docs/decisions, or an existing ADR folder)

`new` writes one file, and with --supersedes updates the old record's status.
`list` and `check` are read-only. Exit codes: 0 fine, 1 check failed, 2 usage error.
"""
import argparse
import datetime
import re
import sys
import unicodedata
from pathlib import Path

DEFAULT_DIRS = ["docs/decisions", "docs/adr", "docs/adrs", "doc/adr", "adr", "decisions"]
STATUSES = ("proposed", "accepted", "rejected", "deprecated", "superseded")
SECTIONS = ("Context", "Decision", "Options considered", "Consequences")
TEMPLATE = """# {num}. {title}

- Status: proposed
- Date: {date}
- Revisit when: TODO, the fact that would change this decision

## Context

TODO: the forces at play. What is true today that makes a decision necessary?

## Decision

TODO: "We will ..." in one or two sentences.

## Options considered

| Option | For | Against |
|---|---|---|
| TODO chosen option | | |
| TODO rejected option | | |
| Do nothing | | |

## Consequences

TODO: what gets easier, what gets harder, what we now have to maintain.
"""


def slug(title):
    s = title.lower().replace("ı", "i").replace("ß", "ss")
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")[:60].strip("-") or "decision"


def records(folder):
    out = []
    for f in sorted(folder.glob("[0-9]*.md")):
        text = f.read_text(encoding="utf-8")
        title = re.search(r"^#\s+(?:\d+[.:]\s*)?(.+)$", text, re.M)
        status = re.search(r"^[-*]?\s*(?:\*\*)?Status:?(?:\*\*)?:?\s*(.+)$", text, re.M | re.I)
        date = re.search(r"^[-*]?\s*(?:\*\*)?Date:?(?:\*\*)?:?\s*([\d-]+)", text, re.M | re.I)
        out.append({"num": int(re.match(r"\d+", f.name).group()), "file": f, "text": text,
                    "title": title.group(1).strip() if title else f.stem,
                    "status": status.group(1).strip() if status else "", "date": date.group(1) if date else ""})
    return sorted(out, key=lambda r: r["num"])


def cmd_new(folder, title, supersedes):
    recs = records(folder) if folder.is_dir() else []
    num = max([r["num"] for r in recs], default=0) + 1
    old = next((r for r in recs if r["num"] == supersedes), None)
    if supersedes is not None and not old:
        print("error: no record number %d" % supersedes, file=sys.stderr)
        return 2
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / ("%04d-%s.md" % (num, slug(title)))
    text = TEMPLATE.format(num=num, title=title, date=datetime.date.today().isoformat())
    if old:
        text = text.replace("- Status: proposed\n", "- Status: proposed\n- Supersedes: [%04d](%s)\n" % (old["num"], old["file"].name))
        line = "- Status: superseded by [%04d](%s)" % (num, path.name)
        updated, n = re.subn(r"^[-*]?\s*(?:\*\*)?Status:?(?:\*\*)?:?\s*.+$", lambda _: line, old["text"], count=1, flags=re.M | re.I)
        if not n:
            print("error: %s has no Status line to update" % old["file"], file=sys.stderr)
            return 2
        old["file"].write_text(updated, encoding="utf-8")
        print("updated %s" % old["file"])
    path.write_text(text, encoding="utf-8")
    print("created %s" % path)
    return 0


def cmd_check(recs):
    problems, seen = [], {}
    for r in recs:
        name = r["file"].name
        if r["num"] in seen:
            problems.append("%s: number %d is also used by %s" % (name, r["num"], seen[r["num"]]))
        seen[r["num"]] = name
        if not r["status"]:
            problems.append("%s: no Status line" % name)
        elif not r["status"].lower().startswith(STATUSES):
            problems.append("%s: unknown status %r" % (name, r["status"]))
        if r["status"].lower().startswith("accepted") and "TODO" in r["text"]:
            problems.append("%s: accepted but still contains TODO" % name)
        for s in SECTIONS:
            if not re.search(r"^##\s+%s" % re.escape(s), r["text"], re.M | re.I):
                problems.append("%s: missing section %r" % (name, s))
        for link in re.findall(r"\]\((\d[\w.-]*\.md)\)", r["text"]):
            if not (r["file"].parent / link).exists():
                problems.append("%s: broken link to %s" % (name, link))
    for p in problems:
        print(p)
    print("%d record(s), %d problem(s)" % (len(recs), len(problems)))
    return 1 if problems else 0


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dir", type=Path)
    sub = ap.add_subparsers(dest="cmd", required=True)
    new = sub.add_parser("new", help="create the next record")
    new.add_argument("title")
    new.add_argument("--supersedes", type=int, metavar="NUM")
    sub.add_parser("list", help="show every record and its status")
    sub.add_parser("check", help="find numbering, status and section problems")
    args = ap.parse_args()
    folder = args.dir or next((Path(d) for d in DEFAULT_DIRS if Path(d).is_dir()), Path(DEFAULT_DIRS[0]))
    if args.cmd == "new":
        return cmd_new(folder, args.title, args.supersedes)
    recs = records(folder) if folder.is_dir() else []
    if args.cmd == "check":
        return cmd_check(recs)
    for r in recs:
        print("%04d  %-10s  %-40s  %s" % (r["num"], r["date"], r["title"], re.sub(r"\[(\d+)\]\([^)]*\)", r"\1", r["status"])))
    if not recs:
        print("no records in %s" % folder)
    return 0


if __name__ == "__main__":
    sys.exit(main())
