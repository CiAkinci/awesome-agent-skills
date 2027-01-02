#!/usr/bin/env python3
"""Check that README images will survive GitHub: SVG safety, size, alt text, links.

Usage: svg_check.py FILE_OR_FOLDER [...] [--json]

SVG: blocks scripts, foreignObject, external files and fonts, which GitHub does
not run or load; warns about a missing viewBox, title or generic font fallback.
Markdown: finds broken image paths, images without alt text, and files over 5 MB.
Exit codes: 0 no errors, 1 errors, 2 usage error. Read-only.
"""
import argparse
import json
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

GENERIC = ("serif", "sans-serif", "monospace", "system-ui", "ui-monospace", "ui-sans-serif", "ui-serif", "cursive")
MD_IMG = re.compile(r"!\[([^\]]*)\]\(([^)\s]+)[^)]*\)")
HTML_TAG = re.compile(r"<(img|source)\b([^>]*)>", re.I | re.S)


def check_svg(path):
    errors, warnings = [], []
    text = path.read_text(encoding="utf-8", errors="replace")
    try:
        root = ET.fromstring(text)
    except ET.ParseError as e:
        return ["not valid XML: %s" % e], []
    names = {e.tag.rsplit("}", 1)[-1] for e in root.iter() if isinstance(e.tag, str)}
    if "script" in names:
        errors.append("contains <script>; it will not run in a README")
    if "foreignObject" in names:
        errors.append("contains <foreignObject>; it renders blank in many viewers")
    for e in root.iter():
        for k, v in e.attrib.items():
            k = k.rsplit("}", 1)[-1]
            if k in ("href", "src") and re.match(r"(?:https?:)?//", v) and not str(e.tag).endswith("}a"):
                errors.append("loads an external file: %s" % v[:70])
            if re.match(r"on[a-z]+$", k):
                errors.append("event handler attribute: %s" % k)
    if re.search(r"@import|url\(\s*['\"]?(?:https?:)?//", text):
        errors.append("loads an external font or stylesheet")
    if "viewBox" not in root.attrib:
        warnings.append("no viewBox; it will not scale on phones")
    if "title" not in names and "aria-label" not in root.attrib:
        warnings.append("no <title> for screen readers")
    if "text" in names:
        for fam in re.findall(r"font-family\s*[:=]\s*[\"']?([^;\"}>]+)", text):
            if not fam.strip().rstrip("'").split(",")[-1].strip(" '\"").lower() in GENERIC:
                warnings.append("font list has no generic fallback: %s" % fam.strip()[:50])
    return errors, sorted(set(warnings))


def locate(path, src):
    """The file an image link points to. GitHub reads a leading slash from the top of the repo."""
    src = re.sub(r"(?:%[0-9A-Fa-f]{2})+", lambda m: bytes.fromhex(m.group().replace("%", "")).decode("utf-8", "replace"), src.split("?")[0].split("#")[0])
    if src.startswith("/"):
        return next((p for p in path.resolve().parents if (p / ".git").exists()), path.parent) / src.lstrip("/")
    return path.parent / src


def check_markdown(path):
    errors, warnings = [], []
    text = re.sub(r"```.*?```|<!--.*?-->", "", path.read_text(encoding="utf-8", errors="replace"), flags=re.S)
    text = re.sub(r"`[^`\n]+`", lambda m: re.sub(r"[\[\]()<>]", " ", m.group()), text)
    images = [(alt, src) for alt, src in MD_IMG.findall(text)]
    for tag, attrs in HTML_TAG.findall(text):
        a = {k.lower(): x or y or z for k, x, y, z in re.findall(r"""([\w-]+)\s*=\s*(?:"([^"]*)"|'([^']*)'|([^\s"'>]+))""", attrs)}
        src = a.get("src") or a.get("srcset", "").split(" ")[0]
        # alt="" is the correct way to mark a decorative image, so only a missing alt counts.
        images.append(("ok" if "alt" in a or tag.lower() == "source" else "", src))
    for alt, src in images:
        if not alt.strip():
            warnings.append("image without alt text: %s" % src)
        if re.match(r"[a-z]+:|//", src):
            continue
        f = locate(path, src)
        if not f.is_file():
            errors.append("image not found: %s" % src)
        elif f.stat().st_size > 5 * 1024 * 1024:
            warnings.append("%s is %.1f MB; slow on phones" % (src, f.stat().st_size / 1048576))
    return errors, warnings


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("paths", nargs="+", type=Path)
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()
    files = []
    for p in args.paths:
        if not p.exists():
            ap.error("not found: %s" % p)
        files += [p] if p.is_file() else sorted(f for f in p.rglob("*") if f.suffix.lower() in (".svg", ".md") and not {".git", "node_modules"} & set(f.parts))
    results = []
    for f in files:
        errors, warnings = check_svg(f) if f.suffix.lower() == ".svg" else check_markdown(f)
        results.append({"file": str(f), "errors": errors, "warnings": warnings})
    bad = sum(len(r["errors"]) for r in results)
    if args.json:
        print(json.dumps(results, indent=2))
    else:
        for r in results:
            print("%-4s  %s" % ("FAIL" if r["errors"] else "warn" if r["warnings"] else "ok", r["file"]))
            for e in r["errors"]:
                print("        error: " + e)
            for w in r["warnings"]:
                print("        warning: " + w)
        print("\n%d file(s), %d error(s)" % (len(results), bad))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
