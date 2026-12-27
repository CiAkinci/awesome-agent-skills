#!/usr/bin/env python3
"""Print a one-screen map of a repository: languages, entry points, hubs, hotspots.

Usage: map_repo.py [REPO] [--days 180] [--top 8] [--json]
Uses `git ls-files` and `git log` when available.
Exit codes: 0 mapped, 2 usage error. Read-only.
"""
import argparse
import collections
import json
import os
import re
import subprocess
import sys
from pathlib import Path

LANG = {".py": "Python", ".ts": "TypeScript", ".tsx": "TypeScript", ".js": "JavaScript", ".jsx": "JavaScript",
        ".mjs": "JavaScript", ".cjs": "JavaScript", ".go": "Go", ".rs": "Rust", ".rb": "Ruby", ".java": "Java",
        ".kt": "Kotlin", ".swift": "Swift", ".c": "C", ".h": "C", ".cc": "C++", ".cpp": "C++", ".hpp": "C++",
        ".cs": "C#", ".php": "PHP", ".scala": "Scala", ".ex": "Elixir", ".exs": "Elixir", ".dart": "Dart",
        ".vue": "Vue", ".svelte": "Svelte", ".sql": "SQL", ".sh": "Shell", ".css": "CSS", ".scss": "CSS", ".html": "HTML"}
SKIP = {"node_modules", "vendor", "dist", "build", ".git", ".venv", "venv", "target", ".next", "coverage", "__pycache__"}
ENTRY = re.compile(r"(^|/)(main|index|app|server|cli|manage|wsgi|asgi|__main__)\.(py|ts|tsx|js|mjs|go|rs|rb|java|kt|swift|dart|php)$")
TEST = re.compile(r"(^|/)(tests?|__tests__|spec|e2e)/|(\.|_)(test|spec)\.\w+$|(^|/)test_[^/]+\.py$")
JS_IMPORT = re.compile(r"""(?:from\s+|import\s+|require\(\s*|import\(\s*)['"](\.{1,2}/[^'"]+)['"]""")
PY_IMPORT = re.compile(r"^\s*(?:from\s+([.\w]+)\s+import\s+([\w, ]+)|import\s+([\w.]+))", re.M)


def git(repo, *args):
    try:
        r = subprocess.run(["git", "-C", str(repo), "-c", "core.quotepath=off"] + list(args),
                           capture_output=True, text=True, encoding="utf-8", errors="replace")
        return r.stdout if r.returncode == 0 else ""
    except OSError:
        return ""


def list_files(repo):
    out = git(repo, "ls-files", "--cached", "--others", "--exclude-standard")
    if out:
        names = out.splitlines()
    else:
        names = []
        for root, dirs, files in os.walk(repo):
            dirs[:] = [d for d in dirs if d not in SKIP]
            names += [os.path.relpath(os.path.join(root, f), repo).replace(os.sep, "/") for f in files]
    return [n for n in names if not SKIP & set(n.split("/")) and (repo / n).is_file()]


def resolve_js(src, target, files):
    base = os.path.normpath(os.path.join(os.path.dirname(src), target)).replace(os.sep, "/")
    stem = re.sub(r"\.(js|mjs|jsx)$", "", base)
    for c in [base] + [s + e for s in (base, stem) for e in (".ts", ".tsx", ".js", ".jsx", ".mjs", ".vue", ".svelte", "/index.ts", "/index.tsx", "/index.js")]:
        if c in files:
            return c
    return None


def resolve_py(src, module, names, files):
    dots = len(module) - len(module.lstrip("."))
    parts = [p for p in module.lstrip(".").split(".") if p]
    if dots:
        base = src.split("/")[:-1]
        base = base[:len(base) - (dots - 1)] if dots > 1 else base
        roots = ["/".join(base)]
    else:
        roots = ["", "src"]
    hits = set()
    for root in roots:
        prefix = "/".join([x for x in [root] + parts if x])
        for n in names:
            c = (prefix + "/" if prefix else "") + n + ".py"
            if c in files:
                hits.add(c)
        if not hits:
            hits |= {c for c in (prefix + ".py", prefix + "/__init__.py") if c in files}
        if hits:
            break
    return hits


def build(repo, days, top):
    names = list_files(repo)
    files, lines, langs, texts = set(names), {}, collections.Counter(), {}
    for n in names:
        lang = LANG.get(os.path.splitext(n)[1].lower())
        if not lang:
            continue
        try:
            if (repo / n).stat().st_size > 1000000:
                continue
            texts[n] = (repo / n).read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        lines[n] = texts[n].count("\n") + 1
        langs[lang] += lines[n]

    folders = collections.Counter()
    for n, c in lines.items():
        folders[n.split("/")[0] + "/" if "/" in n else "(root)"] += c

    fan_in = collections.defaultdict(set)
    for n, text in texts.items():
        if TEST.search(n):
            continue
        ext = os.path.splitext(n)[1]
        if ext in (".ts", ".tsx", ".js", ".jsx", ".mjs", ".vue", ".svelte"):
            for t in JS_IMPORT.findall(text):
                hit = resolve_js(n, t, files)
                if hit and hit != n:
                    fan_in[hit].add(n)
        elif ext == ".py":
            for frm, what, imp in PY_IMPORT.findall(text):
                for hit in resolve_py(n, frm or imp, [w.split(" as ")[0].strip() for w in what.split(",") if w.strip()], files):
                    if hit != n:
                        fan_in[hit].add(n)

    churn = collections.Counter()
    for l in git(repo, "log", "--since=%d.days" % days, "--no-merges", "--name-only", "--relative", "--format=").splitlines():
        if l in lines:
            churn[l] += 1
    hot = sorted(((churn[n] * lines[n], n) for n in churn if not TEST.search(n)), reverse=True)

    commands = {}
    pkg = repo / "package.json"
    if pkg.is_file():
        try:
            commands = {"npm run " + k: v for k, v in json.loads(pkg.read_text(encoding="utf-8")).get("scripts", {}).items()}
        except ValueError:
            pass
    mk = repo / "Makefile"
    if mk.is_file():
        for t in re.findall(r"^([a-zA-Z][\w-]*)\s*:(?!=)", mk.read_text(encoding="utf-8", errors="replace"), re.M):
            commands["make " + t] = ""
    tests = [n for n in lines if TEST.search(n)]
    return {
        "repo": repo.name, "files": len(names), "code_lines": sum(lines.values()),
        "languages": langs.most_common(5), "folders": folders.most_common(top),
        "entry_points": sorted((n for n in lines if ENTRY.search(n) and not TEST.search(n)), key=lambda n: (n.count("/"), n))[:top],
        "commands": dict(list(commands.items())[:top]),
        "hubs": sorted(((len(v), k) for k, v in fan_in.items() if len(v) > 1), key=lambda x: (-x[0], x[1]))[:top],
        "hotspots": [{"file": n, "commits": churn[n], "lines": lines[n]} for _, n in hot[:top]],
        "tests": {"files": len(tests), "lines": sum(lines[n] for n in tests)}, "days": days,
    }


def show(m):
    total = m["code_lines"] or 1
    print("%s: %d files, %d lines of code" % (m["repo"], m["files"], m["code_lines"]))
    print("languages   " + ", ".join("%s %d%%" % (l, round(100 * c / total)) for l, c in m["languages"]))
    print("folders     " + ", ".join("%s %d" % (f, c) for f, c in m["folders"]))
    print("tests       %d files, %d lines" % (m["tests"]["files"], m["tests"]["lines"]))
    if m["commands"]:
        print("commands    " + ", ".join(m["commands"]))
    for title, rows in [("entry points", m["entry_points"]),
                        ("hubs (imported by the most files)", ["%-3d %s" % h for h in m["hubs"]]),
                        ("hotspots (commits x size, last %d days)" % m["days"],
                         ["%-3d commits %5d lines  %s" % (h["commits"], h["lines"], h["file"]) for h in m["hotspots"]])]:
        if rows:
            print("\n" + title)
            for r in rows:
                print("  " + r)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("repo", nargs="?", default=".")
    ap.add_argument("--days", type=int, default=180, help="history window for hotspots (default 180)")
    ap.add_argument("--top", type=int, default=8, help="rows per section (default 8)")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()
    repo = Path(args.repo).resolve()
    if not repo.is_dir():
        ap.error("not a folder: %s" % repo)
    m = build(repo, args.days, args.top)
    print(json.dumps(m, indent=2)) if args.json else show(m)
    return 0


if __name__ == "__main__":
    sys.exit(main())
