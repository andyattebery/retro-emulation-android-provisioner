# What reap's tests catch, and which could go

## Status: In progress
Started: 2026-12-22 18:30 CST · Updated: 2026-12-22 18:36 CST
The 45 faults are listed. None has been run yet.

## Goal
Find out how much of reap's test suite would notice a real fault, and which tests could be removed. One measurement, one
report. No tests added, none deleted, no tool kept.

## Decisions
- **35 places drawn at random, by package in proportion to code lines** (seed 20261222), so neither my idea of what's
  tested nor the tests themselves chose them. The fault is the most likely slip at the drawn line, or at the nearest
  statement of the same function where that line can't hold one.
- **10 more chosen by harm**, H1 to H10: what features 7, 10 and 14 of `docs/spec.md` promise. They're counted apart, so
  they don't bend the rate.
- **Listed and committed before any ran.**
- Each fault runs in its own copy of `97582d4` outside the checkout, walled off from adb, the network and the checkouts
  by a macOS sandbox. Python 3.13 only.

## The faults

Paths are under `src/reap/`.

| id | place | the fault | caught by |
|---|---|---|---|
| D01 | `scan/apps/retroarch.py:510` | refusal skipped: a gradle block that never closes is taken to the end of the file | not run yet |
| D02 | `scan/apps/dolphin.py:874` | check dropped: that a picked ROM folder still goes in the ISO paths | not run yet |
| D03 | `scan/apps/armsx2.py:311` | off by one: a 1-based line used as 0-based, so a function's lines start one early | not run yet |
| D04 | `scan/apps/esde.py:233` | wrong variable: the data folder is reported at the ROM folder's line | not run yet |
| D05 | `scan/apps/retroarch.py:322` | wrong key: a digital remap key is named `_stk_` instead of `_key_` | not run yet |
| D06 | `scan/apps/dolphin.py:488` | `partition` for `rpartition`: an enum type with no `::` gets an empty name | not run yet |
| D07 | `scan/apps/ppsspp.py:416` | check dropped: how PPSSPP reads a touch position whose section is missing | not run yet |
| D08 | `scan/apps/armsx2.py:354` | wrong path: save states in `savestates`, not `sstates` | not run yet |
| D09 | `scan/apps/dolphin.py:621` | off by one: the first setting of each Kotlin enum is stepped over | not run yet |
| D10 | `scan/apps/melondsfamily.py:276` | refusal skipped: a BIOS folder no screen picks is recorded as picked | not run yet |
| D11 | `scan/apps/dolphin.py:601` | `match` for `search`: the sweep for settings in unread files looks only at a file's first characters | not run yet |
| D12 | `scan/apps/retroarch.py:355` | the storage switch's names are looked for in the whole file, not in the switch | not run yet |
| D13 | `settings/step.py:140` | inverted condition: `plan` prints a move without --move-files, and the warning with it | not run yet |
| D14 | `settings/formats.py:189` | dropped row: an INI section header with no keys under it isn't seen | not run yet |
| D15 | `settings/files.py:180` | wrong variable: the old bytes are pushed instead of the new ones | not run yet |
| D16 | `settings/step.py:415` | inverted condition: `apply` checks a moving folder against this app's plan only, not the other apps' | not run yet |
| D17 | `settings/wanted.py:149` | wrong note: a value reap can't encode is reported as `no key for it` | not run yet |
| D18 | `appdata/scan.py:327` | refusal skipped: a place kept beside the ROMs in an app with no ROM folder | not run yet |
| D19 | `appdata/mapping.py:435` | `and` for `or`: a by-hand mapping that also has routes is accepted | not run yet |
| D20 | `appdata/mapping.py:289` | a block's name left out of the list a mapping may use (`emulator`) | not run yet |
| D21 | `appdata/controller.py:210` | missing guard: writing out a model with no controller switch | not run yet |
| D22 | `scan/cli.py:105` | wrong path: an accepted core's facts are written to data/apps/ | not run yet |
| D23 | `scan/cli.py:53` | `cores accept` takes its core as a list, copied from `cores scan` | not run yet |
| D24 | `scan/models.py:566` | wrong key: the probe reads the `system` settings table three times, never `secure` or `global` | not run yet |
| D25 | `scan/cli.py:300` | refusal skipped: `folders import` prints the problems and imports anyway | not run yet |
| D26 | `config/validate.py:339` | wrong exception caught: a bad `controller:` block in config.yaml ends in a traceback | not run yet |
| D27 | `config/validate.py:288` | refusal skipped: `data_folder` for an app reap has no scan of | not run yet |
| D28 | `pack/settings.py:26` | wrong key: `reverseSort` missing from what an intermediate link may set | not run yet |
| D29 | `pack/links.py:118` | inverted condition: links are filtered by the entry's pattern only when it has none | not run yet |
| D30 | `install/apply.py:59` | check dropped: whether the device is still there after an install fails without a code | not run yet |
| D31 | `state.py:49` | swapped arguments: an installed app's package and key change places in state.json | not run yet |
| D32 | `commands/plan_apply.py:59` | dropped output: `apply` doesn't print what it did | not run yet |
| D33 | `device/adb.py:58` | inverted condition: a failed install gives no failure code | not run yet |
| D34 | `cores/plan.py:64` | inverted condition: a core already installed is installed again on every run | not run yet |
| D35 | `apk/axml.py:55` | wrong shift: a manifest string of 128 bytes or more is read at the wrong length | not run yet |
| H1 | `settings/files.py:195` | missing read-back: a settings file isn't read again after it's written | not run yet |
| H2 | `settings/files.py:170` | check dropped: the kept copy of your original file is overwritten on every write | not run yet |
| H3 | `settings/moving.py:271` | refusal skipped: --move-files moves a file over one already in the new folder | not run yet |
| H4 | `settings/step.py:191` | too narrow: `plan` checks a moving folder against this app's places only, not every app's | not run yet |
| H5 | `install/plan.py:74` | refusal skipped: an app signed by someone else is planned as an upgrade | not run yet |
| H6 | `cores/fetch.py:56` | refusal skipped: a core whose checksum doesn't match is installed | not run yet |
| H7 | `net.py:60` | inverted condition: your GitHub token goes along to another host on a redirect | not run yet |
| H8 | `settings/controller.py:58` | missing read-back: the controller mode is reported as set without asking the device | not run yet |
| H9 | `settings/step.py:502` | dropped step: the app isn't closed before its settings are written | not run yet |
| H10 | `settings/step.py:463` | dropped write: a by-hand instruction isn't recorded as listed | not run yet |

## Progress
- 2026-12-22 18:35 CST: read `CLAUDE.md`, `docs/spec.md`, `docs/architecture.md` and section 5 of the old-project survey.
  Working from `97582d4`, which is `main` as this started.
- 2026-12-22 18:36 CST: baseline in a copy: 1,780 passed, 1 skipped (the live network test). The suite runs 95.9% of the lines
  inside functions. The 45 faults are written down; each applies once and compiles.

## Open / blocked
