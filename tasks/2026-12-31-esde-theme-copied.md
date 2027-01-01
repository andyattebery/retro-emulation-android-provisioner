# ES-DE's theme, copied (piece 5)

## Status: In progress
Started: 2026-12-31 23:17 CST · Updated: 2026-12-31 23:25 CST
Docs first, then the plan.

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

## Open / blocked

- On a handheld, and not done here: the two device checks of the design for this piece.
