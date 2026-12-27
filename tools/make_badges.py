#!/usr/bin/env python3
"""Draw the merit badges in assets/badges from the icons below.

Adding a skill? Add one line to BADGES: cloth colour, thread colour, icon.
Icons are drawn on a 160 x 160 canvas, inside a circle of radius 46 around 80,80.
{t} is the thread colour, {c} the cloth colour, {a} the accent.
"""
from pathlib import Path

PINE, MUSTARD, BRICK, SKY, PLUM, CREAM = "#1f5a41", "#f0b43a", "#c8482f", "#3b7fb3", "#70406f", "#f6edd6"
TEAL, ORANGE, NAVY, ROSE, OLIVE, INK = "#1c7f78", "#e27a35", "#24406e", "#dc7f8b", "#7f8a35", "#20302a"

LINE = 'fill="none" stroke="{t}" stroke-width="6" stroke-linecap="round" stroke-linejoin="round"'
BADGES = {
    # name: (title, cloth, thread, accent, icon)
    "skill-forge": ("Skill forge", BRICK, CREAM, MUSTARD,
        '<path fill="{t}" d="M44 72h60c0 0 8 0 14-6v14c-6 10-16 12-24 14v8h12v12H60v-12h12v-8C56 92 46 86 44 72z"/>'
        '<path fill="{a}" d="M80 34l4 11 11 4-11 4-4 11-4-11-11-4 11-4z"/><path fill="{a}" d="M106 42l2 6 6 2-6 2-2 6-2-6-6-2 6-2zM54 44l2 5 5 2-5 2-2 5-2-5-5-2 5-2z"/>'),
    "agents-md": ("Agent instructions", SKY, CREAM, MUSTARD,
        '<path ' + LINE + ' d="M80 40v82"/><path fill="{a}" d="M52 46h52l12 11-12 11H52z"/><path fill="{t}" d="M108 76H60L48 87l12 11h48z"/>'
        '<path stroke="{c}" stroke-width="4" stroke-linecap="round" d="M62 57h34M70 87h28"/>'),
    "codebase-map": ("Codebase map", OLIVE, CREAM, BRICK,
        '<path fill="{t}" d="M42 52l25-9v64l-25 9zM71 43l22 9v64l-22-9zM97 52l22-9v64l-22 9z"/>'
        '<path fill="none" stroke="{c}" stroke-width="4" stroke-linecap="round" stroke-dasharray="1 8" d="M50 100c8-14 20-2 30-16s8-18 16-20"/>'
        '<path stroke="{a}" stroke-width="6" stroke-linecap="round" d="M102 56l10 10M112 56l-10 10"/>'),
    "root-cause": ("Root cause", INK, CREAM, "#7cc27a",
        '<path stroke="{a}" stroke-width="6" stroke-linecap="round" d="M80 74V54"/>'
        '<path fill="{a}" d="M80 60c-2-16-14-22-28-21 1 14 12 22 28 21zM80 54c1-13 11-20 26-19 0 13-10 21-26 19z"/>'
        '<path stroke="{t}" stroke-width="5" stroke-linecap="round" d="M40 76h80"/>'
        '<path fill="none" stroke="{t}" stroke-width="5" stroke-linecap="round" stroke-linejoin="round" d="M80 78v44M80 86c-4 12-18 10-22 24M80 86c4 12 18 10 22 24M72 97c-8 0-18-2-26 4M88 97c8 0 18-2 26 4"/>'),
    "test-the-diff": ("Test the diff", TEAL, CREAM, MUSTARD,
        '<path fill="{a}" d="M59 84h26v20a13 13 0 0 1-26 0z"/><path ' + LINE + ' d="M52 44h40M59 44v60a13 13 0 0 0 26 0V44"/>'
        '<path stroke="{t}" stroke-width="7" stroke-linecap="round" d="M108 56v20M98 66h20M98 98h20"/>'),
    "safe-to-publish": ("Safe to publish", MUSTARD, INK, BRICK,
        '<path fill="none" stroke="{t}" stroke-width="9" stroke-linecap="round" d="M61 72V60a19 19 0 0 1 38 0v12"/><rect x="48" y="70" width="64" height="48" rx="7" fill="{t}"/>'
        '<circle cx="80" cy="89" r="7" fill="{c}"/><path stroke="{c}" stroke-width="7" stroke-linecap="round" d="M80 92v12"/>'),
    "release-notes": ("Release notes", ORANGE, CREAM, INK,
        '<path fill="{t}" d="M42 70h20l38-24v64L62 88H42z"/><path fill="{a}" d="M54 90h16l6 26H61z"/>'
        '<path fill="none" stroke="{t}" stroke-width="6" stroke-linecap="round" d="M110 66c6 7 6 17 0 24"/>'),
    "decision-record": ("Decision record", NAVY, CREAM, MUSTARD,
        '<path ' + LINE + ' d="M80 42v74M62 118h36M50 60l60-8"/><circle cx="80" cy="44" r="6" fill="{a}"/>'
        '<path fill="none" stroke="{t}" stroke-width="3" d="M50 60L38 88M50 60l12 28M110 52L98 80M110 52l12 28"/>'
        '<path fill="{a}" d="M36 88h28a14 13 0 0 1-28 0zM96 80h28a14 13 0 0 1-28 0z"/>'),
    "csv-detective": ("CSV detective", PLUM, CREAM, MUSTARD,
        '<path fill="{t}" d="M42 48h62v54H42z"/><path stroke="{c}" stroke-width="4" d="M42 64h62M42 83h62M63 48v54M84 48v54"/>'
        '<path stroke="{a}" stroke-width="9" stroke-linecap="round" d="M106 104l13 14"/><circle cx="94" cy="90" r="17" fill="{c}" stroke="{a}" stroke-width="6"/>'
        '<path stroke="{t}" stroke-width="5" stroke-linecap="round" d="M94 81v10M94 98v.5"/>'),
    "i18n-sync": ("i18n sync", CREAM, NAVY, BRICK,
        '<circle cx="80" cy="80" r="38" fill="{t}"/><path fill="none" stroke="{c}" stroke-width="4" d="M80 42v76M42 80h76M49 60h62M49 100h62"/>'
        '<ellipse cx="80" cy="80" rx="18" ry="38" fill="none" stroke="{c}" stroke-width="4"/>'
        '<path fill="{a}" stroke="{c}" stroke-width="4" stroke-linejoin="round" d="M92 40h30v22h-14l-9 9v-9h-7z"/>'),
    "accessible-palette": ("Accessible palette", ROSE, INK, CREAM,
        '<circle cx="80" cy="80" r="25" fill="{a}"/><path fill="{t}" d="M80 55a25 25 0 0 1 0 50z"/><circle cx="80" cy="80" r="25" fill="none" stroke="{t}" stroke-width="5"/>'
        '<path stroke="{t}" stroke-width="6" stroke-linecap="round" d="M80 36v6M80 118v6M36 80h6M118 80h6M49 49l4 4M107 107l4 4M49 111l4-4M107 53l4-4"/>'),
    "readme-visuals": ("README visuals", PINE, CREAM, MUSTARD,
        '<rect x="40" y="50" width="80" height="60" rx="5" fill="{t}"/><circle cx="100" cy="67" r="8" fill="{a}"/>'
        '<path fill="{c}" d="M46 104l22-34 15 22 9-12 22 24z"/><path fill="{t}" d="M68 70l-7 11 7-3 6 2z"/>'),
}


def badge(title, cloth, thread, accent, icon, size=160):
    art = icon.replace("{t}", thread).replace("{c}", cloth).replace("{a}", accent)
    ident = title.lower().replace(" ", "-")
    return """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 160 160" width="{s}" height="{s}" role="img" aria-label="{title} badge">
<defs><pattern id="w-{i}" width="4" height="4" patternUnits="userSpaceOnUse" patternTransform="rotate(45)"><path d="M0 0H4" stroke="#fff" stroke-opacity=".13" stroke-width="1.6"/><path d="M0 2H4" stroke="#000" stroke-opacity=".1" stroke-width="1.2"/></pattern></defs>
<circle cx="80" cy="82" r="76" fill="#000" fill-opacity=".22"/>
<circle cx="80" cy="80" r="75" fill="{thread}"/>
<circle cx="80" cy="80" r="71" fill="none" stroke="#000" stroke-opacity=".2" stroke-width="8" stroke-dasharray="1.5 2.2"/>
<circle cx="80" cy="80" r="66" fill="{cloth}"/>
<circle cx="80" cy="80" r="66" fill="url(#w-{i})"/>
<circle cx="80" cy="80" r="59" fill="none" stroke="{thread}" stroke-width="2.4" stroke-dasharray="6.5 4.8" stroke-linecap="round"/>
{art}
</svg>
""".format(s=size, title=title, i=ident, thread=thread, cloth=cloth, art=art)


if __name__ == "__main__":
    out = Path(__file__).resolve().parent.parent / "assets" / "badges"
    out.mkdir(parents=True, exist_ok=True)
    for name, spec in BADGES.items():
        (out / (name + ".svg")).write_text(badge(*spec), encoding="utf-8")
    print("wrote %d badges to %s" % (len(BADGES), out.name))
