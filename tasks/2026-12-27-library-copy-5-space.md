# Library copy, piece 5: space

## Status: In progress
Started: 2026-12-27 00:33 CST · Updated: 2026-12-27 00:47 CST
Docs are written and the code is drafted in a scratch copy; the plan is next.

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
- **`library.artwork` is a key change of the settings step,** put beside the app's other keys: closing ES-DE, the folder made first, the original kept and the
  read-back come with it. A `MediaDirectory` under `apps.esde.raw` beats it with a note, as raw beats a setting.
- **`apply` reads the key back before the artwork's copy starts:** where the settings step couldn't write it, the tool would fill a folder ES-DE doesn't look in.
- **No card, or two, is a note and not a problem that stops the device,** unlike `card:` in a folder (piece 6): only the artwork needs it, and it is optional.
- **The old folder's items get the warning a ROM folder's do** ("reap never moves artwork"), and `--move-files` changes nothing for them: the design's rule.
- **Only in a run that copies artwork:** with `--no-library`, or no `artwork` in `library.copy`, pointing ES-DE at a folder nothing fills would hide what it has.
- **The backlog's old-set line is settled with a note,** only where the games don't fit and part of the chosen sets is on the device already. reap still doesn't call
  `leftovers`, as the design says; the note names it.
- **The card is found by piece 6's `removable_volumes`,** taken over as its branch has it (`1e5b179`), so the two branches agree on it.

## Progress
- 2026-12-27 00:35 CST: read the design, the interface, copy-library's `docs/report.md`, the earlier pieces' records and code. Told "Library copy 6" the
  files this piece changes, and asked for one shared way to find the card.
- 2026-12-27 00:47 CST: docs written. The code is drafted in a scratch copy, tests with it: 3,613 passed, 1 skipped, on 3.13 and 3.11.

## Open / blocked
