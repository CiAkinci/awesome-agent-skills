# Earn a badge

New skills, better wording and bug fixes are all welcome. Small pull requests get merged fastest.

## Is it a good skill?

- **It fixes something that goes wrong.** Show one real task an agent handled badly without it. This is the most important part of your pull request.
- **It works in every agent.** Plain instructions and relative paths. The linter tells you what is not portable.
- **It ships a script** for the part that must be exact. Python 3.9+, standard library only, no network.
- **It is your own work**, or its licence allows MIT redistribution and you say where it came from.

## Add one

```bash
python3 skills/skill-forge/scripts/skill_lint.py --new my-skill --in skills
```

1. Write `SKILL.md` and the script.
2. Add your badge: one entry in `tools/make_badges.py`, then run it. Pick a cloth colour and draw a simple icon. If drawing is not your thing, say so in the pull request and we will do it.
3. Add the skill to the grid in `README.md` and to `.claude-plugin/marketplace.json`.
4. Add a demo: a `draw` line in `tools/make_demos.sh` and a section in `examples/README.md`.
5. Add a test that runs the script on a small example with a known answer.
6. Check everything:
   ```bash
   python3 -m unittest discover -s tests
   python3 skills/skill-forge/scripts/skill_lint.py --strict skills template
   ```

## Report a problem

Tell us which agent and version you use, what you asked for, and what happened. "The skill did not trigger" is a useful report. Include the exact words you typed.
