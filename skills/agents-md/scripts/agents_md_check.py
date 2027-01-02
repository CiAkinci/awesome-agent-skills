#!/usr/bin/env python3
"""Check agent instruction files (AGENTS.md, CLAUDE.md, GEMINI.md, ...) against the repo.

Finds instructions that have gone stale: paths that no longer exist, package
scripts and make targets that were renamed, and copies that drifted apart.

Usage: agents_md_check.py [REPO] [--json]
Exit codes: 0 clean, 1 problems found, 2 usage error. Read-only.
"""
import argparse
import difflib
import json
import re
import sys
from pathlib import Path

CANDIDATES = ["AGENTS.md", "CLAUDE.md", "GEMINI.md", ".github/copilot-instructions.md", ".cursorrules", ".windsurfrules"]
SKIP = {".git", "node_modules", "vendor", "dist", "build", ".venv", "venv", "target", ".next"}
CODE = re.compile(r"`([^`\n]+)`")
FENCE = re.compile(r"```[^\n]*\n(.*?)```", re.S)
PATHISH = re.compile(r"^\.?/?[\w@.-]+(?:/[\w@.\[\]-]+)+/?$|^[\w-]+\.(?:md|json|toml|ya?ml|py|ts|tsx|js|jsx|go|rs|rb|sh|sql|lock)$")
NPM_RUN = re.compile(r"\b(?:npm|pnpm|yarn|bun) run (?:-\S+ )*([\w:./@-]+)")
MAKE = re.compile(r"(?:^|[\s;&`])make ([a-zA-Z][\w.-]*)", re.M)
IMPORT = re.compile(r"^@([\w./-]+)\s*$", re.M)


def package_scripts(repo):
    scripts, found = set(), False
    for pkg in repo.rglob("package.json"):
        if SKIP & set(pkg.relative_to(repo).parts):
            continue
        try:
            scripts |= set(json.loads(pkg.read_text(encoding="utf-8")).get("scripts", {}))
            found = True
        except (ValueError, OSError):
            continue
    return scripts, found


def make_targets(repo):
    for name in ("Makefile", "makefile", "GNUmakefile"):
        f = repo / name
        if f.is_file():
            text = f.read_text(encoding="utf-8", errors="replace")
            if re.search(r"^-?include\s", text, re.M):
                break  # the target may live in an included file, so nothing can be called missing
            return {t for left in re.findall(r"^([^\s#:=][^#:=\n]*?)\s*::?(?!=)", text, re.M) for t in left.split()}, True
    return set(), False


def line_of(text, needle):
    pos = text.find(needle)
    return text.count("\n", 0, pos) + 1 if pos >= 0 else 0


def check_file(repo, path, scripts, targets):
    text = path.read_text(encoding="utf-8", errors="replace")
    problems = []
    code = "\n".join(FENCE.findall(text)) + "\n" + "\n".join(CODE.findall(FENCE.sub("", text)))
    for token in sorted(set(t.strip() for t in CODE.findall(FENCE.sub("", text)))):
        if not PATHISH.match(token) or "*" in token or token.startswith(("http", "@")):
            continue
        rel = token[2:] if token.startswith("./") else token.lstrip("/")
        if (repo / rel).exists() or (path.parent / rel).exists():
            continue
        first = rel.split("/")[0]
        # Build output, samples and paths on the machine itself are not part of the repo.
        if first in SKIP or rel.startswith("path/to/") or (token.startswith("/") and not (repo / first).exists()):
            continue
        # Only report slash tokens whose first segment is a real folder: `and/or` is not a path.
        if "/" in rel and not (repo / first).exists() and "." not in rel.rsplit("/", 1)[-1]:
            continue
        if "/" not in rel and any(True for _ in find_named(repo, rel)):
            continue
        problems.append((line_of(text, "`" + token), "path does not exist: %s" % token))
    if scripts[1]:
        for s in sorted(set(NPM_RUN.findall(code)) - scripts[0]):
            if "/" in s or re.search(r"\.[cm]?[jt]sx?$", s):
                continue  # bun and yarn also run files
            problems.append((line_of(text, "run " + s) or line_of(text, s), "no such package script: %s" % s))
    if targets[1]:
        for t in sorted(set(MAKE.findall(code)) - targets[0]):
            problems.append((line_of(text, "make " + t), "no such make target: %s" % t))
    for imp in IMPORT.findall(text):
        if not (path.parent / imp).exists():
            problems.append((line_of(text, "@" + imp), "imported file does not exist: %s" % imp))
    n = len(text.splitlines())
    if n > 200:
        problems.append((n, "%d lines long; every session pays for this file, aim for under 200" % n))
    return text, sorted(problems)


def find_named(repo, name):
    for p in repo.rglob(name):
        if not SKIP & set(p.relative_to(repo).parts):
            yield p


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("repo", nargs="?", default=".")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()
    repo = Path(args.repo).resolve()
    if not repo.is_dir():
        ap.error("not a folder: %s" % repo)
    files = [repo / c for c in CANDIDATES if (repo / c).is_file()]
    if not files:
        print("No agent instruction files found. Create AGENTS.md first.")
        return 1
    scripts, targets = package_scripts(repo), make_targets(repo)
    report, texts = {}, {}
    for f in files:
        rel = f.relative_to(repo).as_posix()
        texts[rel], problems = check_file(repo, f, scripts, targets)
        report[rel] = [{"line": l, "problem": p} for l, p in problems]
    drift, names = [], list(texts)
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            if (repo / a).resolve() == (repo / b).resolve() or min(len(texts[a]), len(texts[b])) < 200:
                continue
            ratio = difflib.SequenceMatcher(None, texts[a].splitlines(), texts[b].splitlines()).ratio()
            if 0.3 <= ratio < 1:
                drift.append({"files": [a, b], "similarity": round(ratio, 2)})
    if args.json:
        print(json.dumps({"files": report, "drift": drift}, indent=2))
    else:
        for name, problems in report.items():
            print("%s  %s" % (name, "ok" if not problems else "%d problem(s)" % len(problems)))
            for p in problems:
                print("  line %-4d %s" % (p["line"], p["problem"]))
        for d in drift:
            print("drift: %s and %s are %d%% the same; keep one and point the other at it"
                  % (d["files"][0], d["files"][1], round(d["similarity"] * 100)))
    return 1 if drift or any(report.values()) else 0


if __name__ == "__main__":
    sys.exit(main())
