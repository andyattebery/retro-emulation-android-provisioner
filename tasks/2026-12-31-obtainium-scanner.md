# Obtainium's scanner

## Status: In progress
Started: 2026-12-31 23:18 CST · Updated: 2027-01-01 00:06 CST
Built, reviewed twice and mended. The branch is ready for the orchestrator to check and merge.

## Goal

Piece 1 of `plans/2026-12-31-obtainium-settings-design.md`, and only that: `src/reap/scan/apps/obtainium.py` with readers for
Dart, a stored `obtainium.scan.json`, and the place fact `read`. Nothing a user of `reap plan` sees changes.

## Decisions

- **Keys go by the app's own names** (`github-creds`), as its import file has them. In the private file Flutter's preferences plugin puts
  `flutter.` before each; reap never touches that file, and the prefix isn't in Obtainium's source.
- **Which are secret is the source's own rule:** every key ending in `-creds`, which the export leaves out. Each password field of the
  Source-specific screen must end so, or the scan stops. One is added by hand (`SECRETS`): AppGallery's session, whose signature Obtainium's requests carry, and which the
  export has in it. The scan stops when that name goes.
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
- ~2026-12-31 23:42 CST: built from the plan by an Opus subagent (`59bfafc`, `e1ddc84`). It had four doubts, all right: "always shown" missed an `if` with braces,
  a text's default that can't be read was dropped, AppGallery's session wasn't secret, and one stray character crashed the reader.
- ~2026-12-31 23:50 CST: reviewed by a fresh subagent, on a frozen copy. The stored facts were right, all 91 keys. What it found is in the table below.
- 2026-12-31 23:54 CST: mended; 3,945 tests pass on 3.13 and on 3.11; the stored scan is accepted again, with one change, AppGallery's session now secret. My 46 upstream edits and the
  reviewer's about 50, on the real `v1.7.6`: each stops the scan or is read right, but for a value Obtainium sets itself as it starts, which `BEYOND` names.

## The review

| finding | what became of it |
|---|---|
| 1 settings reached from an extension of the provider went unseen | read, or a scanner problem; a `part` file is one too |
| 2 a question, a filter or a hiding widget on the way to the import went unseen | the last tap to the message is compared whole; the two taps before it have to do what they did and nothing first; each button has to be always there, in known widgets, out to the function that shows it. A widget that hides what that whole function shows is not seen |
| 3 "the rest stay as they are" is false: an import writes the categories again | the docs and the design's row are corrected, `addMissingCategories` is compared whole (not `setCategories`, which it calls), and piece 3 has a backlog line |
| 4 nothing tied the Source-specific screen's fields to the preferences | its form and the sources' reading of it are compared whole, and a source that reads them by a function of its own is a scanner problem. What a source lays over them afterwards is not seen |
| 5 the app list's folder, placeholder ids and entry could change unseen | compared whole, and each name of an entry has to be written once |
| 6 a crash where a file ends right after a call | mended |
| 7 `_get<T>` by itself, a helper passed on by name, a loop over keys | scanner problems; a cascade is read |
| 8 an enum kept by another number than its place | a scanner problem |
| 9 a default that depends on the device | a scanner problem: a getter's whole body has to be one the scanner knows; a value the app sets itself at its start is in `BEYOND` |
| 10 fields given by something else than a getter | a scanner problem |
| 11 another secret in the export's rule | the export is compared whole |
| 12 harmless edits that stop the scan | left, but for a key's constant in an enum's getter: each stops with a clear message, and costs a maintainer one look |

**The second look,** by another fresh subagent, 2027-01-01: no stored fact was wrong, but the first fixes had brought in a crash (`_get` with no type) and let a default by
`prefs?.getBool` through unseen, and this table said more than the code did. Both are mended, and so are the other crashes it found, a switch on a pattern, `??`, a list
changed after its bracket, and calls inside a text. The table above is as the code is now. What stays unseen is named in `BEYOND` and in `scanning.md`.

- 2027-01-01 00:06 CST: every list of edits run again on the real `v1.7.6`, both reviewers' and mine, about 200 in all. Three that matter still pass unseen, each in a function that isn't compared whole: the page's
  whole list hidden on some devices, values laid over a source's fields, and `setCategories` no longer writing.

## Open / blocked

- Backlog: the line on `applist.py`'s facts is kept and says why; two lines are new, both from reading the source here (the categories, and `useVersionCodeAsOSVersion`).
- Not verified: nothing was seen on a device. The labels are the source's English ones.
