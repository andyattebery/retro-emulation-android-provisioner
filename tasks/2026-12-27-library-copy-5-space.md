# Library copy, piece 5: space

## Status: Done
Started: 2026-12-27 00:33 CST · Updated: 2026-12-27 01:27 CST
Built and reviewed on `claude/brave-lederberg-f80049`; it waits for the orchestration session to merge it.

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
- **A step of its own, `library artwork`, points ES-DE at the folder, and only where the artwork is about to be copied or is there already.** Two earlier
  forms were tried by running and dropped. The settings step writing the key beside the app's others hid the artwork ES-DE had whenever none came: it
  doesn't fit, waits for the games, or the library can't be reached; that step plans before the report that says so. The last step writing it closed ES-DE after the
  Obtainium import, over the dialog you are to tap. So the report on games and artwork is asked for in the new step, whose plan holds the last step's.
- **While ES-DE's data folder is still to be picked the artwork waits:** its settings file is another one after the pick, and `--move-files` moves the old one.
- **A `MediaDirectory` under `apps.esde.raw` beats `library.artwork`,** with a note, as raw beats a setting. Where that key couldn't be written the artwork isn't copied.
- **No card, or two, is a note and not a problem that stops the device,** unlike `card:` in a folder (piece 6): only the artwork needs it, and it is optional.
- **The old folder's items get a warning** ("reap never moves artwork"). ES-DE's data folder moved by `--move-files` still takes a `downloaded_media` in it along: that
  is the data folder's move, asked for by you, and was so before.
- **The backlog's old-set line is settled with a note** wherever the games don't fit. The report can't tell whether an old set is there, so the note doesn't claim it.
  reap still doesn't call `leftovers`, as the design says; the note names it.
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
- 2026-12-27 01:25 CST: a fresh Opus review: 6,400 random runs of `plan`, `apply`, `plan` with each suggested line written and planned again, 1,000 against the code before
  this piece, 60 mutations. Fixed from it, tests with them: ES-DE closed over the import's dialog; artwork copied though reap couldn't read ES-DE's file; a false
  failure where `--move-files` had moved that file; a line suggested without room for it; the old-set note missing where no file is shared; a `MediaDirectory`
  on a card that isn't in stopped the games too. Left as it is: a raw `MediaDirectory` on an ES-DE never opened gets its artwork before ES-DE has the key, as before.
- 2026-12-27 01:25 CST: the reviewer's random check on the fixed code, 1,990 runs: what it still flags is an ES-DE whose folder pick Android's grant table doesn't show, which reap
  takes for one never opened (as before), and the check's own limits. 31 more mutations: two uncaught, both with tests now.
- 2026-12-27 01:27 CST: joined with `main` at `956b974` (piece 6 in it) in a scratch clone. Both suites there: 3,661 passed, 1 skipped, on 3.13 and 3.11. `reap-scan apps scan --reviewed`
  reproduces the stored scan for all nine apps. `reap plan` and `apply` there on the simulated device with the stand-in tool: games 15 GB too many named three systems with their sets, and
  only the system files and the artwork were copied; with a smaller set and `none` the new total fitted; artwork that didn't fit internal storage named `library.artwork: card`; with
  that line the artwork waited until ES-DE had been opened, and the next `apply` set the key and copied it to the card. A `plan` after it listed nothing for the library.

## Not verified
A real handheld (check 76), the real copy tool started by reap with `--rom-variant` or `--esde-dir sd`, Windows.

## Open / blocked
- Nothing.
