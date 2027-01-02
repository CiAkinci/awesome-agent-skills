#!/usr/bin/env python3
"""Check colour contrast against WCAG 2.2 and find the nearest colour that passes.

Usage:
  contrast.py "#888" "#fff"             check text on background, suggest a fix
  contrast.py --css FILE [FILE ...]     check colour pairs set in the same CSS rule
  contrast.py --matrix "#111" "#fff" "#d33"   which of these work together
Options: --target 4.5 (body text), 3 (large text, icons, borders), 7 (AAA); --json

Suggestions keep the hue and change lightness only, in OKLCH, so the colour
still looks like itself. Exit codes: 0 all pass, 1 some fail, 2 usage error. Read-only.
"""
import argparse
import json
import math
import re
import sys
from pathlib import Path

NAMED = {"white": "#ffffff", "black": "#000000", "red": "#ff0000", "gray": "#808080", "grey": "#808080", "silver": "#c0c0c0",
         "blue": "#0000ff", "green": "#008000", "navy": "#000080", "orange": "#ffa500", "yellow": "#ffff00", "teal": "#008080"}

NO_COLOR = {"inherit", "initial", "unset", "revert", "none", "transparent", "currentcolor"}


def parse(value):
    v = value.strip().lower().replace("!important", "").strip()
    v = NAMED.get(v, v)
    m = re.fullmatch(r"#([0-9a-f]{3}|[0-9a-f]{6})", v)
    if m:
        h = m.group(1)
        h = "".join(c * 2 for c in h) if len(h) == 3 else h
        return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))
    m = re.fullmatch(r"rgb\(\s*(\d+)[\s,]+(\d+)[\s,]+(\d+)\s*\)", v)
    if m:
        return tuple(min(255, int(x)) / 255 for x in m.groups())
    m = re.fullmatch(r"hsl\(\s*([\d.]+)(?:deg)?[\s,]+([\d.]+)%[\s,]+([\d.]+)%\s*\)", v)
    if m:
        h, s, l = float(m.group(1)) % 360, float(m.group(2)) / 100, float(m.group(3)) / 100
        f = lambda n: l - s * min(l, 1 - l) * max(-1, min((n + h / 30) % 12 - 3, 9 - (n + h / 30) % 12, 1))
        return f(0), f(8), f(4)
    m = re.fullmatch(r"oklch\(\s*([\d.]+)(%?)\s+([\d.]+)(%?)\s+(?:([\d.]+)(?:deg)?|none)\s*\)", v)
    if m:
        lightness, chroma = float(m.group(1)) / (100 if m.group(2) else 1), float(m.group(3)) * (0.004 if m.group(4) else 1)
        return from_oklch(min(1.0, lightness), chroma, math.radians(float(m.group(5) or 0)))
    return None


def to_hex(rgb):
    return "#" + "".join("%02x" % max(0, min(255, round(c * 255))) for c in rgb)


def linear(c):
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def gamma(c):
    return 12.92 * c if c <= 0.0031308 else 1.055 * c ** (1 / 2.4) - 0.055


def ratio(a, b):
    la, lb = (0.2126 * linear(c[0]) + 0.7152 * linear(c[1]) + 0.0722 * linear(c[2]) for c in (a, b))
    return (max(la, lb) + 0.05) / (min(la, lb) + 0.05)


def to_oklch(rgb):
    r, g, b = map(linear, rgb)
    l, m, s = ((x if x > 0 else 0) ** (1 / 3) for x in (
        0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b,
        0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b,
        0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b))
    A = 1.9779984951 * l - 2.4285922050 * m + 0.4505937099 * s
    B = 0.0259040371 * l + 0.7827717662 * m - 0.8086757660 * s
    return 0.2104542553 * l + 0.7936177850 * m - 0.0040720468 * s, math.hypot(A, B), math.atan2(B, A)


def from_oklch(L, C, H):
    """Back to sRGB, lowering chroma until the colour fits the gamut."""
    while True:
        A, B = C * math.cos(H), C * math.sin(H)
        l, m, s = (L + 0.3963377774 * A + 0.2158037573 * B) ** 3, (L - 0.1055613458 * A - 0.0638541728 * B) ** 3, (L - 0.0894841775 * A - 1.2914855480 * B) ** 3
        rgb = (4.0767416621 * l - 3.3077115913 * m + 0.2309699292 * s, -1.2684380046 * l + 2.6097574011 * m - 0.3413193965 * s, -0.0041960863 * l - 0.7034186147 * m + 1.7076147010 * s)
        if C < 0.001 or all(-0.0005 <= c <= 1.0005 for c in rgb):
            return tuple(gamma(max(0.0, min(1.0, c))) for c in rgb)
        C *= 0.97


def nearest(fg, bg, target):
    """Smallest lightness change to fg that reaches the target next to bg."""
    L, C, H = to_oklch(fg)
    for step in range(1, 1001):
        options = []
        for d in (-step / 1000, step / 1000):
            if 0 <= L + d <= 1:
                c = parse(to_hex(from_oklch(L + d, C, H)))
                if ratio(c, bg) >= target:
                    options.append(c)
        if options:
            return to_hex(max(options, key=lambda c: ratio(c, bg)))
    return None


def css_pairs(path):
    text = re.sub(r"/\*.*?\*/", lambda m: "\n" * m.group().count("\n"), path.read_text(encoding="utf-8", errors="replace"), flags=re.S)
    variables = {}
    for k, v in re.findall(r"(--[\w-]+)\s*:\s*([^;{}]+)", text):
        variables.setdefault(k, v.strip())

    def value(v, depth=0):
        m = re.fullmatch(r"var\(\s*(--[\w-]+)\s*(?:,\s*(.+))?\)", v.strip())
        if m and depth < 10:
            return value(variables.get(m.group(1), m.group(2) or ""), depth + 1)
        return parse(v)

    for m in re.finditer(r"([^{}]+)\{([^{}]*)\}", text):
        decl = dict((k.lower(), v) for k, v in re.findall(r"(?:^|;)\s*([\w-]+)\s*:\s*([^;]+)", m.group(2)))
        fg, bg = decl.get("color"), decl.get("background-color") or decl.get("background")
        if fg and bg:
            a, b = value(fg), value(bg)
            if (a or fg.strip().lower() not in NO_COLOR) and (b or bg.strip().lower() not in NO_COLOR):
                at = m.start(1) + len(m.group(1)) - len(m.group(1).lstrip())
                yield "%s:%d" % (path.name, text.count("\n", 0, at) + 1), " ".join(m.group(1).split()), a, b


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("colors", nargs="*")
    ap.add_argument("--css", nargs="+", type=Path, metavar="FILE")
    ap.add_argument("--matrix", nargs="+", metavar="COLOR")
    ap.add_argument("--target", type=float, default=4.5)
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()
    if not 1 < args.target <= 21:
        ap.error("--target must be between 1 and 21")

    def color(c):
        rgb = parse(c)
        if rgb is None:
            ap.error("cannot read colour %r (use hex, rgb(), hsl() or oklch(), without transparency)" % c)
        return rgb

    if args.matrix:
        cs = [(c, color(c)) for c in args.matrix]
        grid = [[round(ratio(a, b), 2) for _, b in cs] for _, a in cs]
        if args.json:
            print(json.dumps({"colors": args.matrix, "ratios": grid}))
        else:
            w = max(9, max(len(c) for c, _ in cs) + 2)
            print(" " * w + "".join(c.ljust(w) for c, _ in cs))
            for (c, _), row in zip(cs, grid):
                print(c.ljust(w) + "".join(("." if r == 1 else "%.1f%s" % (int(r * 10) / 10, " ok" if r >= args.target else "")).ljust(w) for r in row))
            print("\nok = at least %g:1" % args.target)
        return 0
    if args.css:
        for f in args.css:
            if not f.is_file():
                ap.error("no such file: %s" % f)
        pairs = [p for f in args.css for p in css_pairs(f)]
    elif len(args.colors) == 2:
        pairs = [("", "text on background", color(args.colors[0]), color(args.colors[1]))]
    else:
        ap.error("give two colours, --css FILE, or --matrix COLOR ...")
    rows, unread = [], ["%s %s" % p[:2] for p in pairs if not (p[2] and p[3])]
    for where, label, fg, bg in (p for p in pairs if p[2] and p[3]):
        r = ratio(fg, bg)
        rows.append({"where": where, "rule": label, "text": to_hex(fg), "background": to_hex(bg), "ratio": int(r * 100) / 100,
                     "pass": r >= args.target, "suggestion": None if r >= args.target else nearest(fg, bg, args.target),
                     "suggestion_background": None if r >= args.target else nearest(bg, fg, args.target)})
    failed = [r for r in rows if not r["pass"]]
    if args.json:
        print(json.dumps(rows, indent=2))
    else:
        for r in rows:
            print("%-4s  %5.2f:1  %s on %s  %s %s" % ("ok" if r["pass"] else "FAIL", r["ratio"], r["text"], r["background"], r["where"], r["rule"]))
            fixes = ["%s %s" % x for x in (("text", r["suggestion"]), ("background", r["suggestion_background"])) if x[1]]
            if not r["pass"]:
                print("                 nearest fix: " + (" or ".join(fixes) or "none at this target; change both colours"))
        print("\n%d pair(s), %d below %g:1" % (len(rows), len(failed), args.target))
    if unread:
        print("%d pair(s) could not be read (transparency, gradients, other colour formats). Check by hand: %s" % (len(unread), "; ".join(unread[:5])),
              file=sys.stderr if args.json else sys.stdout)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
