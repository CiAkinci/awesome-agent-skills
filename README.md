<p align="center">
  <img src="assets/hero.png" alt="Merit badges for your coding agent: twelve embroidered badges on a scout sash, one for each skill" width="100%">
</p>

# Open Agent Skills for Claude Code, Codex, Cursor & Gemini

**12 skills that make coding agents check instead of guess.** Each one pairs short instructions with a small, tested script, so your agent measures the flaky test, finds the untested line and calculates the contrast. One format, every agent.

```bash
npx skills add CiAkinci/awesome-agent-skills
```

[![License: MIT](https://img.shields.io/badge/license-MIT-204b38)](LICENSE) [![Agent Skills open format](https://img.shields.io/badge/format-Agent%20Skills-c8482f)](https://agentskills.io/specification)

<p align="center">
  <img src="assets/demo.gif" alt="A recorded Claude Code session, retold as a short film: the root-cause skill runs a flaky test 100 times, finds 21 failures, replaces a fixed wait with a join, and proves the fix with 100 clean runs" width="100%">
  <br><sub>A recorded Claude Code session, retold as a short film. The prompt, the numbers and the fix are unchanged.</sub>
</p>

[The badges](#the-badges) · [See them work](#see-them-work) · [Works with](#works-with) · [Install](#install) · [Add your own](#earn-your-own-badge)

## The badges

Say what you want in your own words. Your agent reads the descriptions and picks the skill that fits. If it misses one, [call it by name](#works-with).

<table>
  <tr>
    <td align="center" valign="top" width="33%"><a href="skills/root-cause"><img src="assets/badges/root-cause.svg" width="120" alt="Root cause badge"></a><br><b><a href="skills/root-cause">root-cause</a></b><br>Reproduces, measures and proves the fix<br><br><i>“Why does this test fail sometimes?”</i></td>
    <td align="center" valign="top" width="33%"><a href="skills/codebase-map"><img src="assets/badges/codebase-map.svg" width="120" alt="Codebase map badge"></a><br><b><a href="skills/codebase-map">codebase-map</a></b><br>Finds hubs, hotspots and entry points<br><br><i>“I just inherited this repo. Where do I start?”</i></td>
    <td align="center" valign="top" width="33%"><a href="skills/test-the-diff"><img src="assets/badges/test-the-diff.svg" width="120" alt="Test the diff badge"></a><br><b><a href="skills/test-the-diff">test-the-diff</a></b><br>Lists changed lines no test has run<br><br><i>“Is this change tested?”</i></td>
  </tr>
  <tr>
    <td align="center" valign="top"><a href="skills/safe-to-publish"><img src="assets/badges/safe-to-publish.svg" width="120" alt="Safe to publish badge"></a><br><b><a href="skills/safe-to-publish">safe-to-publish</a></b><br>Scans files and history for secrets<br><br><i>“Can I make this repo public?”</i></td>
    <td align="center" valign="top"><a href="skills/csv-detective"><img src="assets/badges/csv-detective.svg" width="120" alt="CSV detective badge"></a><br><b><a href="skills/csv-detective">csv-detective</a></b><br>Catches bad data before the analysis<br><br><i>“Chart the sales in this export.”</i></td>
    <td align="center" valign="top"><a href="skills/accessible-palette"><img src="assets/badges/accessible-palette.svg" width="120" alt="Accessible palette badge"></a><br><b><a href="skills/accessible-palette">accessible-palette</a></b><br>Finds the nearest colour that passes<br><br><i>“This grey text is hard to read.”</i></td>
  </tr>
  <tr>
    <td align="center" valign="top"><a href="skills/release-notes"><img src="assets/badges/release-notes.svg" width="120" alt="Release notes badge"></a><br><b><a href="skills/release-notes">release-notes</a></b><br>Turns commits into news for users<br><br><i>“What changed since the last version?”</i></td>
    <td align="center" valign="top"><a href="skills/i18n-sync"><img src="assets/badges/i18n-sync.svg" width="120" alt="i18n sync badge"></a><br><b><a href="skills/i18n-sync">i18n-sync</a></b><br>Finds missing keys and broken placeholders<br><br><i>“Add German to the app.”</i></td>
    <td align="center" valign="top"><a href="skills/decision-record"><img src="assets/badges/decision-record.svg" width="120" alt="Decision record badge"></a><br><b><a href="skills/decision-record">decision-record</a></b><br>Writes down the why, with trade-offs<br><br><i>“Should we use Postgres or Redis here?”</i></td>
  </tr>
  <tr>
    <td align="center" valign="top"><a href="skills/agents-md"><img src="assets/badges/agents-md.svg" width="120" alt="Agent instructions badge"></a><br><b><a href="skills/agents-md">agents-md</a></b><br>Finds stale lines in AGENTS.md and friends<br><br><i>“The agent keeps ignoring our rules.”</i></td>
    <td align="center" valign="top"><a href="skills/readme-visuals"><img src="assets/badges/readme-visuals.svg" width="120" alt="README visuals badge"></a><br><b><a href="skills/readme-visuals">readme-visuals</a></b><br>Draws demos from real command output<br><br><i>“Make this README look good.”</i></td>
    <td align="center" valign="top"><a href="skills/skill-forge"><img src="assets/badges/skill-forge.svg" width="120" alt="Skill forge badge"></a><br><b><a href="skills/skill-forge">skill-forge</a></b><br>Builds skills that work in every agent<br><br><i>“Turn what we just did into a skill.”</i></td>
  </tr>
</table>

## See them work

These pictures are real output, drawn by the `readme-visuals` skill. **[See all 12, with commands you can run](examples/README.md).**

**The key was deleted. It is still in the history.**

<img src="assets/demos/safe-to-publish.svg" alt="safe-to-publish finds an AWS key in an old commit and shows it redacted" width="680">

**You asked for a sales chart. The file had other plans.**

<img src="assets/demos/csv-detective.svg" alt="csv-detective finds a duplicated row, zip codes that would lose leading zeros, Berlin spelled two ways, blanks written as N/A, an outlier and ambiguous dates" width="680">

**The tests are green, and nobody ever tried the gift code.**

<img src="assets/demos/test-the-diff.svg" alt="test-the-diff lists five changed lines in src/cart.js that no test has run" width="600">

We gave this one to Claude Code with the words “Is this change tested? Fill the gaps that matter.” It wrote the missing tests, and they exposed three bugs: a gift code could push the total below zero, raise it, or turn it into `NaN`.

## Works with

Two folder names cover all of these: `.agents/skills` and `.claude/skills`. Put the same folders in your home directory to use the skills in every project.

| Agent | Project folder | Home folder | Call it yourself |
|---|---|---|---|
| [Claude Code](https://code.claude.com/docs/en/skills) | `.claude/skills` | `~/.claude/skills` | `/root-cause` |
| [OpenAI Codex](https://learn.chatgpt.com/docs/build-skills) | `.agents/skills` | `~/.agents/skills` | `$root-cause` |
| [Cursor](https://docs.grok.com/build/agents-window/skills), now Grok Build | `.agents/skills` or `.cursor/skills` | `~/.agents/skills` or `~/.cursor/skills` | `/root-cause` |
| [Gemini CLI](https://geminicli.com/docs/cli/skills/) | `.agents/skills` or `.gemini/skills` | `~/.agents/skills` or `~/.gemini/skills` | Ask for it by name |
| [Antigravity](https://antigravity.google/docs/skills), which replaced Gemini CLI for free and Google One users | `.agents/skills` | `~/.agents/skills` | `/root-cause` |
| [GitHub Copilot](https://docs.github.com/en/copilot/concepts/agents/about-agent-skills) | `.agents/skills`, `.claude/skills` or `.github/skills` | `~/.agents/skills` or `~/.copilot/skills` | `/root-cause` in VS Code |
| [OpenCode](https://opencode.ai/docs/skills/) | `.agents/skills`, `.claude/skills` or `.opencode/skills` | `~/.agents/skills`, `~/.claude/skills` or `~/.config/opencode/skills` | `@root-cause` |
| [Devin Desktop](https://docs.devin.ai/desktop/cascade/skills), where the Windsurf docs now live | `.agents/skills` or `.devin/skills` | `~/.agents/skills` or `~/.config/devin/skills` | `/root-cause` |

Folders come from each product's own documentation, read in December 2026. The [skills CLI](https://github.com/vercel-labs/skills) lists many more agents that use `.agents/skills`.

> **How far this is tested:** installing was tested in Claude Code, with the skills CLI and with the GitHub CLI. In Claude Code, six of the skills were given everyday requests and loaded on their own. All 12 pass the official [`skills-ref`](https://github.com/agentskills/agentskills/tree/main/skills-ref) validator. The other agents have not been tried by hand yet. If you use one, [tell us how it went](https://github.com/CiAkinci/awesome-agent-skills/issues).

## Install

**Any agent.** The installer asks which skills and agents you want:

```bash
npx skills add CiAkinci/awesome-agent-skills
```

One skill, one agent, no questions:

```bash
npx skills add CiAkinci/awesome-agent-skills --skill root-cause -a codex -y
```

<details>
<summary><b>Claude Code</b>, as a plugin</summary>

```
/plugin marketplace add CiAkinci/awesome-agent-skills
/plugin install open-agent-skills@open-agent-skills
```

Skills from a plugin carry its name: `/open-agent-skills:root-cause`.
</details>

<details>
<summary><b>Codex</b>, as a plugin</summary>

```bash
codex plugin marketplace add CiAkinci/awesome-agent-skills
```

Then open `/plugins` in Codex and install Open Agent Skills.
</details>

<details>
<summary><b>Gemini CLI</b>, as an extension</summary>

```bash
gemini extensions install https://github.com/CiAkinci/awesome-agent-skills
```

If you moved to Antigravity, use the `npx skills` command above with `-a antigravity`.
</details>

<details>
<summary><b>GitHub CLI</b></summary>

```bash
gh skill install CiAkinci/awesome-agent-skills root-cause
```
</details>

<details>
<summary><b>By hand</b>, without Node</summary>

```bash
git clone --depth 1 https://github.com/CiAkinci/awesome-agent-skills
mkdir -p .agents/skills
cp -R awesome-agent-skills/skills/* .agents/skills/
```

For Claude Code, use `.claude/skills` instead.
</details>

The scripts need Python 3.9 or newer. There is nothing else to install.

## What is in a skill

```text
skills/root-cause/
├── SKILL.md            what to do, in what order, and what counts as proof
└── scripts/
    └── repeat.py       the part that must be exact
```

Your agent sees only the short description of each skill until one is needed, about 100 tokens each. Then it reads the rest.

**You can read all of it before you trust it.** Skills run with your agent's permissions, so you should. Here is what to expect:

- The scripts use only the Python standard library and make no network calls. [A test](tests/test_scripts.py) fails if one imports a network module or a package.
- They only read, with these exceptions: `adr.py` writes decision records, `skill_lint.py --new` creates a skill folder, `terminal_svg.py` writes the picture you ask for.
- `repeat.py` and `terminal_svg.py` run the command you give them.
- `preflight.py` redacts any secret it finds.

## Earn your own badge

Is there something your agent keeps getting wrong? That is a skill waiting to be written.

```bash
python3 skills/skill-forge/scripts/skill_lint.py --new my-skill --in skills
```

[CONTRIBUTING.md](CONTRIBUTING.md) explains the rest, and every accepted skill gets its own badge. No time to write it? [Describe what goes wrong](https://github.com/CiAkinci/awesome-agent-skills/issues/new?template=skill-idea.yml) and someone else can.

If one of these saves you an afternoon, a star helps the next person find it.

## Credits

Made by [Cihan AKINCI](https://github.com/CiAkinci). Inspired by [anthropics/skills](https://github.com/anthropics/skills) and built on the open [Agent Skills](https://agentskills.io) format. All skills, scripts and artwork here were written for this project. [MIT licensed](LICENSE).

This is an independent project. It is not affiliated with or endorsed by Anthropic, OpenAI, Google, GitHub, Cursor or any other company named here.
