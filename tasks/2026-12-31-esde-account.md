# ES-DE's account (piece 2 of the ES-DE settings design)

## Status: Done
Started: 2026-12-31 23:17 CST · Updated: 2027-01-01 00:03 CST
Built, reviewed and fixed on `claude/focused-knuth-d32a7d`; the orchestration session merges it. No handheld has shown it (check 79).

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
- **No part is written where the app's own key that stands for one can't be had** (the pre-flight's) **or says `none`** (the review's): the device
  would hold one account's user name and another's password. The design says only that the app's own key wins.
- **The app's own key is written even where the account's other part can't be had.** It is a key you named by itself, and the problem line and
  exit 1 say what is missing.
- **The parts of an account are pooled over the mappings.** With one app per account it makes no difference; the backlog has it for the second.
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
- ~2026-12-31 23:55 CST: **built** by one Opus agent, three commits (`884bd1d`, `04b2469`, `f8bea21`), each equal to the plan's diff.
- 2027-01-01 00:03 CST: **reviewed** by a fresh Opus agent, given the design and the branch and not this file. It broke an `apply` at each of its device calls in
  five setups (refused, lost, interrupted), tried 59,090 broken `accounts:` blocks and 952 broken `secrets.yaml` files, and 80 combinations of an
  account and a raw key: neither part showed anywhere it mustn't. What it found, and what became of it:
  1. a raw `none` over one part left the other part written, so half an account: fixed;
  2. the app's own key written where the account's other part can't be had: kept, and the docs say so;
  3. a copy that `--move-files` carries along, and a tab in ES-DE's file, both from before this piece: in the backlog;
  4. a key that changed on the device between `plan` and `apply` is written unlisted: in the backlog already, from the theme;
  5. three sentences in `writing.md` and the design's sample problem line: mended.
  After the fixes 22 lines of the new code were broken one at a time, and the tests notice each. Both suites: 3906 passed, 1 skipped.
- 2027-01-01 00:03 CST: **`reap plan`, `apply`, `plan` and `config show` through the real command line** on the simulated handheld, made-up values:

  | the device, the config | `plan` | `apply` | afterwards |
  |---|---|---|---|
  | no account, both parts | both keys `(absent) -> (secret)`, exit 2 | writes 2 keys, exit 0 | a second `plan` says nothing to do |
  | the same account | nothing to do, exit 0 | nothing to do | the file unchanged |
  | another account | both keys `(another) -> (secret)`, exit 2 | writes 2 keys, exit 0 | nothing to do; none of the old account in the file |
  | another, and only a user name in the config | refused: needs password too, exit 1 | the same, and so `config show` | the file unchanged |
  | another, and a password `secrets.yaml` hasn't got | the problem names the part and where reap looked, exit 1 | writes neither, exit 1 | the file unchanged |
  | another, and `none` for both | nothing to do, exit 0 | nothing to do | the file unchanged |
  | a password typed into `config.yaml` | refused, with where it goes, exit 1 | the same | the file unchanged |

  `config show` prints the names (`secret:…`, `env:…`) and never a value. No run left either account in what it printed, in a command to the device or in `var/`.

## Review of the whole (end of the run)

- **Names:** `accounts`, an account's `part`, `accounts.<name>.<part>` are the same words in the config, the mapping, the code, its messages and the docs.
- **Structure:** the mapping's block is in `reap.appdata`, its check as the config loads in `reap.config.validate`, the device part in `settings/accounts.py`. No
  code names ES-DE or ScreenScraper.
- **Leftovers:** one backlog line is trimmed (its ES-DE check is now check 79), five are added under "From ES-DE's account". Kept as they are: the
  RetroAchievements account (its own design), and whether ES-DE's setup keeps a settings file made before it (a device's to show).
- **Goal:** row 2 of the design's build order is met, and nothing of pieces 4 to 7 is built.

## Open / blocked

- On a handheld, and not done here: check 79 in `docs/topics/devices.md`.
- Not seen: a real password manager, Windows, how ES-DE itself saves the two keys.
