# impl-08 Task 5: the settings step

## Status: Done
Started: 2026-10-21 01:07 CDT · Updated: 2026-10-21 09:10 CDT
`SettingsStep` built and in `default_steps`, the SD-card fix and the review's minors in; 1047 passed, 1 skipped on
3.13 and 3.11.

## Goal

`SettingsStep` in `src/reap/settings/step.py`, assembled from Tasks 1–4 (formats, wanted, controller, places,
access), with the two `state.json` sections (`settings`, `places`) and the originals folder, placed in
`pipeline.default_steps` between cores and the Obtainium import. Brief:
`.superpowers/sdd/impl-08-settings-step/task-5-brief.md`; plan `plans/2026-10-20-impl-08-settings-step.md` Task 5.

Carried rulings (from the dispatch): `storage=run.values["device"]["storage"]` for `app_wanted` and `absolute`; the
no-switch note once; one note per app (dedupe, first occurrence kept) and a per-app cache of `exists` and located
places; two minors (`absolute()` strips a trailing slash from `storage`; `AdbDevice.read` checks `[ -f ] && [ -r ]`).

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
  its original, tmp + `mv` and a byte read-back; `FileWork`). `step.py` keeps the orchestration and the one wait
  (`sleep` must stay `reap.settings.step.sleep`): 409 lines after the review round, `files.py` 121.
- **Two roots, ruled by the coordinator (2026-10-21):** the app's own bases (`app_external`, `shared`) are on the
  primary volume (`places.PRIMARY`); `device.storage` resolves only your folders, through `absolute`. The earlier
  "same storage for AppContext" ruling put RetroArch's `retroarch.cfg` on the SD card when `device.storage` was one
  (found by the sweep's DMG case). `AppContext.storage` was then read by nothing, so the review round removed it.
- **A trailing slash on `device.storage`** put `//` into every place path (`/storage/1234-ABCD//RetroArch/saves`;
  the sweep). The two-roots fix and `absolute`'s own `rstrip` cover it, so the step's extra `rstrip` went.
- **A first-run launch happens before any write of that app**, not when the loop reaches the missing file: an app
  started after reap wrote one of its files could rewrite it on close.
- **Apply's scope is the plan's** (review round): the recompute decides the values, the plan decides which apps,
  files and instructions (by label) are touched. A file or instruction the recompute newly wants gets one failed
  outcome, "…: not in the plan; run plan again", and nothing on the device. An app with no planned work is skipped.
- **Read-back compares bytes** (review round): the file must read back as the bytes pushed; a difference names the
  first managed key that differs, or `bytes differ`.
- **Secret keys print `(secret)`** on both sides of a set line (review round), from `find_key(...).secret`.
- **The warning names only apps apply will close** (review round): a present file, or a first-run launch. An app
  whose only files wait for a first run that needs you closes nothing.
- **`AppWork.folders` drives the `mkdir -p`s** (each folder once); an instruction whose folder failed gets the failed
  outcome. `changes` counts files and instructions.
- **Errors in apply:** the recomputed problems are failed outcomes. `MissingFile` and `FormatError` while writing fail
  that file only. Any other `DeviceError` fails the file and marks the app's other files, its unlisted instructions
  and the remaining apps `NOT_ATTEMPTED`, and the step returns (the cores pattern).
- **Small text choices beyond the brief:** instruction outcomes read `"<app>: <text>"` (by-hand route texts don't
  name the app); `wrote 1 key` in the singular. `places.DATA_FOLDER` names the data place's label once.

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
- 2026-10-21 08:51 CDT: the two-roots fix (`places._base` on `PRIMARY`; the docstring says which paths each root
  serves). Test: `device.storage: /storage/1234-ABCD`, `retroarch.cfg` still found under
  `/storage/emulated/0/Android/data/…`, `savefile_directory` written as `/storage/1234-ABCD/Save Files` (an all-files
  RetroArch; a legacy one can't write the SD card). RED → GREEN. Both Pythons: 1042 passed, 1 skipped. `d4c5cf1`.
- 2026-10-21 09:10 CDT: the review's minors: scope, byte read-back, `(secret)`, the warning, lost-device
  instructions, `AppContext.storage` removed, `DATA_FOLDER`, the step's `rstrip` dropped. Five tests RED first
  (bytes, the warning, the lost device's instruction, the scope, the secret) → GREEN; one more for instructions the
  plan didn't list (written after the code). Covering files 53 passed; both Pythons 1047 passed, 1 skipped.

## Open / blocked

- **PPSSPP's `reviewed.version` is `v1.20.4`**; the installed app's `versionName` is likely `1.20.4`, which would
  give the "newer than its mapping" note on every plan. A device check on the Nova settles it; the controller adds
  the backlog line at the run's end.
