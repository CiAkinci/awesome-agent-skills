---
name: agents-md
description: Write, audit and repair the instruction files coding agents read, such as AGENTS.md, CLAUDE.md, GEMINI.md and Copilot instructions, and keep one source of truth when a team uses several agents. Use when setting up a repo for coding agents, when an agent keeps ignoring or misreading project rules, when these files are long, stale or contradict each other, or after a refactor renames folders or commands.
license: MIT
---

# Agent instruction files

Every session pays for every line of these files. A stale line is worse than a missing one, because the agent trusts it.

Script paths below are relative to this skill's folder.

## Audit first

```bash
python3 scripts/agents_md_check.py path/to/repo
```

It reports paths, package scripts and make targets that no longer exist, copies that drifted apart, and files that grew too long. For each finding, look at the repo to learn what replaced the missing thing, then correct the line. Delete it if nothing replaced it.

## Write one

1. **Look before asking.** Read the package manifest, lockfile, CI config, linter config and test folder. Everything in the file must come from the repo or the user.
2. **Run the commands** you are about to document: install, test, a single test, lint, build. Write down what worked, not what the README claims.
3. **Keep only what the agent cannot see.** For each line ask: would an agent get this wrong without it? If not, cut it.

Keep:

- exact commands, especially how to run one test
- rules a linter does not enforce ("migrations are append-only")
- traps ("`api/` and `web/` pin different Node versions")
- where new code goes, when the layout does not make it obvious

Cut:

- descriptions of the folder tree, which the agent can list
- style rules the formatter already applies
- "write clean, well-tested code" and similar
- anything true of every project in that language

## One source of truth for several agents

Put the content in `AGENTS.md`, which most agents read directly. Point the others at it:

- **Claude Code** reads `CLAUDE.md`. Create one whose only line is `@AGENTS.md`.
- **Gemini CLI** reads `GEMINI.md` by default. Use the same one-line import, or set the context file name in its settings.
- Put agent-specific lines below the import, never in a second copy of the shared text.

Check the agent's current documentation before relying on a file name that is not listed here.

## Before you finish

- Run the audit script again. It must report no problems.
- Show the user the diff and the reason for each removed line. These files often hold decisions nobody wrote down elsewhere, so do not delete a rule only because you do not understand it. Ask.
- Aim for under 200 lines. Move rare, long procedures into a skill or a linked document.
