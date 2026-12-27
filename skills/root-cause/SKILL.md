---
name: root-cause
description: Debug by evidence. Reproduce the failure, measure how often it happens, narrow it down, and prove the fix, instead of guessing at patches. Use when something is broken, a test is flaky or fails only sometimes or only in CI, a bug came back after being fixed, a fix did not work, or the user asks why something happens.
license: MIT
---

# Root cause

Do not change code until you can make the failure happen, or can say why you cannot. A fix without a reproduction is a guess that looks like progress.

Script paths below are relative to this skill's folder.

## 1. Reproduce and measure

Find the smallest command that shows the failure. Then learn whether it is steady or random:

```bash
python3 scripts/repeat.py -n 20 -- pytest tests/test_sync.py::test_retry -q
```

The script groups failures by message, so you can see whether you have one bug or two. It also tells you how many clean runs would prove a fix.

- **Fails every time**: continue to step 2.
- **Fails sometimes**: suspect order, time, shared state, randomness or the network. Run the test alone, then with its neighbours. Fix the random seed. If the rate changes, you have found the ingredient.
- **Never fails here**: list what differs from where it does fail (versions, environment variables, data, load, time zone, file system case) and test the differences one at a time.

## 2. Read the error, all of it

Read the first error, not the last. Later ones are often consequences. Open the exact line in the trace and check what the values really were.

## 3. Narrow down

Pick the cheapest cut that halves the search space:

- **It worked before**: `git bisect run <command>`, with a command that exits non-zero on failure. For flaky bugs wrap it: `python3 scripts/repeat.py -n 15 --until-fail -- <command>`.
- **It works with other input**: shrink the failing input until removing anything makes the failure vanish.
- **It crosses several parts**: log the value at the midpoint. Is it already wrong there? Move to that half.

## 4. Write the hypothesis down

Before editing, write one sentence: "**X** happens because **Y**, so if I do **Z**, I will see **W**." Test the prediction with a log line or a one-off command. If the prediction fails, the hypothesis is wrong. Drop it. Do not stack a second change on top.

After three failed hypotheses, stop. Tell the user what you ruled out and what you would check next.

## 5. Fix and prove

1. Write a test that fails for this reason.
2. Fix the cause where the bad value is created, not where it blows up.
3. Run the test and the full suite.
4. For a flaky bug, repeat with the old failure rate:
   ```bash
   python3 scripts/repeat.py -n 60 --baseline 0.15 -- <command>
   ```
5. Search for the same mistake elsewhere.
6. Remove debugging code.

## Report

State the cause, the evidence, the fix, and how it was proven. If you could not prove it, say so in the first sentence.

## Not a fix

- a longer sleep or timeout
- a retry around a failure you do not understand
- catching and ignoring the exception
- skipping the test
- "cannot reproduce" after one attempt

Any of these may be a reasonable stopgap if the user chooses it. Call it one.
