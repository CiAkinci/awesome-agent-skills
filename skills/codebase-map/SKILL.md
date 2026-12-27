---
name: codebase-map
description: Get oriented in an unfamiliar repository quickly and explain it accurately, with entry points, central files, hotspots and one traced request. Use when the user opens a new or inherited codebase, asks how a project works, where to start reading, where something lives, what is risky to touch, or wants onboarding notes for a new teammate.
license: MIT
---

# Codebase map

The goal is a short explanation someone can act on, backed by files you opened. Not a tour of the folder tree.

Script paths below are relative to this skill's folder.

## Steps

1. **Get the overview.**
   ```bash
   python3 scripts/map_repo.py path/to/repo
   ```
   - *Hubs* are files many others import. Read these first: they hold the vocabulary of the project.
   - *Hotspots* are large files that change often. Bugs and surprises live here.
   - *Entry points* are where execution starts.
2. **Read the hubs and one entry point.** Actually open them. File names lie.
3. **Trace one real action end to end**, such as a request, a CLI command or a button press. Follow it from the entry point to where data is stored or output is produced, and note each file and function on the way. This one trace explains more than any diagram of folders.
4. **Check the claims in the README** that matter: does the start command exist, is the described architecture still there? Report what is out of date.
5. **Look for the odd parts.** Two ways to do the same thing usually means an unfinished migration. Find out which is current from `git log`.

## Output

Write it in this order and keep it under one page:

1. **What it is**, in one sentence, from the user's point of view.
2. **One action, traced**: numbered steps with `path/file.ext:line`.
3. **Where things live**: only folders that matter, one line each.
4. **Touch with care**: hotspots, and why each is risky.
5. **How to run and test it**: commands you ran, or marked "not run".
6. **Open questions**: what the code could not tell you.

If the user asked one narrow question ("where is auth handled?"), answer that question with the file and line. Skip the page.

## Watch out for

- **Guessing from names.** If you did not open the file, do not describe it.
- **Generated and vendored code.** The script skips common folders. If one odd folder dominates the counts, check whether it is generated and say so.
- **Import counts are a hint.** The hubs section understands relative JavaScript and TypeScript imports and local Python imports. It does not follow path aliases or other languages. When the list is empty or odd, search for imports yourself.
- **A shallow clone has no history**, so hotspots will be empty or misleading.
