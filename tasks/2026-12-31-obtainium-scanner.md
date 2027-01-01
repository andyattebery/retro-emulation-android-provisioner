# Obtainium's scanner

## Status: In progress
Started: 2026-12-31 23:18 CST · Updated: 2026-12-31 23:37 CST
The docs are changed and the plan (`plans/2026-12-31-obtainium-scanner.md`) is written and pre-flighted. The build is next.

## Goal

Piece 1 of `plans/2026-12-31-obtainium-settings-design.md`, and only that: `src/reap/scan/apps/obtainium.py` with readers for
Dart, a stored `obtainium.scan.json`, and the place fact `read`. Nothing a user of `reap plan` sees changes.

## Decisions

- **Keys go by the app's own names** (`github-creds`), as its import file has them. In the private file Flutter's preferences plugin puts
  `flutter.` before each; reap never touches that file, and the prefix isn't in Obtainium's source.
- **Which are secret is the source's own rule:** every key ending in `-creds`, which the export leaves out. Each password field of the
  Source-specific screen must end so, or the scan stops. No list typed by hand.
- **`read` holds three texts beside `when`:** `steps`, as the approved private-apps design has it; `says`, the message at the end, in its two
  plural forms; `confirm`, the button of the question asked first when the file would write over something. The Obtainium design has the scanner read all three.
- **The functions that carry the import are compared whole, by Dart's tokens** (`import`, `_applyImportedSettings`, `_importData`), as ARMSX2's
  copy is: a pin can't tell a call from one a new condition skips. Spacing, comments and trailing commas don't count.
- **Obtainium's mapping holds only its `reviewed` line,** which `accept` writes. The settings step would have taken the app up for it (a note whenever
  Obtainium has updated itself), and `apps.obtainium.raw` would have been accepted. So a mapping that sets nothing is passed over in both, and nothing changes for a user.

## Progress

- 2026-12-31 23:18 CST: read the design, the research, `architecture.md`, `scanning.md`'s schema, `appdata/scan.py` and the
  ARMSX2 and WatermelonDS scanners. Obtainium `v1.7.6` (`9f0bb2c`) cloned to a scratch folder for reading.
- ~2026-12-31 23:20 CST: told the two other threads that touch the scan's shared files (ES-DE 5 and 7) what this changes.
- ~2026-12-31 23:31 CST: a prototype in a scratch copy reads `v1.7.6`: 91 keys, 3 places. A separate `grep` of the source finds the same keys. All 11 settings the pack
  publishes are among them, with the types it gives them. `v1.7.4` and `v1.7.5` stop it, at the two functions that `v1.7.6` changed (`import()` and how `versionDetection` is turned off).
- 2026-12-31 23:37 CST: docs changed, plan written from the prototype and applied from its own text to a fresh copy: 3,911 tests pass on 3.13 and on 3.11.

## Open / blocked

- Backlog lines to settle or keep: the one that says `applist.py`'s facts can come from the scan, and any other that names this piece.
