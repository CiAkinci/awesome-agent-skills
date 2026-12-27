---
name: skill-forge
description: Create, review and fix agent skills (SKILL.md folders) so they trigger reliably and work in every agent that supports the open format, not just one. Use when the user wants to write a skill, turn a repeated workflow into a skill, port a skill between coding agents, or find out why a skill never triggers.
license: MIT
---

# Skill forge

A good skill changes what the agent does. Before writing anything, find out what goes wrong without it.

Script paths below are relative to this skill's folder.

## Create a skill

1. **Collect evidence.** Ask for, or find in this conversation, one real task the skill should handle: the input, what the agent did wrong, and what a good result looks like. If nothing goes wrong without the skill, say so and stop.
2. **Scaffold it.**
   ```bash
   python3 scripts/skill_lint.py --new my-skill --in path/to/skills
   ```
3. **Write the description last-reader-first.** It is the only text the agent sees when it decides whether to load the skill. State what the skill does, then "Use when ..." with the words a user would really type, including the ones that never name the topic.
4. **Write the body as decisions, not knowledge.** The agent already knows what a CSV is. Tell it which check to run first, which option to pick by default, and what a wrong result looks like.
5. **Move work into scripts** when the step is mechanical and must be right every time (parsing, counting, validating). Leave judgement in the text.
6. **Lint.**
   ```bash
   python3 scripts/skill_lint.py path/to/skills/my-skill
   ```
   Fix every error. Fix each warning or explain to the user why it stays.
7. **Test it in a fresh session** with three prompts: one that names the task, one that describes it indirectly, and one near miss that must *not* trigger the skill.

## Port a skill to other agents

Run the linter. It reports what only one agent understands. Then rewrite:

| Found | Replace with |
|---|---|
| A tool name from one agent | The action: "search the web", "ask the user", "edit the file" |
| A variable that points to the skill folder | A relative path, plus one line saying paths are relative to the skill's folder |
| Argument placeholders | "Take the file name from the user's request" |
| Commands that run while the skill loads | A normal step that tells the agent to run the command |
| Extra frontmatter fields | Keep them only if the skill still works when they are ignored |

## Fix a skill that never triggers

Read only the description, as the agent does. Usual causes, most common first:

1. It describes the topic but never says when to use it.
2. It uses the author's words ("artifact pipeline") and not the user's ("make a PDF").
3. A second skill claims the same trigger. Compare the descriptions and split the territory.
4. The folder is in a location this agent does not scan, or the session started before it was added.

## Limits from the open specification

- `name`: 1 to 64 characters, lowercase letters, digits and single hyphens, same as the folder name.
- `description`: up to 1024 characters.
- Body: aim for under 500 lines and 5000 tokens. Put detail in `references/` and say when to read it.
