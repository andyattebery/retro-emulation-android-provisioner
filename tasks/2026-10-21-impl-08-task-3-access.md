# impl-08 task 3: storage access, from the APK and the device; grants from the APK

## Status: Done
Started: 2026-10-21 00:05 CDT · Updated: 2026-10-21 00:33 CDT
Built and committed with the brief's subject. The controller's rulings on concerns 1–4 are in a second commit, and
the task review's fixes in a third. 991 passed, 1 skipped on 3.13 and 3.11.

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
- `read`'s `granted` is judged per model, as `predict` does: legacy → READ and WRITE granted; all_files → the
  MANAGE op `allow`; scoped → False. This is the controller's ruling 2. I first built the brief's literal union
  (both permissions, or the op, whatever the model). It said an all_files app with READ and WRITE granted but no op
  could write the SD card.
- `read` works out the model from dumpsys first. It asks `LEGACY_STORAGE` only when that gives scoped, so legacy
  and all_files never ask. It asks the MANAGE op only for all_files.
- If dumpsys has no `targetSdk=` (real devices always print it), `read` counts the app as targeting the device's own
  SDK. That is scoped on SDK 30 and above, so `read` claims no path access the device doesn't show. Ruling 3
  accepted this as reap's choice, and the code comment says so.
- `storage_model` follows Android, per ruling 1:
  - SDK 28 and lower: every app has legacy storage, and there is never all-files access;
  - SDK 29: the target decides (target 28 or lower → legacy, 29 with the flag → legacy, otherwise scoped), and there
    is no all-files access;
  - SDK 30 and above: MANAGE requested → all_files, otherwise the same target rule.

  The brief said "device below 30 → legacy", which made every app legacy on Android 10. Android 10 does enforce
  scoped storage on apps that target 29 or higher without the flag.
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
- 2026-10-21 00:17 CDT: full suite 986 passed, 1 skipped on 3.13 and on `--isolated --python 3.11`. Committed
  `7f26958`.
- 2026-10-21 00:20 CDT: rulings 1 and 2 from the controller. Tests first. I fixed the pinned
  `(33, False, False, 29)` assertion to the SDK 28 device and added four tests: SDK 28 and lower, SDK 29, an
  all_files app with both permissions granted but no op (not granted), and SDK 29 asking the legacy op of an app
  that requests MANAGE. RED: 4 failed. GREEN: `tests/test_access.py tests/test_grants.py` 17 passed.
- 2026-10-21 00:21 CDT: full suite 990 passed, 1 skipped on 3.13 and 3.11. Committed `0bbd26d`.
- 2026-10-21 00:31 CDT: task review fixes.
  - The uid now comes from `userId=` or `appId=`. Nothing in the repo settles which one Android 13+ prints, and a
    miss would quietly skip Task 5's grant-table read. RED: the new appId test failed (`None == 10234`).
  - `test_read_takes_the_device_over_the_apk` no longer scripts the MANAGE op. FakeDevice fails on any command it
    has no handler for, so the test now proves the op isn't asked.
  - `op_allowed` in `reap.access` is now public. `reap.install.grants._in_place` uses it for app ops, and
    `package_info(...).granted` for permissions, instead of its own two regexes.
  - The grants test's dumpsys fixture gained a `versionName=` line. Without it `package_info` gives None, as it
    does for any dumpsys without that line.
  - Renamed this file from `2026-10-20-…` to the date the task started.
- 2026-10-21 00:33 CDT: `tests/test_facts.py tests/test_access.py tests/test_grants.py` 30 passed. Full suite 991
  passed, 1 skipped on 3.13 and 3.11.

## Open
Nothing. Ruling 4 accepted that grants come from the plan's APK for held and newer-installed apps, because the
device is the truth at apply.
