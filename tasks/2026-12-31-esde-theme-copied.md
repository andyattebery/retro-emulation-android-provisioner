# ES-DE's theme, copied (piece 5)

## Status: Done
Started: 2026-12-31 23:17 CST · Updated: 2026-12-31 23:59 CST
Built, reviewed and fixed on `claude/zen-haslett-a5ac4b`; the orchestration session merges it. No handheld has shown it (open checks 80 and 81).

## Goal

Build piece 5, and only piece 5, of `plans/2026-12-31-esde-settings-design.md`: a theme named in `apps.esde.theme` that isn't on the
handheld is copied from `themes/` in the workspace. Piece 6 (fetched by name) isn't built here. Plan:
`plans/2026-12-31-esde-theme-copied.md`. Branch `claude/zen-haslett-a5ac4b`.

## Decisions

- **The file that describes a theme goes last in the staged folder.** ES-DE takes any folder with a `capabilities.xml` for a theme
  (`ThemeData.cpp:903-960` at v3.5.0), whatever its name, so a copy stopped part-way would be offered as `<name>.reap-tmp`. Without that file it is
  passed over.
- **`.git` at the top of the theme's folder isn't copied.** A theme got by `git clone` has one, often as large as the theme, and ES-DE has no use for
  it in this folder. So the folder is pushed entry by entry and not as one.
- **1 GB is left free, a fixed number.** The sizes are of the files alone; a card gives each file whole blocks of up to 128 KB, which is about 0.5 GB for
  4,000 files, and Android itself runs short below 500 MB. `library.keep_free` isn't used: it belongs to the library's copies, and its 10 GB would refuse
  a theme of 300 MB on a handheld with 9 GB free.
- **Free room is read with `df -k`,** of the volume's root, since the themes folder may not be there yet.
- **A link inside the theme's folder is a problem line in `plan`.** adb sends a link as a link, which shared storage can't hold. Read in adb's source
  (`client/file_sync_client.cpp`, `local_build_list` and `sync_send`, AOSP's main branch, 2026-12-31). The same file: a folder pushed onto one that is there goes inside it.
- **A folder of that name in ES-DE's `themes/` with no `capabilities.xml`** isn't a theme, and reap doesn't replace it either: a problem line says to remove
  it. In the downloader's folder such a one is passed over by ES-DE and doesn't matter.
- **With ES-DE's data folder still to be picked, the copy waits for the pick,** as the artwork's folder does; else a few hundred MB would go to a folder ES-DE
  is about to leave.
- **The staged folder is looked for on every run,** whatever the config says now, and removed with the other leftovers of a stopped run.

## Progress

- 2026-12-31 23:23 CST: read the design, its research, piece 3's plan and record, the docs and the settings step. Both suites at the start: 3840 passed, 1 skipped.
  Told "ES-DE 7" and "ES-DE 2" which files this piece changes ("ES-DE 1" is merged and idle).

- ~2026-12-31 23:33 CST: the docs are committed (`4647fa7`). The code is written and tested on a scratch clone, and the plan carries it as two diffs: 3867 passed, 1 skipped on
  both Pythons. 30 lines broken one at a time: the tests notice 29; the other, `app.theme` in `apply`'s list of apps to work on, never decides alone, since ES-DE's places are
  always found. Two lines nothing reached were taken out.

- 2026-12-31 23:46 CST: the pre-flight is back (an Opus agent, on its own clone). The plan applied and passed as written; it found two important faults and five small ones,
  each checked here and fixed in the plan, which lists them. Its check of real `sh` quoting, odd names, a card, `--move-files`, two handhelds and exit codes held up. The corrected
  code: 3873 passed, 1 skipped on both Pythons.
- Three other threads build beside this one and said which files they change: "ES-DE 2" (`settings/step.py`, `mapping.py`, `esde.yaml`, and open check 79, so this piece's are 80 and 81),
  "ES-DE 7" (one line of `settings/files.py`), "Obtainium 1" (one line of `settings/step.py`, one property in `mapping.py`). All are additions beside this piece's.

- ~2026-12-31 23:49 CST: **built** by one Opus agent, two commits (`a388306`, `a22c644`), equal to the plan's diffs byte for byte.
- 2026-12-31 23:59 CST: a fresh Opus reviewer, given the design and the branch and not this file's reasons, returned no critical or important finding and six minor ones:
  1. a theme already in the data folder you are still to pick was listed as to be copied, or as not fitting. Fixed;
  2. a second reap run during the copy takes it for a stopped one. `writing.md` says to run nothing else meanwhile; a lock is in the backlog;
  3. this file, the design's status and the backlog were behind. Done;
  4. and 5. a linked folder, a `.git` file and a leftover's room on another storage were right and untested. Each has a test now;
  6. a pick held back under `--move-files` is still named by the theme's line. Left, in the backlog: the problem beside it says why.
  Both suites after the fixes: 3876 passed, 1 skipped. 41 lines broken one at a time, 40 noticed (the other is the one above).
- 2026-12-31 23:59 CST: **`reap plan`, `apply` and `by-hand` through the real command line** on the simulated device, with a made-up theme of four files and a `.git`:

  | the device | `plan` | `apply` | afterwards |
  |---|---|---|---|
  | the theme in the workspace only | `copy theme` and two keys; exit 2; `by-hand`: nothing for you | copies, then writes 2 keys; exit 0; `.git` stays behind | the record has it, and a second `plan` says nothing to do |
  | the copy stopped by Ctrl-C | | ends; only `<name>.reap-tmp`, without `capabilities.xml`; no key written | `plan`: `remove`, `copy theme`, the keys; `apply` does all three, exit 0; then quiet |
  | the theme there already | the two keys, no copy | writes them, exit 0; the folder untouched | |
  | 1.0 GB free | a problem with the numbers, no copy and no key; exit 1 | nothing of it; exit 1 | |
  | ES-DE never opened | the install, `copy theme … once you have opened esde and it has made es_settings.xml`, the keys, the pick; exit 2 | installs, copies nothing, says what it waits for; exit 2; `by-hand`: open ES-DE once, pick the ROM folder | once opened, one `apply` copies and writes, exit 0; then quiet |

### Backlog lines on these files (the pre-flight's list, by first line at `71e64f7`)

- **Settled in part:** 202: its two theme checks are open checks 80 and 81 now; what is left is the ScreenScraper one, piece 2's.
- **Name the theme, and stay:** 196 (keys `plan` didn't list), 199 and 205 (piece 6), 527 (updating or removing a copied theme), 529 (no opting out), 537 (a settings file before the first run).
- **Left, in files this piece changes:** `settings/step.py`: 122, 124, 127, 129, 135, 146, 215, 383 (eased for a theme, whose line says what it waits for), 395, 497, 562, 565, 581, 587, 589, 591, 601,
  801, 815, 912, 1008, 1031, 1080, 1088, 1092, 1111, 1118; `settings/files.py`: 579, 596, 602, 622; `settings/kept.py`: 1109, 1124 (both hold for a theme's staged folder too);
  `settings/system_files.py`: 798, 818, 821, 842; `state.py`: 1080, 1083, 1100; `esde.yaml`: 34, 960.

## Open / blocked

- On a handheld, and not done here: open checks 80 (ES-DE lists and loads a theme adb copied into its data folder's `themes/`, and `df` prints what reap reads) and 81 (one on
  an exFAT card doesn't slow ES-DE) in `docs/topics/devices.md`. Not tried either: a real theme of some thousand files, and Windows as the computer.
- Leftovers are in `tasks/backlog.md`: one line under "Waits on a named plan", three under "Anyone, when passing".

## Summary of the finished work

- **Names:** `copy_to`, `themes_dir`, `ThemeCopy` and `copy theme` are the same words in the mapping, the code and the docs.
- **Structure:** finding and checking a theme is in `settings/theme.py`, copying it in `settings/theme_copy.py`; no code outside the scanner names ES-DE.
- **Leftovers:** none in the code. The plan's diffs are as built; the review's fixes are the commit after them.
- **Goal:** each part of row 5 is built, and nothing of pieces 2, 4, 6 and 7.
