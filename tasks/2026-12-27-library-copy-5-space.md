# Library copy, piece 5: space

## Status: In progress
Started: 2026-12-27 00:33 CST · Updated: 2026-12-27 01:01 CST
Built; the independent review is next.

## Goal
Row 5 of `plans/2026-12-25-library-copy-design.md`, and only it: the lines for what doesn't fit, `systems.<system>.library.set`,
`library.artwork` and ES-DE's `MediaDirectory`. Built against `tasks/2026-12-26-copy-library-interface.md`.

## What pieces 2 to 4 built already
- `library.keep_free` per storage: in the config, on the tool's command line, checked in its report, and in `room`. Nothing to add.
- The arithmetic (`library/check.py`, `room`), the games' problem line and the artwork's warning, artwork waiting for games on its storage.
- Where ES-DE's artwork folder is, by the design's order (`settings/artwork.py`), no artwork without ES-DE, and the note where the tool's folder
  is another.
- The report's `sets` are read and nothing uses them. `tool.arguments` passes `--esde-dir` and no `--rom-variant`.

## Decisions
- **One problem line for games that don't fit,** with the largest systems in it, as the design's "Space" says. Its example has them in a note after the
  problem, but `plan` prints a step's notes before its problems, so the note would come first.
- **Three systems named, up to six** where three don't come to what is lacking: with 41 systems short by hundreds of GB, three would mean a round of
  `plan` for each three.
- **The size named is what is still to copy,** with the whole beside it where part is there: that is what the arithmetic counts. The other sets' sizes are whole, since
  the report has no other number for them.
- **`set: none` leaves the system's artwork out too:** the design asks about games and artwork in one report, with one list of systems, and says so.
- **The `library games` step points ES-DE at the folder, before its copies, and only where the artwork is about to be copied or is there already.** The plan had
  the settings step write the key beside the app's others. Tried by running, that hid the artwork ES-DE had whenever none came: it doesn't fit, waits for the
  games, or the library can't be reached; the settings step plans before the report that says so. The settings step still works the change out and writes it
  (`SettingsStep.point_artwork`), so closing ES-DE, the original kept and the read-back are the same code.
- **Before the games, not between games and artwork:** it closes ES-DE, which you may be using hours later.
- **While ES-DE's data folder is still to be picked the artwork waits:** its settings file is another one after the pick, and `--move-files` moves the old one.
- **A `MediaDirectory` under `apps.esde.raw` beats `library.artwork`,** with a note, as raw beats a setting. Where that key couldn't be written the artwork isn't copied.
- **No card, or two, is a note and not a problem that stops the device,** unlike `card:` in a folder (piece 6): only the artwork needs it, and it is optional.
- **The old folder's items get a warning** ("reap never moves artwork"). ES-DE's data folder moved by `--move-files` still takes a `downloaded_media` in it along: that
  is the data folder's move, asked for by you, and was so before.
- **The backlog's old-set line is settled with a note,** only where the games don't fit and part of the chosen sets is on the device already. reap still doesn't call
  `leftovers`, as the design says; the note names it.
- **The card is found by piece 6's `card_root`.** Its `src/` and `tests/` changes are taken over as they are at `f843a5c`, since that branch merges first.

## Progress
- 2026-12-27 00:35 CST: read the design, the interface, copy-library's `docs/report.md`, the earlier pieces' records and code. Told "Library copy 6" the
  files this piece changes, and asked for one shared way to find the card.
- 2026-12-27 00:47 CST: docs written. The code is drafted in a scratch copy, tests with it: 3,613 passed, 1 skipped, on 3.13 and 3.11.
- ~2026-12-27 00:50 CST: `plans/2026-12-27-library-copy-5-space.md` written from the draft. Pre-flight: a script applied the plan's own blocks to a fresh copy, task by
  task. Each task's tests failed before its code and passed after; the result is the draft, file for file.
- 2026-12-27 01:01 CST: an Opus subagent built the three tasks as written (`e1cf989`, `d200879`, `31b9a69`) and tried them by running. It found the fault above, a false failure with
  `--move-files`, artwork copied after a raw key failed, and a hint that forgot system files that don't fit. All fixed, tests with them. Then piece 6's code was taken
  over: 3,652 passed, 1 skipped, on 3.13 and 3.11.

## Open / blocked
