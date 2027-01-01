# ES-DE's theme, selected (piece 3)

## Status: Done
Started: 2026-12-31 21:45 CST · Updated: 2026-12-31 22:26 CST
Built, reviewed and fixed on `claude/vibrant-pascal-dee0c1`; the orchestration session merges it. No handheld has shown it (checks 77 and 78).

## Goal

Build piece 3, and only piece 3, of `plans/2026-12-31-esde-settings-design.md`: `apps.esde.theme`, for a theme already on the
handheld. Pieces 4 (kept on the device), 5 (copied), 6 (fetched) and 7 (menus) are others'. Plan:
`plans/2026-12-31-esde-theme-selected.md`. Branch `claude/vibrant-pascal-dee0c1`.

## Decisions

- **The reader of `capabilities.xml` is in `reap.appdata`,** since the scanner (layer 3) and the settings step (layer 5) both
  read one, and a theme's facts are stored there too.
- **The scanner checks the words ES-DE reads in that file** (`variant`, `selectable`, …), so a release that renames one is a
  scanner problem, as for `es_settings.xml`'s writer.
- **The scan stores the folder names ES-DE passes over** (`themes-list`, and any that ends in `disabled`), which the design's
  file shape didn't have. Why: ES-DE's own downloader renames a theme to `<name>_DISABLED`, which still holds a
  `capabilities.xml`; reap would write its name, ES-DE would undo it, and `plan` would list it again on every run.
- **The scan also stores the font sizes, the aspect ratios and the changes of view ES-DE knows** (the pre-flight's findings 4 and 5). ES-DE
  passes over any other a theme declares, so reap would have written a name that does nothing. The cost: a size a later ES-DE adds is refused
  until the scanner runs on that release.
- **The theme's keys are held to the ones `plan` listed** (finding 3), where a file's other keys are held only to the planned files. Why: a
  theme arrives by a tap of yours, so what to write can change between the two runs with no change to the config.
- **All three themes of the source tree are stored,** as the design's file shape says, and only the one ES-DE falls back to is
  taken as shipped. Device check 77 says whether the other two ship too.
- **A name matches in any case,** and reap writes the folder's own spelling: ES-DE compares theme names so (`ThemeData.h:206-211`).
- **A tier that names another theme starts the choices afresh.** The design says the block merges through the tiers. Merged key
  by key, a profile that names another theme would keep the first one's variant, which the tiers have no way to unset, and get
  a problem on every run. It is what a look in `shaders:` does.
- **`copy_to` is left out of the mapping's block:** piece 5 is what reads it.
- **A choice without a `name` is refused** once the tiers have merged: nothing says which theme it is of.

## Progress

- 2026-12-31 21:45 CST: read the design, its research, the repo's docs, the settings step, the scan schema and the mapping.
- ~2026-12-31 21:52 CST: told the "secrets by name" session which files this piece changes. A scan of the reviewed release
  reproduces the stored one, and a scan of the newest (still v3.5.0) says no change, so `accept` will add the theme facts alone.
- 2026-12-31 22:04 CST: the docs are committed (`27f5485`, `eb41bd4`). The plan is written, `plans/2026-12-31-esde-theme-selected.md`: five tasks,
  each a diff taken from a scratch clone where both suites pass (3719 passed, 1 skipped). Python 3.11 refused a backslash inside an f-string's
  braces that 3.13 takes; the plan's constraints say so.
- 2026-12-31 22:14 CST: the pre-flight is back (an Opus agent, on a clone of its own). It ran the five tasks as written: 3719 passed, 1 skipped on both
  Pythons, and the scan `accept` makes is the plan's byte for byte. It found five defects, each checked against the code and ES-DE's source, and
  all are fixed in the plan, with tests:
  1. an empty `capabilities.xml`, which ES-DE takes for a theme with no choices, was refused;
  2. with the data folder moved and still to be picked, a theme in it was asked for again;
  3. a theme that came between `plan` and `apply` had its keys written though `plan` hadn't listed them;
  4. a font size or an aspect ratio ES-DE doesn't know was taken;
  5. a transition profile with only a misspelt element was taken.
  And `name` now refuses outer spaces and line breaks. Left as it is: XML that ES-DE's parser may take and Python's doesn't (a repeated
  attribute, a second root): it is a problem line that names the file, never a wrong write.
  I then broke 24 lines of the new code one at a time; the tests notice 23. The one they miss narrows the third fix to the theme's keys.
  The corrected code: 3730 passed, 1 skipped on both.

- 2026-12-31 22:26 CST: **built** by one Opus agent, five commits (`5e1f1e1` to `c28993c`), each equal to the plan's diff. Then a fresh Opus reviewer, given the
  design and the branch and not this file's reasons for the findings below, returned five. Each was checked against ES-DE's source:
  1. a variant with no `<selectable>` was taken as one you may choose; ES-DE starts a variant as not selectable (`ThemeData.h:160-163`) and a
     transition profile as selectable. Fixed, and the scanner checks both words;
  2. `writing.md` said nothing is said of the theme while the data folder is to be picked; that is so only once its files are in the new folder.
     The text is fixed;
  3. `settings.md` said a choice the theme hasn't got makes ES-DE use the theme's first, which is wrong for the aspect ratio and the transitions.
     The text is fixed;
  4. `aspect_ratio: automatic` was taken for a theme that declares no aspect ratio, where ES-DE offers and saves `none`. It is a problem line now. The
     design says the choice takes `automatic`, without this exception;
  5. this file and the backlog were behind. Done.
  Both suites after the fixes: 3739 passed, 1 skipped. `reap-scan apps scan esde` says no change, and `--reviewed` that it reproduces the stored scan.
- 2026-12-31 22:26 CST: **`reap plan`, `apply` and `by-hand` through the real command line** on the simulated device, with ES-DE in `extra-apks/` and Slate's own
  `capabilities.xml` from ES-DE's source:

  | the device | `plan` | `apply` | afterwards |
  |---|---|---|---|
  | the theme there | four keys, old -> new | writes them, exit 0 | a second `plan` says nothing to do |
  | the theme absent | the download as by hand, a note that its settings wait; exit 2 | writes nothing of it; exit 2 | once it is downloaded, `apply` writes its two keys, and `plan` is quiet |
  | `variant: withVideo` | a problem with the theme's two names; the name and the colour scheme listed; exit 1 | fails that one, writes the other two; exit 1 | the problem stays until the config is right |
  | ES-DE never opened | the install, the ROM folder to pick and the download; exit 2 | installs, asks you to open ES-DE once; exit 2 | with the folders chosen and the theme downloaded, one `apply` writes both keys |
  | no ES-DE, none to install | nothing to do | nothing to do | |

### Backlog lines on these files (the pre-flight's list, by line at `395e85b`)

- **Settled, and leave:** 199-200 (piece 3's own reminder), 696-697 (the themes folder recorded only in a task file), and of 201-203 the check of which
  themes are on a handheld, now check 77.
- **Left, and this piece touches the same spot:** 301 (19 deferred scanner minors "at the next accept": this accept adds the theme facts alone), 391 (ES-DE's own
  `#if` reader), 877 (`compare.py` lists its fields by hand), 71 (`accept --reviewed`), 588 (a lost device caught as a note), 384 (keys listed with no word
  that they wait for a first run).
- **Left, in files this piece changes:** `settings/step.py`: 122, 124, 127, 129, 135, 146, 214, 396, 498, 561, 580, 586, 590, 600, 802, 816, 913, 1009, 1034, 1083,
  1091, 1095; `config/validate.py`: 156, 550, 567, 636, 1067; `scan/compare.py`: 78, 282, 706; `appdata/`: 564, 637, 647; `esde.yaml`: 34, 961; ES-DE in
  general: 46, 81, 204, 222, 224, 277, 528, 532, 534, 536, 693.

## Open / blocked

- On a handheld, and not done here: checks 77 (a read: which themes folders adb lists, and which themes ship) and 78 (ES-DE keeps the theme and the looks reap
  wrote) in `docs/topics/devices.md`.
- Leftovers are in `tasks/backlog.md`: two lines under "Waits on a named plan", one under "Anyone, when passing".

## Summary of the finished work

- **Names:** `theme`, `name` and the five choices are the same words in the config, the mapping, `THEME_CHOICES` and the docs.
- **Structure:** the facts and the one reader are in `reap.appdata`, the device part in `settings/theme.py`; no code outside the scanner names ES-DE.
- **Leftovers:** none in the code. The plan's diffs are as built; the review's fixes are the commit after them.
- **Goal:** each line of row 3 is built, and nothing of pieces 4 to 7.
