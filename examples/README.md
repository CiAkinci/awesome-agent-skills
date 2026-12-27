# See every badge at work

Each picture is real output from the script inside the skill. The demo files have mistakes in them on purpose.

Some skills read git history. For those, build the demo shop first. It is a small throwaway repo:

```bash
git clone --depth 1 https://github.com/Cilorida/awesome-agent-skills && cd awesome-agent-skills
export SKILLS=$PWD/skills
sh examples/make_demo_repo.sh /tmp/shop
```

You can also open a folder with your agent and just ask. The quotes below are good first questions.

## <img src="../assets/badges/root-cause.svg" width="56" align="center" alt=""> [root-cause](../skills/root-cause)

> “Why does this test fail sometimes?”

<img src="../assets/demos/root-cause.svg" alt="Failures grouped by message, with the number of clean runs that would prove a fix">

The last line is the useful one: it says when a fix is proven. Your numbers will differ a little, because the test is random.

<details><summary>Run it</summary>

```bash
python3 $SKILLS/root-cause/scripts/repeat.py -n 40 -- python3 examples/flaky_test.py
```
</details>

## <img src="../assets/badges/test-the-diff.svg" width="56" align="center" alt=""> [test-the-diff](../skills/test-the-diff)

> “Is this change tested?”

<img src="../assets/demos/test-the-diff.svg" alt="The five changed lines in src/cart.js that no test has run">

The new gift code was never tried by any test. It also has bugs: ask your agent what `GIFT-20` does to a 10 euro cart.

<details><summary>Run it</summary>

```bash
cd /tmp/shop && node --test --experimental-test-coverage --test-reporter=lcov --test-reporter-destination=lcov.info
python3 $SKILLS/test-the-diff/scripts/diff_coverage.py lcov.info --base main
```
</details>

## <img src="../assets/badges/safe-to-publish.svg" width="56" align="center" alt=""> [safe-to-publish](../skills/safe-to-publish)

> “Can I make this repo public?”

<img src="../assets/demos/safe-to-publish.svg" alt="An AWS key found in an old commit, shown redacted">

The key is gone from the current files. It is still in the history, and publishing a repo publishes all of it.

<details><summary>Run it</summary>

```bash
python3 $SKILLS/safe-to-publish/scripts/preflight.py /tmp/shop --history
```
</details>

## <img src="../assets/badges/codebase-map.svg" width="56" align="center" alt=""> [codebase-map](../skills/codebase-map)

> “I just inherited this repo. Where do I start?”

<img src="../assets/demos/codebase-map.svg" alt="Languages, entry points, the most imported file and the files that change most">

Read the hub first, then follow one request from the entry point.

<details><summary>Run it</summary>

```bash
python3 $SKILLS/codebase-map/scripts/map_repo.py /tmp/shop --top 4
```
</details>

## <img src="../assets/badges/csv-detective.svg" width="56" align="center" alt=""> [csv-detective](../skills/csv-detective)

> “Chart the sales in orders.csv.”

<img src="../assets/demos/csv-detective.svg" alt="Duplicate rows, lost leading zeros, two spellings of Berlin, text blanks, an outlier and unclear dates">

Eight things to settle first. The 4890 is probably 48.90, and it alone makes Cologne look like the best city.

<details><summary>Run it</summary>

```bash
python3 $SKILLS/csv-detective/scripts/profile_csv.py examples/orders.csv
```
</details>

## <img src="../assets/badges/accessible-palette.svg" width="56" align="center" alt=""> [accessible-palette](../skills/accessible-palette)

> “This grey text is hard to read.”

<img src="../assets/demos/accessible-palette.svg" alt="Three failing colour pairs, each with a suggested replacement">

Each failure comes with the nearest text or background colour that passes. The hue stays the same.

<details><summary>Run it</summary>

```bash
python3 $SKILLS/accessible-palette/scripts/contrast.py --css examples/theme.css
```
</details>

## <img src="../assets/badges/release-notes.svg" width="56" align="center" alt=""> [release-notes](../skills/release-notes)

> “What changed since the last version?”

<img src="../assets/demos/release-notes.svg" alt="Commits grouped into breaking, new and fixed, with version 2.0.0 suggested">

The breaking change comes first, with what to do about it. Your agent turns the rest into sentences for users.

<details><summary>Run it</summary>

```bash
cd /tmp/shop && python3 $SKILLS/release-notes/scripts/collect_changes.py --to main
```
</details>

## <img src="../assets/badges/i18n-sync.svg" width="56" align="center" alt=""> [i18n-sync](../skills/i18n-sync)

> “Are the translations ready to ship?”

<img src="../assets/demos/i18n-sync.svg" alt="A renamed placeholder and a lost link in German, and a missing key in Turkish">

`betrag` instead of `amount` means German customers would see a raw placeholder.

<details><summary>Run it</summary>

```bash
python3 $SKILLS/i18n-sync/scripts/i18n_check.py examples/locales
```
</details>

## <img src="../assets/badges/agents-md.svg" width="56" align="center" alt=""> [agents-md](../skills/agents-md)

> “The agent keeps ignoring our rules.”

<img src="../assets/demos/agents-md.svg" alt="A missing npm script and a missing file, with line numbers">

Two of the instructions point at things that do not exist.

<details><summary>Run it</summary>

```bash
python3 $SKILLS/agents-md/scripts/agents_md_check.py /tmp/shop
```
</details>

## <img src="../assets/badges/decision-record.svg" width="56" align="center" alt=""> [decision-record](../skills/decision-record)

> “Why do we keep carts on the server?”

<img src="../assets/demos/decision-record.svg" alt="Three decisions, one of them superseded by a later one">

Old decisions stay readable. New ones link back to what they replaced.

<details><summary>Run it</summary>

```bash
cd /tmp/shop && python3 $SKILLS/decision-record/scripts/adr.py list
```
</details>

## <img src="../assets/badges/readme-visuals.svg" width="56" align="center" alt=""> [readme-visuals](../skills/readme-visuals)

> “Why does my banner not show up on GitHub?”

<img src="../assets/demos/readme-visuals.svg" alt="An external stylesheet in an SVG and a broken image path">

GitHub does not load outside fonts in an SVG, and one picture is missing.

<details><summary>Run it</summary>

```bash
python3 $SKILLS/readme-visuals/scripts/svg_check.py examples/clumsy-readme
```
</details>

## <img src="../assets/badges/skill-forge.svg" width="56" align="center" alt=""> [skill-forge](../skills/skill-forge)

> “Why does this skill only work in one agent?”

<img src="../assets/demos/skill-forge.svg" alt="Broken links and references that only one agent understands">

The linter shows what breaks everywhere and what other agents will not understand.

<details><summary>Run it</summary>

```bash
python3 $SKILLS/skill-forge/scripts/skill_lint.py examples/clumsy-skill
```
</details>

