# Library copy, piece 6: `card:` in a folder

## Status: In progress
Started: 2026-12-27 00:35 CST · Updated: 2026-12-27 00:35 CST
Docs, then the plan, then the build, on `claude/funny-swartz-63c34e`.

## Goal
Row 6 of `plans/2026-12-25-library-copy-design.md`, and only it: a folder may be written `card:ROMs`, for that folder on the device's SD
card, so one config serves several handhelds.

## Decisions
- **Which keys take it: `folders.roms` and `folders.system_files`,** under `settings` and under `apps.<app>.settings`. The design doesn't list
  the keys. This is the narrowest reading that makes its example work: they are the folders the copy tool fills.
  Refused, each with why: `folders.saves`, `folders.states` and `apps.<app>.data_folder`, which an app writes to (the design keeps saves and states on
  internal storage, and Android may keep an app from writing to a card by path), and `device.storage`, which would take the saves along. A
  whole path on a card still works for all of them, as before. Widening it is one word for each in `settings.json`.
- **The settings list says which folders take it** (`"card": true`), since settings are data and validation reads that list.
- **It is resolved once, after the tiers merge,** into the config itself. So every step, the agreement checks with the copy tool, and
  `--move-files` see a plain path, and none can forget it. `absolute` refuses a value still written with `card:`.
- **The card is asked for only when the config uses `card:`** (`sm list-volumes public`), so a config without it sends the device the same commands.
- **The card is the one mounted removable volume.** None, or more than one, stops that device's plan with the keys named. A USB
  stick with no card in is taken for the card: Android lists both alike, and the resolved path is in `plan`.
- **`plan` and `by-hand` say it in a note for each such folder,** not on every line that prints the path: a pick's text is what reap records and compares.
- **`reap pack` leaves `card:` as it is:** it uses no folder, so it needs no card.

## Progress
- 2026-12-27 00:35 CST: read the design, the earlier pieces' records, and how folders and storages are worked out. Library copy 5 was
  told which files this piece changes.

## Open / blocked
- No handheld here: that `sm list-volumes public` prints what reap reads is from Android's source as known, not seen on a device.
