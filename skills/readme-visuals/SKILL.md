---
name: readme-visuals
description: Make a project page people understand in five seconds, with a clear opening, terminal pictures drawn from real command output, and images that render on GitHub in light and dark mode. Use when the user writes or improves a README, prepares a project for launch, wants a demo picture, banner or social card, or has images that look broken on GitHub.
license: MIT
---

# README visuals

A visitor decides in seconds. Show the thing working, near the top, with output it really produced.

Script paths below are relative to this skill's folder.

## Order of the page

1. **Name and one sentence**: what it does and for whom. No adjectives.
2. **Picture**: the product doing its main job.
3. **Install and first use**: one block to copy that ends in a visible result.
4. **The rest**: features, options, how it works, contributing, licence.

If you cannot write the one sentence, ask the user. No picture will fix that.

## Terminal pictures

```bash
python3 scripts/terminal_svg.py -o assets/demo.svg --animate --highlight "FAIL|error" -- your-command --flag
your-command | python3 scripts/terminal_svg.py -o assets/demo.svg --prompt "your-command"
```

- The script runs the command and draws what it printed. **Never write demo output by hand.** If the output is not impressive, improve the example input or the tool.
- Remember that anything on screen becomes public: user names, paths, keys, hostnames. Use sample data.
- Under 20 lines and 90 columns, or it will be unreadable on a phone.
- Animate one picture at most.

## Banner and social card

Design it around the subject of the project, not around "developer tool". One strong idea, large type, few words. Draw it as SVG, or as HTML captured by a browser. Export the social card as a 1280 x 640 PNG, because link previews do not show SVG. GitHub has no public API for the social preview, so tell the user to upload it under Settings, General.

## What GitHub does to images

- An SVG is shown as an image. Scripts, external fonts and linked files do not load, so use system fonts or convert text to paths. CSS animation works.
- For separate light and dark versions:
  ```html
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/logo-dark.svg">
    <img src="assets/logo-light.svg" alt="Project name" width="600">
  </picture>
  ```
- Images are cached. After a change it can take a few minutes, or a new file name, to show up.

## Before you finish

```bash
python3 scripts/svg_check.py README.md assets/
```

- Write alt text that says what the picture shows, not "screenshot".
- Look at the page on GitHub at phone width, in light and in dark mode.
- Run every command in the README from an empty folder.
- Remove badges that carry no information. Do not invent statistics, testimonials or "trusted by" logos.
