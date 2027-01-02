#!/usr/bin/env python3
"""Lint Agent Skills for spec compliance and cross-agent portability.

Usage:
  skill_lint.py PATH [PATH ...]        lint skill folders (or a folder of skills)
  skill_lint.py --new NAME --in DIR    scaffold a new portable skill

Exit codes: 0 clean (warnings allowed), 1 errors found, 2 usage error.
Read-only unless --new is used. Standard library only.
"""
import argparse
import json
import re
import sys
from pathlib import Path

SPEC_FIELDS = {"name", "description", "license", "compatibility", "metadata", "allowed-tools"}

# Things that work in one agent and are dead text (or worse) in the others.
HARNESS_PATTERNS = [
    (r"\$\{?CLAUDE_[A-Z_]+\}?", "Claude Code variable"),
    (r"\$\{?CURSOR_[A-Z_]+\}?", "Cursor variable"),
    (r"\$\{extensionPath\}", "Gemini CLI variable"),
    (r"\$ARGUMENTS\b", "argument placeholder that only some agents expand"),
    (r"(?m)^\s*!`[^`]+`", "shell injection syntax that only some agents run"),
    (r"\b(?:WebFetch|WebSearch|TodoWrite|AskUserQuestion|ExitPlanMode|NotebookEdit)\b", "Claude Code tool name"),
    (r"\b(?:apply_patch|update_plan)\b", "Codex tool name"),
    (r"\b(?:activate_skill|run_shell_command|google_web_search|read_many_files)\b", "Gemini CLI tool name"),
]
ABS_PATH = re.compile(r"(?:/Users/|/home/|C:\\Users\\)[A-Za-z0-9._-]+")
LINK = re.compile(r"\[[^\]]*\]\(([^)\s]+)\)")
SCRIPT_REF = re.compile(r"(?<![\w/.-])((?:scripts|references)/[\w./-]+\.\w+)")
TRIGGER = re.compile(r"\b(use (?:this |first )?(?:skill )?(?:when|whenever|for|before|after|to)|when the user|whenever)\b", re.I)


def parse_frontmatter(text):
    """Parse the small YAML subset skills use. Returns (fields, body, error)."""
    text = text.lstrip("\ufeff")
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return None, text, "file must start with a '---' frontmatter block"
    end = next((i for i, l in enumerate(lines[1:], 1) if l.strip() == "---"), None)
    if end is None:
        return None, text, "frontmatter is never closed with '---'"
    fields, key, block = {}, None, None
    for line in lines[1:end]:
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        m = re.match(r"^([A-Za-z][\w-]*):(?:\s+(.*)|\s*)$", line)
        if m:
            key, value = m.group(1), (m.group(2) or "").strip()
            block = value if value in (">", "|", ">-", "|-", ">+", "|+") else None
            if block:
                value = ""
            elif len(value) > 1 and value[0] == value[-1] and value[0] in "\"'":
                value = value[1:-1]
            elif value and re.search(r":\s", value):
                return None, "", "'%s' contains ': ' and must be quoted" % key
            fields[key] = value
        elif line[0] in " \t" and key:
            sep = "\n" if block and block[0] == "|" else " "
            fields[key] = (fields[key] + sep + line.strip()).strip()
        else:
            return None, "", "cannot parse frontmatter line: %r" % line
    return fields, "\n".join(lines[end + 1:]), None


def strip_code_examples(body):
    """Drop fenced blocks tagged as examples so docs can quote bad patterns."""
    return re.sub(r"```(?:text|markdown|md|yaml)\n.*?```", "", body, flags=re.S)


def lint(skill_dir):
    errors, warnings = [], []
    md = skill_dir / "SKILL.md"
    text = md.read_text(encoding="utf-8", errors="replace")
    fields, body, problem = parse_frontmatter(text)
    if problem:
        return {"skill": skill_dir.name, "errors": [problem], "warnings": [], "tokens": 0, "lines": 0}

    name, desc = fields.get("name", ""), fields.get("description", "")
    if not name:
        errors.append("missing required field: name")
    else:
        if len(name) > 64:
            errors.append("name is %d characters (max 64)" % len(name))
        if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", name):
            errors.append("name must be lowercase letters, digits and single hyphens: %r" % name)
        if name != skill_dir.resolve().name:
            errors.append("name %r does not match folder %r" % (name, skill_dir.resolve().name))
    if not desc:
        errors.append("missing required field: description")
    else:
        if len(desc) > 1024:
            errors.append("description is %d characters (max 1024)" % len(desc))
        if len(desc) < 60:
            warnings.append("description is very short; agents pick skills from this text alone")
        if not TRIGGER.search(desc):
            warnings.append("description never says when to use the skill")
    if len(fields.get("compatibility", "")) > 500:
        errors.append("compatibility is over 500 characters")
    for extra in sorted(set(fields) - SPEC_FIELDS):
        warnings.append("frontmatter field %r is not in the open spec; other agents ignore it" % extra)

    no_code = re.sub(r"`[^`\n]+`", "", re.sub(r"```.*?```", "", body, flags=re.S))
    for target in LINK.findall(no_code):
        if re.match(r"^[a-z]+:|^#", target) or not re.search(r"[./]", target):
            continue  # web links, anchors, and placeholders such as [Title](URL)
        if not (skill_dir / target.split("#")[0]).exists():
            errors.append("broken link: %s" % target)
    for ref in sorted(set(SCRIPT_REF.findall(body)) - set(LINK.findall(no_code))):
        if not (skill_dir / ref).exists():
            errors.append("referenced file does not exist: %s" % ref)

    prose = strip_code_examples(body)
    for pattern, label in HARNESS_PATTERNS:
        hit = re.search(pattern, prose)
        if hit:
            warnings.append("%s: %s" % (label, hit.group(0).strip()))
    hit = ABS_PATH.search(prose)
    if hit:
        warnings.append("absolute home path: %s" % hit.group(0))

    n_lines, tokens = len(text.splitlines()), len(text) // 4
    if n_lines > 500:
        warnings.append("SKILL.md is %d lines (keep it under 500; move detail to references/)" % n_lines)
    if tokens > 5000:
        warnings.append("SKILL.md is about %d tokens (recommended under 5000)" % tokens)
    return {"skill": skill_dir.name, "errors": errors, "warnings": warnings, "tokens": tokens, "lines": n_lines}


def find_skills(paths):
    found = []
    for p in map(Path, paths):
        if p.name == "SKILL.md":
            p = p.parent
        if (p / "SKILL.md").is_file():
            found.append(p)
        else:
            found.extend(sorted(m.parent for m in p.rglob("SKILL.md") if ".git" not in m.parts))
    return found


SCAFFOLD = """---
name: {name}
description: "TODO: one sentence on what this does. Use when TODO: the situations and words that should trigger it."
license: MIT
---

# {title}

TODO: the outcome this skill produces, in one sentence.

## Steps

1. TODO: first action, with the exact command if there is one.
2. TODO: how to check that the result is right.

## Output

TODO: what to hand back to the user, with a short example.

## Watch out for

- TODO: the mistake an agent makes here without this skill.
"""


def scaffold(name, parent):
    if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", name) or len(name) > 64:
        print("error: name must be lowercase letters, digits and single hyphens, max 64 characters", file=sys.stderr)
        return 2
    target = Path(parent) / name
    if target.exists():
        print("error: %s already exists" % target, file=sys.stderr)
        return 2
    target.mkdir(parents=True)
    (target / "SKILL.md").write_text(
        SCAFFOLD.format(name=name, title=name.replace("-", " ").capitalize()), encoding="utf-8")
    print("created %s" % (target / "SKILL.md"))
    return 0


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("paths", nargs="*")
    ap.add_argument("--new", metavar="NAME", help="scaffold a new skill")
    ap.add_argument("--in", dest="parent", default="skills", metavar="DIR", help="parent folder for --new (default: skills)")
    ap.add_argument("--strict", action="store_true", help="treat warnings as errors")
    ap.add_argument("--json", action="store_true", help="machine-readable output")
    args = ap.parse_args()
    if args.new:
        return scaffold(args.new, args.parent)
    if not args.paths:
        ap.error("give at least one skill folder, or use --new")
    skills = find_skills(args.paths)
    if not skills:
        print("no SKILL.md found under: %s" % ", ".join(args.paths), file=sys.stderr)
        return 2
    results = [lint(s) for s in skills]
    n_err = sum(len(r["errors"]) for r in results)
    n_warn = sum(len(r["warnings"]) for r in results)
    if args.json:
        print(json.dumps(results, indent=2))
    else:
        for r in results:
            mark = "FAIL" if r["errors"] else "warn" if r["warnings"] else "ok"
            print("%-4s  %-20s %4d lines  ~%d tokens" % (mark, r["skill"], r["lines"], r["tokens"]))
            for e in r["errors"]:
                print("        error: %s" % e)
            for w in r["warnings"]:
                print("        warning: %s" % w)
        print("\n%d skill(s), %d error(s), %d warning(s)" % (len(results), n_err, n_warn))
    return 1 if n_err or (args.strict and n_warn) else 0


if __name__ == "__main__":
    sys.exit(main())
