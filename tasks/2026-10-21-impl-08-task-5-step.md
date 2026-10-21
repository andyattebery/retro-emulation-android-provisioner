# impl-08 Task 5: the settings step

## Status: Done
Started: 2026-10-21 01:07 CDT · Updated: 2026-10-21 08:47 CDT
`SettingsStep` built and in `default_steps`; 1041 passed, 1 skipped on 3.13 and 3.11; committed on the branch.

## Goal

`SettingsStep` in `src/reap/settings/step.py`, assembled from Tasks 1–4 (formats, wanted, controller, places,
access), with the two `state.json` sections (`settings`, `places`) and the originals folder, placed in
`pipeline.default_steps` between cores and the Obtainium import. Brief:
`.superpowers/sdd/impl-08-settings-step/task-5-brief.md`; plan `plans/2026-10-20-impl-08-settings-step.md` Task 5.

Carried rulings (from the dispatch): `storage=run.values["device"]["storage"]` everywhere; the no-switch note once;
one note per app (dedupe, first occurrence kept) and a per-app cache of `exists` and located places; two minors
(`absolute()` strips a trailing slash from `storage`; `AdbDevice.read` checks `[ -f ] && [ -r ]`).

## Decisions

- **`AdbDevice.read` with `[ -f ] && [ -r ]`** (carried ruling): a file that is there but unreadable also raises
  `MissingFile`, so the step tells the two apart with `exists` (cached) and makes the unreadable one that file's
  problem, never "absent" (absent would plan every key and let apply write over a file it never read).
- **One system-files note per app:** `places.system_files(app, located)` builds it (each folder once, joined), and
  `move` uses it for one place; the step calls `move` and joins the places whose move gave that note. Keeps the
  phrase in one module. `SYSTEM_PURPOSES` names `bios`/`firmware` once.
- **Plan lines at columns 16/30** (the pre-flight's M8 ruling) rather than the brief's test strings, which were
  written at 14/28 before the ruling: `retroarch.cfg` is followed by 4 spaces, `fake.ini` by 9.
- **`step.py` split at 471 lines** (the dispatch's ~400): `settings/files.py` holds the file mechanics (`Reads`, the
  per-app cache of exists/located/Documents; `same`, design decision 6's compare; `rewrite`, one file's write with
  its original, tmp + `mv` and read-back; `FileWork`). `step.py` keeps the orchestration and the one wait (`sleep`
  must stay `reap.settings.step.sleep`), now 384 lines.
- **A first-run launch happens before any write of that app**, not when the loop reaches the missing file: an app
  started after reap wrote one of its files could rewrite it on close.
- **`AppWork.folders` drives the `mkdir -p`s** (each folder once); an instruction whose folder failed gets the failed
  outcome. `changes` counts instructions only, since every folder comes from an instruction.
- **Apply skips an app with no files, instructions or found places**; for the rest it recomputes from the device
  and reports the recomputed problems as failed outcomes (a file the plan wrote that now can't be read must not
  vanish silently).
- **`MissingFile` and `FormatError` while writing fail that file only**; any other `DeviceError` fails the file,
  marks the app's other files and the remaining apps `NOT_ATTEMPTED`, and the step returns (cores pattern).
- **`device.storage` normalised with `rstrip("/")` once in `_work`:** a trailing slash put `//` into every place path
  (`/storage/1234-ABCD//RetroArch/saves`), found by a sweep of every shipped mapping on four models; test added.
- **Small text choices beyond the brief:** instruction outcomes read `"<app>: <text>"` (by-hand route texts don't
  name the app); `wrote 1 key` in the singular.

## Progress

- 2026-10-21 01:07 CDT: baseline 1017 passed, 1 skipped.
- 2026-10-21 01:12 CDT: state records (RED 2 failed → GREEN 6 passed). The two carried minors (RED 2 failed →
  GREEN 36 passed in test_adb + test_settings_places).
- 2026-10-21 01:20 CDT: `places.system_files` + `SYSTEM_PURPOSES` (a refactor of move's note; test added, passes).
- 2026-10-21 01:22 CDT: step tests written: collection ImportError (RED); pipeline order test failed (RED).
- 2026-10-21 01:25 CDT: `step.py`, conftest sleep fixture, `default_steps`: 25 passed after fixing three test-side
  mistakes (APK dir not made, a fake app with no modifier skips its hotkeys, a handler shadowed by an equal prefix).
  `InstallingDevice` quiet answers and the cores lost-device line: full suite 1036 passed.
- 2026-10-21 01:27 CDT: `test_adding_a_setting` planned-and-written test (passes on the built step); architecture
  rows.
- 2026-10-21 01:31 CDT: split into `files.py`; launch-first; sweep of 56 cases (7 mappings × 4 models × installed or
  not) found the trailing-slash `//` (RED → GREEN). Both Pythons: 1038 passed, 1 skipped.
- 2026-10-21 08:47 CDT: self-review found three brief paths without a test (the not-installed outcome, a failed
  `mkdir`, the build and version notes); tests added, passing on the code as written. Both Pythons: 1041 passed,
  1 skipped. The commit amended to hold them (still one commit, the brief's subject).

## Open / blocked

- **`AppContext.storage` is `device.storage`, per the carried ruling, and places.py uses it for the `shared` and
  `app_external` bases.** On a device whose `device.storage` is an SD card, RetroArch's data and `retroarch.cfg` are
  looked for under `/storage/<sd>/…` (sweep: DMG with `/storage/1234-ABCD`), where Android keeps `Android/data` and
  shared storage on the primary volume. Waits on a ruling: likely `AppContext.storage` should be the primary volume,
  with `device.storage` only for your folders.
