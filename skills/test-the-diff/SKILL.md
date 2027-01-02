---
name: test-the-diff
description: Find the changed lines that no test runs, then write the few tests that matter for this change instead of chasing a total coverage number. Use before opening or merging a pull request, when the user asks whether a change is tested, wants tests for new code, or a coverage check failed in CI.
license: MIT
---

# Test the diff

Total coverage says little about this change. The useful question is which of the lines you just wrote have never been executed.

Script paths below are relative to this skill's folder.

## Steps

1. **Produce a coverage report** with the project's own test command. Look for an existing coverage script first.

   | Stack | Command | Report |
   |---|---|---|
   | Python | `coverage run -m pytest && coverage json` | `coverage.json` |
   | Jest | `npx jest --coverage --coverageReporters=lcov` | `coverage/lcov.info` |
   | Vitest | `npx vitest run --coverage --coverage.reporter=lcov` | `coverage/lcov.info` |
   | Node's own runner | `node --test --experimental-test-coverage --test-reporter=lcov --test-reporter-destination=lcov.info` | `lcov.info` |
   | Go | `go test ./... -coverprofile=cover.out` | `cover.out` |
   | Rust | `cargo llvm-cov --lcov --output-path lcov.info` | `lcov.info` |

   Cobertura XML also works. Do not add a coverage dependency to the project without asking.

2. **List the untested changed lines**, from inside the repository:
   ```bash
   python3 scripts/diff_coverage.py coverage.json --base main
   ```
   Use the branch the pull request will merge into as `--base`. New files must be known to git. If the script lists some that are not, run `git add -N <file>` and repeat.

3. **Sort the gaps by what happens if the line is wrong.**
   - *Must test*: money, permissions, data loss, parsing of outside input, error paths that hide failures, anything the change was meant to fix.
   - *Worth testing*: branches with logic.
   - *Leave*: logging, trivial getters, defensive code that cannot be reached. Say that you left it.

4. **Write tests that can fail.** For each one:
   - Test behaviour a caller can see, through the public entry point.
   - Follow the style, helpers and location of the neighbouring tests.
   - Break the code on purpose and confirm the test goes red. Then restore the code. A test that has never failed proves nothing.

5. **Run the report again** and give the user the before and after.

## Watch out for

- **Executed is not tested.** A line can run under a test that asserts nothing about it. Read the assertions for the important lines, even the covered ones.
- **Files that no test loads** are listed separately. That is often the biggest gap.
- **Do not mock the thing under test.** If a test needs four mocks, test one level higher or tell the user the code is hard to test and why.
- **Do not lower a threshold or add an ignore comment** to turn CI green without asking.
