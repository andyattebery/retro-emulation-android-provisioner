# WatermelonDS's two by-hand lines that couldn't be followed

## Status: Done
Started: 2027-01-01 19:12 CST · Updated: 2027-01-01 19:18 CST
Both are fixed for WatermelonDS and melonDS, on the simulated device. Not seen on a handheld.

## Goal
Findings A1 and A2 of `2027-01-01-review-before-the-device-sitting.md` (finding 3 of the dress rehearsal): `plan` and `by-hand`
ask for nothing the app can't do, and name what its screen shows.

## Decisions
- **A1, the smaller fix:** a place moved by a preference that is a choice gets a note and no instruction. The scan doesn't say which
  choice each folder is. Why: none of the three choices is a folder of yours, so knowing which is which gives nothing to ask for, and it
  would change the scan's schema, two scanners and two stored scans. No scanner or stored scan was touched.
- **The note says two things more than the review's brief.** `its saves folder`, where the saves folder isn't picked yet: the
  existing words, `a folder reap can't see`, would hide that the states are with the saves. And `unless Save state location in the
  app says otherwise`: reap can't read that preference, and with `apps.<app>.raw` setting it, the note alone would contradict the raw line.
- **Only those two apps.** The plain note for hakuX and PPSSPP keeps its words, since every other app's lines were to stay (backlog).
- **A2:** a mover's `needs` are worded by the stored label and on or off; by key and value only where the scan has no label.
- **Taking a raw `save_state_location` out again lists nothing,** where it used to bring the folder line back. Like any raw key.

## Progress
- 2027-01-01 19:12 CST — read the review, `places.py`, `raw.py`, `moving.py`, both stored scans. Only `save_state_location` and
  `use_rom_dir` are concerned, in melonDS and WatermelonDS: the one other `preference` mover, RetroArch's, is for a place with no purpose.
- 2027-01-01 19:18 CST — tests first (they fail on the old code), then the fix in `_by`. Compared `plan` and `by-hand` before and after, for the
  eleven apps with a mapping but Obtainium, each with four configs, with and without picks, twice over, and the five apps of
  `test_settings_system_files_run.py` in one run: only the two apps' lines and the counts of things to do changed.
- 2027-01-01 19:18 CST — whole suite: 4374 passed, 1 skipped, on 3.13 and on 3.11, each in four parts side by side.

| | before | after |
|---|---|---|
| A1 | `set watermelonds's save_state_location to /storage/emulated/0/Save States in the app` (by hand, for good) | a note in `plan`: `watermelonds keeps its states in its saves folder, unless Save state location in the app says otherwise`; with the saves folder picked, its path |
| A2 | `pick /storage/emulated/0/Save Files as watermelonds's saves folder; first set use_rom_dir = false in the app` | `pick /storage/emulated/0/Save Files as watermelonds's saves folder; first set Save next to ROM file = off in the app` |

## Open / blocked
- Nothing. Two lines added to `tasks/backlog.md`, both small; the two this settles are gone.
