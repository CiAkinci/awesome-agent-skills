#!/usr/bin/env python3
"""Turn real command output into a crisp terminal picture (SVG) for a README.

Usage:
  terminal_svg.py -o demo.svg -- pytest -q          run a command and draw it
  some-command | terminal_svg.py -o demo.svg --title "some-command"
Options: --title TEXT, --prompt TEXT, --animate, --max-lines 40, --width COLS,
         --theme dark|light, --highlight REGEX (repeatable)

Text is escaped and uses system fonts, so the file renders on GitHub. ANSI
colours are kept. With --animate lines appear one by one, and people who ask
for reduced motion see the finished frame. Writes only the -o file.
Exit codes: 0 written, 2 usage error.
"""
import argparse
import re
import shlex
import subprocess
import sys
import unicodedata
from html import escape
from pathlib import Path

THEMES = {
    "dark": {"bg": "#16241d", "bar": "#22352b", "fg": "#e6eadf", "dim": "#93a698", "hi": "#ffc94d", "ansi": ["#54655b", "#ff8a75", "#8fd694", "#ffc94d", "#8ab8ff", "#dba6ee", "#7fd6cf", "#e6eadf"]},
    "light": {"bg": "#fbfaf5", "bar": "#e9e6da", "fg": "#26332b", "dim": "#637067", "hi": "#8a5a00", "ansi": ["#26332b", "#b3261e", "#1f6b35", "#8a5a00", "#1f55a8", "#7b3594", "#0f6b66", "#637067"]},
}
SGR = re.compile(r"\x1b\[([\d;]*)m")
OTHER = re.compile(r"\x1b\[(?![\d;]*m)[0-?]*[ -/]*[@-~]|\x1b\][^\x07\x1b]*(?:\x07|\x1b\\)|\x1b[()][A-Z0-9]|\x1b(?!\[)[ -~]?|\x1b(?!\[[\d;]*m)")
# XML cannot hold these at all, so one bell character would break the whole picture.
CONTROL = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1a\x1c-\x1f\x7f\ufffe\uffff]")


def width(s):
    return sum(0 if unicodedata.combining(c) else 2 if unicodedata.east_asian_width(c) in "WF" else 1 for c in s)


def spans(line, theme, state):
    """Split one line into (text, colour, bold), carrying ANSI state across lines."""
    out, pos = [], 0
    for m in list(SGR.finditer(line)) + [None]:
        text = line[pos:m.start()] if m else line[pos:]
        if text:
            out.append((text, state["fg"], state["bold"]))
        if not m:
            break
        pos = m.end()
        codes = [int(c or 0) for c in m.group(1).split(";")]
        i = 0
        while i < len(codes):
            c = codes[i]
            if c == 0:
                state.update(fg=None, bold=False)
            elif c == 1:
                state["bold"] = True
            elif c == 2:
                state["fg"] = theme["dim"]
            elif c == 22:
                state["bold"] = False
            elif c == 39:
                state["fg"] = None
            elif 30 <= c <= 37 or 90 <= c <= 97:
                state["fg"] = theme["ansi"][c % 10]
            elif c in (38, 48):
                i += 2 if codes[i + 1:i + 2] == [5] else 4
            i += 1
    return out


def render(title, prompt, lines, theme, animate, cols, highlights):
    size, line_h, pad, bar = 14, 21, 20, 38
    char = size * 0.602
    w = round(cols * char + pad * 2)
    rows = ([[("$ ", theme["hi"], True), (prompt, theme["fg"], True)]] if prompt else []) + lines
    h = round(bar + pad * 1.6 + len(rows) * line_h)
    css = "text{font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,'Liberation Mono',monospace;font-size:%dpx;white-space:pre}" % size
    if animate:
        css += ".l{opacity:0;animation:a .01s forwards}@keyframes a{to{opacity:1}}@media(prefers-reduced-motion:reduce){.l{opacity:1;animation:none}}"
    out = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 %d %d" width="%d" height="%d" role="img" aria-labelledby="t">' % (w, h, w, h),
           "<title id=\"t\">%s</title>" % escape("Terminal: " + (prompt or title or "output")), "<style>%s</style>" % css,
           '<rect width="%d" height="%d" rx="10" fill="%s"/>' % (w, h, theme["bg"]),
           '<path d="M0 %d V10 A10 10 0 0 1 10 0 H%d A10 10 0 0 1 %d 10 V%d Z" fill="%s"/>' % (bar, w - 10, w, bar, theme["bar"])]
    out += ['<circle cx="%d" cy="19" r="5.5" fill="%s"/>' % (22 + i * 19, c) for i, c in enumerate(("#e5674f", "#e8b23a", "#5faa62"))]
    if title:
        out.append('<text x="%d" y="24" text-anchor="middle" fill="%s">%s</text>' % (w // 2, theme["dim"], escape(title)))
    for i, row in enumerate(rows):
        y, x, cells = round(bar + pad + (i + 0.55) * line_h), pad, []
        plain = "".join(t for t, _, _ in row)
        hot = any(re.search(p, plain) for p in highlights) and not (prompt and i == 0)
        for text, fg, bold in row:
            cells.append('<tspan x="%.1f"%s%s>%s</tspan>' % (x, ' fill="%s"' % (fg or theme["hi"]) if fg or hot else "", ' font-weight="700"' if bold or hot else "", escape(text)))
            x += width(text) * char
        delay = ' class="l" style="animation-delay:%.2fs"' % (0 if i == 0 else 0.7 + i * 0.09) if animate else ""
        if plain.strip():
            out.append('<text y="%d" fill="%s" xml:space="preserve"%s>%s</text>' % (y, theme["fg"], delay, "".join(cells)))
    return "\n".join(out + ["</svg>"]) + "\n"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("-o", "--output", type=Path, required=True)
    ap.add_argument("--title", default="")
    ap.add_argument("--prompt", help="command text to show (default: the command that was run)")
    ap.add_argument("--animate", action="store_true")
    ap.add_argument("--max-lines", type=int, default=40)
    ap.add_argument("--width", type=int, help="columns (default: fit the text)")
    ap.add_argument("--theme", choices=THEMES, default="dark")
    ap.add_argument("--highlight", action="append", default=[], metavar="REGEX")
    ap.add_argument("command", nargs=argparse.REMAINDER)
    args = ap.parse_args()
    cmd = args.command[1:] if args.command[:1] == ["--"] else args.command
    if cmd:
        try:
            raw = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT).stdout.decode("utf-8", "replace")
        except OSError as e:
            ap.error("cannot run %s: %s" % (cmd[0], e))
        prompt = args.prompt if args.prompt is not None else " ".join(map(shlex.quote, cmd))
    elif not sys.stdin.isatty():
        raw, prompt = sys.stdin.read(), args.prompt or ""
    else:
        ap.error("give a command after -- or pipe output in")
    while re.search(r"[^\x08\n]\x08", raw):
        raw = re.sub(r"[^\x08\n]\x08", "", raw)
    lines = [l.rsplit("\r", 1)[-1].expandtabs(4) for l in CONTROL.sub("", OTHER.sub("", raw)).replace("\r\n", "\n").rstrip().split("\n")]
    if len(lines) > args.max_lines:
        hidden = len(lines) - args.max_lines
        lines = lines[:args.max_lines] + ["... %d more lines" % hidden]
        print("note: cut %d lines; raise --max-lines to keep them" % hidden, file=sys.stderr)
    theme, state = THEMES[args.theme], {"fg": None, "bold": False}
    rows = [spans(l, theme, state) for l in lines]
    longest = max([width("".join(t for t, _, _ in r)) for r in rows] + [width(prompt) + 2, 40])
    cols = args.width or longest
    if longest > cols:
        print("warning: longest line is %d columns, wider than --width %d" % (longest, cols), file=sys.stderr)
    args.output.write_text(render(args.title, prompt, rows, theme, args.animate, cols, args.highlight), encoding="utf-8")
    print("wrote %s (%d lines)" % (args.output, len(rows)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
