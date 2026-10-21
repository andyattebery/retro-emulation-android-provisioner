# impl-08 task 3: storage access, from the APK and the device; grants from the APK

## Status: Done
Started: 2026-10-21 00:05 CDT · Updated: 2026-10-21 00:17 CDT
Built and committed with the brief's subject; 986 passed, 1 skipped on 3.13 and 3.11.

## Goal
Brief: `.superpowers/sdd/impl-08-settings-step/task-3-brief.md`. The APK manifest gains target SDK, permissions and
the legacy-storage flag; `dumpsys package` gains target SDK, uid, requested and granted permissions; new
`reap.access` (layer 3) predicts an app's storage access from its APK and reads it from the device; grants follow
the APK's storage model instead of a per-key table.

## Decisions
- `parse_manifest` keeps the first `manifest`, `uses-sdk` and `application` element whole (not first-wins per
  attribute across elements, as before); same result for any manifest with one of each.
- A `uses-permission` with no string name is skipped; a `maxSdkVersion` that isn't an int-typed value reads as None.
  `requestLegacyExternalStorage` counts only when it is a boolean true (`is True`), which is how aapt stores it.
- The builder emits `application` only when `legacy=True`.
- `read`'s `granted` is the brief's literal union: READ and WRITE both granted, or the MANAGE_EXTERNAL_STORAGE op
  `allow`, whatever the model. Considered: per model, as `predict` does (legacy → the permissions, all_files → the
  op, scoped → False). They differ only for an all_files app with READ and WRITE granted but no op (union says it
  writes the SD card) and a scoped app with both granted (no effect: `can_*` ignore `granted` for scoped). Kept
  the brief's text; flagged in the report.
- `read` asks `LEGACY_STORAGE` only when the app doesn't request MANAGE (all_files wins either way), and asks the
  MANAGE op only when the two permissions aren't both granted.
- `read` with no `targetSdk=` in dumpsys (real devices always print it) counts the app as targeting the device's
  SDK: scoped on 30+, so it claims no path access it can't show.
- `storage_model(…, device_sdk < 30)` → legacy is the brief's rule and its test pins it (`(33, False, False, 29)`).
  Android 10 (SDK 29) does enforce scoped storage on apps targeting 29+ without the flag; flagged in the report.
- `test_a_permission_capped_below_the_device_is_not_requested`'s `storage_grants(apk, 33) == ()` assertion is
  added in stage 4: `storage_grants` is stage 4's work, and importing it at stage 3 would fail the whole module.
- Two extra tests the brief's rules need: `: restricted=true` in `requested`; `read` of an all-files app with its
  op allowed (all_files and granted reach both volumes).
- `storage_grants` is `predict` with every storage grant planned: all_files → the op; legacy and granted (both
  permissions asked for here) → the two permissions; else none. One source for the "capped permission" rule
  instead of a second copy in `reap.install`.
- `InstallingDevice` writes `userId=` 10000 + n for its n-th new install (the APK has no uid; Android numbers apps
  from 10000) and a `versionCode=… minSdk=… targetSdk=…` line from the APK. Still written on new installs only, as
  `versionName` was.

## Progress
- 2026-10-21 00:05 CDT: task file created; baseline per controller 972 passed, 1 skipped.
- 2026-10-21 00:10 CDT: stage 1 (APK). RED: `ImportError: cannot import name 'Permission'`. GREEN:
  `tests/test_apk_inspect.py tests/test_axml.py` 28 passed.
- 2026-10-21 00:11 CDT: stage 2 (dumpsys). RED: the two brief tests fail with `AttributeError: 'PackageInfo' object
  has no attribute 'target_sdk'`. GREEN: `tests/test_facts.py` 12 passed (one extra test for the
  `: restricted=true` suffix the brief's rule names). `requested` is the first block only, like the first-wins
  fields; `granted` is every `granted=true` line, install and runtime, every user.
- 2026-10-21 00:13 CDT: stage 3 (access). RED: `ModuleNotFoundError: No module named 'reap.access'`. GREEN:
  `tests/test_access.py tests/test_architecture.py` 10 passed. Layer-table row and module-table rows added
  (`access.py`; the apk, facts and install rows say what they now read).
- ~2026-10-21 00:15 CDT (between the 00:13 and 00:17 shell stamps): stage 4 (grants). RED: `test_grants.py` 5 failed with `TypeError: needed_grants() takes 2
  positional arguments but 3 were given`; `test_access.py` failed to import `storage_grants`. GREEN: 13 passed.
  Then the brief's two callers (`test_apps_plan.py` extra with target 28 and both permissions, `facts.sdk=33`;
  `test_plan_apply_commands.py` RetroArch APK) and `InstallingDevice`. Flipped every byte of a manifest with
  permissions and the legacy flag (scratch script, both string encodings): no exception but `ApkError`.
- 2026-10-21 00:17 CDT: full suite 986 passed, 1 skipped on 3.13 and on `--isolated --python 3.11`.

## Open
For the controller (in the report's concerns), not blocking:
- `storage_model` gives legacy for every app on a device below SDK 30, as the brief rules; on Android 10 (SDK 29)
  an app targeting 29+ without the flag is scoped. Same family: an all_files app on a device below 30 gets the
  MANAGE_EXTERNAL_STORAGE op planned, which doesn't exist there. The target models are all SDK 33+.
- `read`'s `granted` union vs per model (see Decisions).
- Grants come from the plan's APK, which for `update available` (held) and `newer installed` isn't the installed
  copy; a model change between versions would plan from the wrong one. `_in_place` still asks the device.
