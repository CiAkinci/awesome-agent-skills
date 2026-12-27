---
name: i18n-sync
description: Keep translation files in sync and safe to ship by finding missing keys, broken placeholders, damaged HTML tags and leftover text, then filling the gaps in the product's own voice. Use when the user adds or changes interface text, adds a language, sees raw keys or untranslated text in the app, or wants locale files checked before a release.
license: MIT
---

# i18n sync

A missing translation looks unfinished. A broken placeholder crashes the page or shows "Hello {name}" to a customer. Fix those first.

Script paths below are relative to this skill's folder.

## Steps

1. **Check.**
   ```bash
   python3 scripts/i18n_check.py path/to/locales --base en
   ```
   It handles `locales/en.json` and `locales/en/common.json` layouts. For other formats (YAML, `.strings`, `.po`), apply the same checks by hand or export to JSON.
2. **Fix errors in the code's favour.** When a placeholder differs, look at the call site to see which name the code passes.
3. **Learn the voice before translating.** Read about 20 existing strings in the target language. Note formal or informal address, how product terms are handled, and whether buttons use a verb or a noun. Follow that, even if you would choose differently.
4. **Translate the missing keys.** Open the place each string is used. "Open" on a button and "Open" as a status are different words in most languages.
5. **Check again.** There must be no errors.
6. **List the strings you are unsure of** for a native speaker, with the reason. Say that the new text is machine-translated.

## Rules for the text

- **Placeholders are code.** Never translate, rename or drop them. Moving them within the sentence is expected.
- **Plurals follow the target language.** English has two forms, Turkish usually keeps the noun singular after a number, Polish and Arabic have more. Add the forms the language needs; the checker allows them.
- **Never build sentences from fragments.** If the code joins "You have" + count + "items", fix the code and use one string.
- **Mind the length.** German and Finnish often run a third longer than English. Flag buttons, tabs and table headers that may overflow.
- **Leave alone**: brand names, code, URLs, and keys the user marked as do-not-translate.
- **Keep the file's format**: key order, indentation, trailing newline. The diff should show only the strings that changed.

## Warnings are questions

- *Same as base text*: often forgotten, sometimes correct ("Email", "Dashboard").
- *Not in the base language*: probably left over. Search the code for the key, including keys built from parts, before you delete it.
