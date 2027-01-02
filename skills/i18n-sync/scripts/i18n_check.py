#!/usr/bin/env python3
"""Compare JSON translation files and report what would break or look wrong.

Usage: i18n_check.py LOCALES_DIR [--base en] [--json]

Understands locales/en.json and locales/en/common.json layouts, nested keys,
and {name}, {{name}}, %s, %(name)s, ${name} and ICU plural messages.
Errors: missing keys, lost or invented placeholders, broken HTML tags, empty
strings. Warnings: leftover keys, text identical to the base language.
Exit codes: 0 no errors, 1 errors, 2 usage error. Read-only.
"""
import argparse
import collections
import json
import re
import sys
from pathlib import Path

LOCALE = re.compile(r"^[a-z]{2,3}(?:[-_][A-Za-z0-9]{2,8})*$")
PRINTF = re.compile(r"%(?:\(\w+\)|\d+\$)?[-+0]?\d*(?:\.\d+)?[sdif@]")
TAG = re.compile(r"</?([a-zA-Z][\w-]*|\d+)\s*[^<>]*?/?>")
PLURAL = re.compile(r"^(.*)_(zero|one|two|few|many|other)$")


def flatten(node, prefix=""):
    out = {}
    items = node.items() if isinstance(node, dict) else enumerate(node)
    for k, v in items:
        key = "%s.%s" % (prefix, k) if prefix else str(k)
        if isinstance(v, (dict, list)):
            out.update(flatten(v, key))
        elif isinstance(v, str):
            out[key] = v
    return out


def placeholders(s):
    """Names of the variables a message uses; walks into ICU plural branches."""
    found, i = set(), 0
    while i < len(s):
        if s[i] != "{":
            i += 1
            continue
        depth, j = 1, i + 1
        while j < len(s) and depth:
            depth += {"{": 1, "}": -1}.get(s[j], 0)
            j += 1
        inner = s[i + 1:j - 1] if depth == 0 else ""
        if inner.startswith("{"):
            inner = inner.strip("{}")
        icu = re.match(r"\s*([\w.]+)\s*,\s*(plural|select|selectordinal)\s*,(.*)$", inner, re.S)
        if icu:
            found.add(icu.group(1))
            k, rest = 0, icu.group(3)
            while k < len(rest):
                if rest[k] == "{":
                    d, m = 1, k + 1
                    while m < len(rest) and d:
                        d += {"{": 1, "}": -1}.get(rest[m], 0)
                        m += 1
                    found |= placeholders(rest[k + 1:m - 1])
                    k = m
                else:
                    k += 1
        else:
            m = re.match(r"\s*-?\s*([\w.]+)\s*(?:,.*)?$", inner, re.S)
            if m:
                found.add(m.group(1))
        i = j
    return found


def variables(s):
    return collections.Counter(placeholders(s)) + collections.Counter(PRINTF.findall(s.replace("%%", "")))


def load(root):
    out, bad = collections.defaultdict(dict), []
    for f in sorted(root.rglob("*.json")):
        parts = f.relative_to(root).with_suffix("").parts
        spot = next((i for i, p in enumerate(parts) if LOCALE.match(p) and (len(p) == 2 or "-" in p or "_" in p or i == 0)), None)
        if spot is None:
            continue
        ns = "/".join(parts[:spot] + parts[spot + 1:])
        try:
            data = json.loads(f.read_text(encoding="utf-8-sig"))
        except ValueError as e:
            bad.append("%s: invalid JSON, %s" % (f.relative_to(root), e))
            continue
        for k, v in flatten(data).items():
            out[parts[spot]][(ns + ":" if ns else "") + k] = v
    return out, bad


def compare(base, other):
    errors, warnings = [], []
    base_plurals = {PLURAL.match(k).group(1) for k in base if PLURAL.match(k)}
    # Polish has _few and _many, English does not: compare those with the English _other.
    extra = {k: base[PLURAL.match(k).group(1) + "_other"] for k in other if k not in base and PLURAL.match(k) and PLURAL.match(k).group(1) + "_other" in base}
    for key, src in list(base.items()) + sorted(extra.items()):
        if key not in other:
            p = PLURAL.match(key)
            # Languages differ in plural forms; only _other is needed everywhere.
            if not (p and p.group(2) != "other" and p.group(1) + "_other" in other):
                errors.append((key, "missing"))
            continue
        text = other[key]
        if src.strip() and not text.strip():
            errors.append((key, "empty"))
            continue
        a, b = variables(src), variables(text)
        if PLURAL.match(key) and not key.endswith("_other"):
            # "One file" and "{{count}} file" are both right: languages differ in when they show the number.
            a.pop("count", None), b.pop("count", None)
        if a != b:
            lost, new = list((a - b).elements()), list((b - a).elements())
            errors.append((key, "; ".join(x for x in ["lost " + ", ".join(lost) if lost else "", "unknown " + ", ".join(new) if new else ""] if x)))
        if sorted(TAG.findall(src)) != sorted(TAG.findall(text)):
            errors.append((key, "HTML tags differ from the base text"))
        if src == text and len(re.findall(r"[^\W\d_]{2,}", re.sub(r"\{[^}]*\}|<[^>]*>", "", src))) >= 3:
            warnings.append((key, "same as base text: %r" % src[:50]))
    for key in other:
        p = PLURAL.match(key)
        if key not in base and not (p and p.group(1) in base_plurals):
            warnings.append((key, "not in the base language; probably unused"))
    return errors, warnings


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("folder", type=Path)
    ap.add_argument("--base", default="en")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()
    if not args.folder.is_dir():
        ap.error("not a folder: %s" % args.folder)
    locales, bad = load(args.folder)
    if args.base not in locales:
        print("base locale %r not found; found: %s" % (args.base, ", ".join(sorted(locales)) or "none"), file=sys.stderr)
        for b in bad:
            print("  " + b, file=sys.stderr)
        return 2
    base, result, failed = locales[args.base], {}, bool(bad)
    for loc in sorted(set(locales) - {args.base}):
        errors, warnings = compare(base, locales[loc])
        gaps = sum(1 for _, p in errors if p in ("missing", "empty"))
        result[loc] = {"translated_pct": round(100 * (len(base) - gaps) / max(1, len(base))), "errors": [{"key": k, "problem": p} for k, p in errors],
                       "warnings": [{"key": k, "problem": p} for k, p in warnings]}
        failed |= bool(errors)
    if args.json:
        print(json.dumps({"base": args.base, "keys": len(base), "invalid_files": bad, "locales": result}, indent=2, ensure_ascii=False))
        return int(failed)
    print("base %s: %d keys" % (args.base, len(base)))
    for b in bad:
        print("  error  " + b)
    for loc, r in result.items():
        print("\n%s  %d%% translated, %d error(s), %d warning(s)" % (loc, r["translated_pct"], len(r["errors"]), len(r["warnings"])))
        for level in ("errors", "warnings"):
            for x in r[level]:
                print("  %-5s  %-28s %s" % (level[:-1].replace("warning", "warn"), x["key"], x["problem"]))
    return int(failed)


if __name__ == "__main__":
    sys.exit(main())
