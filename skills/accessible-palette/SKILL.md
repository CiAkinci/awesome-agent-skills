---
name: accessible-palette
description: Check colours against WCAG 2.2 contrast rules and repair the ones that fail with the closest colour that passes, so the brand still looks like itself. Use when building or reviewing a UI, theme, dark mode, chart or design tokens, when text is hard to read, or when an accessibility audit reports contrast failures.
license: MIT
---

# Accessible palette

Do not judge contrast by eye or by memory. Calculate it.

Script paths below are relative to this skill's folder.

## Check

```bash
python3 scripts/contrast.py "#ff6b35" "#ffffff"              # one pair
python3 scripts/contrast.py --css src/theme.css              # pairs set in the same CSS rule
python3 scripts/contrast.py --matrix "#111" "#fff" "#d33"    # what goes with what
```

Pick the target with `--target`:

| What | Minimum |
|---|---|
| Normal text | 4.5 (default) |
| Large text: 24 px and up, or 18.66 px bold and up | 3 |
| Icons, input borders, focus rings, chart marks that carry meaning | 3 |
| AAA text | 7 |
| Disabled controls, pure decoration, logos | none |

## Repair

1. **Fix the token, not the component.** If `--muted` fails in eleven places, it is one fix.
2. **Take the suggestion as a starting point.** The script offers a new text colour and a new background, each with the hue kept and only the lightness changed. Change the text for captions and links, the background for buttons with white labels. Look at it in the interface before you keep it.
3. **If a brand colour is fixed**, do not bend it. Use it for large shapes and set text on it in a dark or light colour that passes. Or add a darker "text" variant next to it.
4. **Check every state**: hover, focus, selected, visited, error, placeholder, and text over images.
5. **Check dark mode separately.** Swapping two colours does not preserve contrast. Saturated colours that work on white often glare on black.
6. **Run the check again** and report the pairs before and after.

## What the CSS check cannot see

It only compares `color` and `background` set in the same rule, and it uses the first value of a CSS variable. It cannot know that a grey paragraph sits inside a blue card. For those, find the real combination in the running page, then check the pair by hand. Transparent colours have to be flattened onto their background first.

## Contrast is not the whole job

- **Never use colour alone.** Add an icon, label or pattern to error states, required fields and chart series.
- **Red and green at the same lightness** look alike to many people. Change the lightness as well as the hue.
- **Keep focus visible.** Removing the outline without a replacement fails, whatever the colours are.
