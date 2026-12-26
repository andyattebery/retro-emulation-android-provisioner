# The nine scanned apps at their newest releases

## Status: Done
Started: 2026-12-25 18:14 CST · Updated: 2026-12-25 18:31 CST
ARMSX2 is accepted at 3.0.6 and Dolphin at 2612; the other seven had no newer release. On the branch, waiting for the
orchestration session's check and merge.

## Goal
Bring reap's facts about its nine scanned apps up to each app's newest release, starting with ARMSX2 3.0.6: scan all, teach
a scanner what a release needs (a failing test first, never by loosening a check), compare, accept, and bring the mapping,
its by-hand lines and the docs along. Branch `claude/app-releases-sweep-4afd93`; the orchestration session merges.
A setting a release took away goes to the user before that app is accepted.

## What each app reported
| app | stored | newest | the first scan |
|---|---|---|---|
| ARMSX2 | 3.0.5 | 3.0.6 | scanner problem: `i18n/I18n.kt`, a third map of English texts. Five more behind it |
| Dolphin | 2609b | 2612 | scanner problem: `GraphicsSettings.cpp:200`, a setting of type `u8`. Behind it, `EmulationActivity.kt:48`: the app names hotkeys |
| ES-DE | v3.5.0 | v3.5.0 | no change |
| Flycast | v2.7 | v2.7 | no change |
| hakuX | v1.3.0 | v1.3.0 | no change |
| melonDS | 2.0.1 | 2.0.1 | no change |
| PPSSPP | v2.0.2 | v2.0.2 | no change |
| RetroArch | v1.22.2 | v1.22.2 | no change |
| WatermelonDS | 0.8.1 | 0.8.1 | no change |

## What changed in the two that moved
**ARMSX2 3.0.6** (`70413bf`): 2 New (the hotkey Turbo Buttons, with its held button), 53 Changed, none Gone or Broken. 387 keys.
- The settings are titled All Settings (the drawer's entry is still Settings), so 44 keys' `menu_path` changed, and the seven typed
  by-hand lines followed. The four display settings keep their labels and values.
- Six keys left the Renderer tab and lost their label there: `casMode` (now part of the upscaler's row, Output scaling and
  sharpening), `gsSplitChoice`, `hwAccurateAlphaTest`, and the three texture pack switches.
- `dev9ModeDns1` and `dev9ModeDns2` have new defaults. No setting of reap's uses them.
- What the scanner learned: the title's new form; the list of tabs with a filter that may leave out only tabs it names, and not
  this one; the map `PAUSE_EN`; a row that asks about a restart while a game runs, read through the function both ways save by.
  The rest are entries in `LEFT` and `SOMETIMES`, each with its reason.

**Dolphin 2612** (`66e4618`): 134 New, 1 Gone (`Core/BBDumpPort`, which no mapping uses), none Broken. 1,036 keys.
- **Hotkeys work on Android now,** in `Hotkeys.ini`: 57 of them. The mapping said there were none.
- 18 others are new: Game Boy Advance sound, the GameCube microphone, two for achievements, one graphics hack (`u8`).

## Decisions
- **The git caches are a copy** of the main checkout's `var/sources`, so nothing is fetched twice and no other thread's cache
  is written to.
- **The scanners read the new shape only,** not both: the scanner, the accept and the tests change in one commit, so no
  comparison ever needs the old one.
- **A `u8` is a plain number.** `StringUtil.h` has no `ValueToString` for one, so C++ picks the `int`'s; the wider unsigned types have
  their own, in hexadecimal.
- **Dolphin's hotkeys are by hand for now.** Writing them is the better end: the file is one adb can write. But a hotkey needs
  the pad's name in `Hotkeys.ini`, `binds.device` writes it into one file, the encoder refuses a chord, and Dolphin makes the
  file only on leaving a screen that maps a control. That is a change of the mapping's schema and the step, with a device
  check, so a plan of its own; the backlog has it. Left as it was, `plan` would say `dolphin: no hotkey keys`, which is untrue.
- **Only the hotkeys Android acts on are recorded.** Dolphin loads about a hundred from the file, and its scheduler and its Hotkeys screen
  share one list, which the scanner holds against what the scheduler does.
- **The check that stopped on any mention of a hotkey in the app is gone:** it stood for the mapping's "none". A new hotkey now
  shows as New.
- **A by-hand line that names a key now says the held button too** (`_held` in `wanted.py`); only the lines with a typed place did.

## Progress
- 2026-12-25 18:14 CST: docs and the display-plan-3 record read; the nine scans started.
- ~2026-12-25 18:20 CST: all nine reported; seven with no change.
- 2026-12-25 18:31 CST: both accepted; `reap-scan apps scan APP --reviewed` reproduces the stored scan of all nine; 2688 passed, 1 skipped
  on Python 3.13 and on 3.11. The new checks were tried by breaking each in a copy: every one that matters fails a test.

## Open / blocked
Nothing waits here. Three lines in `tasks/backlog.md`, "From the app releases sweep".
