---
name: safe-to-publish
description: Check a repository for secrets, personal data, private history and missing licences before it becomes public, and walk through fixing what it finds. Use before open-sourcing a project, flipping a private repo to public, sharing code with a client or contractor, or when a key or password may have been committed.
license: MIT
---

# Safe to publish

Making a repository public publishes every commit it has ever had. Bots find leaked keys within minutes, so check first.

Script paths below are relative to this skill's folder.

## Steps

1. **Scan files and history.**
   ```bash
   python3 scripts/preflight.py path/to/repo --history
   ```
   The script shows each finding with its line and hides the secret.

2. **Judge each blocker from the redacted line.** Do not open the file or the commit, and do not print a tracked `.env`. That would copy the whole secret into this conversation. The path, the variable name and the comment usually show whether it is a sample. If they do not, ask the user to look, or treat it as real.

3. **For every real secret, in this order:**
   1. **Revoke it now** at the provider and create a new one. This is the only step that makes a leaked key harmless. The user has to do it, so give them the exact page.
   2. Once it is revoked, the file is safe to open. Read the value from an environment variable or secret store instead, and add any secret file to `.gitignore`. The user puts the new key there. Never ask for it in the chat.
   3. Remove it from history only if the repo is still private. See below.

4. **Read what a pattern cannot catch.** Skim the README, comments, fixtures, screenshots and issue templates for:
   - customer names, real user data, internal hostnames, unreleased plans
   - code, fonts, images or data copied from somewhere with its own licence
   - remarks about people or clients

5. **Check the legal basics.** A `LICENSE` must exist. Ask the user which one they want; do not choose silently. If the code was written for an employer or client, ask whether they may publish it.

6. **Prove a stranger can use it.** Clone it into an empty folder and follow the README exactly. Private packages, missing `.env.example` files and absolute paths show up here.

## Secrets in history

Two options. Recommend the first unless the history has value:

- **Fresh start**: publish a new repository from the current files, with one commit. Simple and certain.
- **Rewrite**: use `git filter-repo`. This changes every commit id, breaks existing clones and pull requests, and does not reach forks. Make a backup and get the user's explicit agreement before you run it.

If the repo was ever public, the secret is burned. Rewriting does not help. Revoke it.

## Report

Say **safe** or **not safe** in the first line. Then list what blocks publishing, what you fixed, and what only the user can do.

Do not change the repository's visibility yourself unless the user told you to.

## What the scan does not cover

It looks for well-known key formats, assignments that look like secrets, and risky file names. It can miss unusual formats, encoded values, binary files and text inside images. It does not check secrets without quotes, which is how `.env.example` and YAML files hold them, or secrets in commit messages and merge commits. Ask the user to look at those. A clean result means nothing obvious was found, not that nothing is there. For high-stakes repos, also run a dedicated scanner such as gitleaks.
