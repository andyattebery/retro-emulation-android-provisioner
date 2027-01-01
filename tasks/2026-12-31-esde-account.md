# ES-DE's account (piece 2 of the ES-DE settings design)

## Status: In progress
Started: 2026-12-31 23:17 CST · Updated: 2026-12-31 23:42 CST
The plan (`plans/2026-12-31-esde-account.md`) is corrected after its pre-flight; the build is next.

## Goal

Build row 2 of `plans/2026-12-31-esde-settings-design.md`, "The pieces, in build order": `accounts:` in the config and its checks, the
mapping's block, ES-DE's two lines. It uses piece 1's look-up, forms and rules (`tasks/2026-12-31-secrets-by-name.md`) and adds none.
No second account is built. Branch `claude/focused-knuth-d32a7d`.

## Decisions

- **Each tier that names an account gives every part.** The design has both "merges through the tiers" and "checked when the config loads". Checked
  after the merge, a profile with one part would pass and mix two accounts, silently. Checked in each tier, the merge itself is as it was.
- **`none` goes for every part or for no part.** One `none` beside a name is the one part without the other that the design refuses.
- **The problem line names the part:** `esde: accounts.screenscraper.password: …`. The design's sample says `accounts.screenscraper:`, but a
  `command:` that fails names nothing else, and with two commands nobody could tell which.
- **The app's own key goes before the account** (the design), so the account's secret for it is looked up nowhere, and a note says so, as for a
  setting a raw key beats. `none` there leaves the key.
- **An unknown name under `accounts:` is never quoted.** At first an unknown account was, where a map followed it. The pre-flight made that print a
  password: one on the line after a bare `password:`, indented as an account is, with something under it.
- **No part is written where the app's own key that stands for one can't be had** (the pre-flight's): the device would hold its old user name and
  your new password.
- **A mapping's account key has to be marked `secret` in the stored scan,** and in a file adb can write. The mark is what keeps the value out of
  each line and record.

## Progress

- 2026-12-31 23:17 CST: read the design, pieces 1 and 3, and the config, mapping, settings and doctor code. Suite on the untouched branch: 3840 passed, 1 skipped.
  ES-DE 5 and 7 aren't running; told "Obtainium 2" which files this changes (`config/validate.py` and `named_secrets` are the ones both touch).
- ~2026-12-31 23:22 CST: docs changed first (`ff968ca`).
- 2026-12-31 23:26 CST: the code worked out on a scratch copy and cut into three tasks, each of which passes the suite alone (3854, 3868, 3894
  tests); the plan carries them as diffs (`9d6e5bb`). A trial on the simulated handheld behaves as the design says.
- 2026-12-31 23:42 CST: **pre-flight** (an Opus agent on a scratch copy): the diffs apply, the counts are right, some 90 odd configs gave no traceback, and no
  value showed once looked up. It found the two defects above, three places where the docs said less than the code, and 12 of 40 broken lines
  that no test noticed. All are fixed in the plan (now 3858, 3874, 3903 tests), and the tests for the missed ones added.

## Open / blocked
