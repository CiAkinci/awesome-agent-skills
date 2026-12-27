# Working on this repo

- `skills/<name>/SKILL.md` plus at least one script in `skills/<name>/scripts/`. The folder name must equal the `name` field.
- Scripts: Python 3.9+, standard library only, no network calls. `--help` must state the exit codes. The tests enforce this.
- Skill text must make sense to any agent. No tool names, variables or frontmatter fields that only one agent understands.
- Pictures are generated. Do not edit files in `assets/` by hand. See `tools/README.md`.

## Commands

- All tests: `python3 -m unittest discover -s tests`
- One test: `python3 -m unittest tests.test_scripts.CsvDetective`
- Lint skills: `python3 skills/skill-forge/scripts/skill_lint.py --strict skills template`
- Check README images: `python3 skills/readme-visuals/scripts/svg_check.py README.md assets`

## Adding or renaming a skill

Update all of these, or the tests fail or installs break:

1. `skills/`
2. the grid in `README.md`
3. `tools/make_badges.py`, then run it
4. the `skills` list in `.claude-plugin/marketplace.json`
5. a `draw` line in `tools/make_demos.sh`, then run it, and a section in `examples/README.md`
6. a test class in `tests/test_scripts.py`

The version lives in `plugin.json` and `gemini-extension.json`. Keep them equal.
