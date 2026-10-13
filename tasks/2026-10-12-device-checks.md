# Run impl-00: the device checks

## Status: Done
Started: 2026-10-12 15:31 CDT · Updated: 2026-10-12 16:24 CDT
Check 1 done on all four target models. Checks 2, 3, 4, 5 (the Android 13 half) and 7 done on the Nova, the test
device. Check 6 not run, check 8 deferred to the settings revision. Nothing is committed.

## Goal

Run `plans/2026-10-12-impl-00-device-checks.md` with the user at the devices: check 1 (identity) and checks 2–8
on one device of each target model (Retroid Pocket 5, Retroid Pocket Nova, AYANEO Pocket DMG, AYN Thor).

## Decisions

- **Task 1 reads only.** Tasks 2–7 install apps, grant permissions and send deep links on the user's devices.
  They need taps and eyes on the screen, so each one is confirmed with the user before it runs. Never
  uninstall or clear data (Global Constraints).
- **RetroArch must be the buildbot build; it's granted the two storage permissions with `pm grant`.**
  - The user: "its important that we use this version of retroarch and not the play store one because ...
    it builds against the old sdk so it can use the deprecated storage api to access everything".
  - Recorded as the "Storage access" section in `install.md`, the "Which RetroArch" reason in
    `retroarch.md`, and a line under spec feature 5 plus a note above the planned features.
- **Serials are recorded here, not in `docs/`.** They identify the user's own units, and this file is
  gitignored.

## Serials (from Task 1; not for committed docs)

| target model | ro.serialno | adb id |
|---|---|---|
| Retroid Pocket 5 | 2d469d9a | 2d469d9a (USB) |
| Retroid Pocket Nova | 6624e18 | 6624e18 (USB) |
| AYANEO Pocket DMG | 0023DRHB01123050 | 0023DRHB01123050 (USB) |
| AYN Thor | 4852af61 | 4852af61 (USB) |

## Progress

- 2026-10-12 15:31 CDT: task file created. adb is present, and no devices are connected.
- 2026-10-12 15:34 CDT (written then; the read was a few minutes earlier): the user connected the Nova (`adb devices -l`: `6624e18 device usb:2097152X
  product:kalama model:Retroid_Pocket_Nova device:kalama transport_id:2`). Ran Task 1 Step 2.
  - **Result:**
    - model "Retroid Pocket Nova", manufacturer Moorechip, codename kalama;
    - SoC QTI QCS8550, which is already in `snapdragon_8_gen_2`, so no chipset change;
    - board kalama; ABIs arm64-v8a,armeabi-v7a,armeabi; SDK 33 (Android 13); GLES 196610 (3.2).
  - **Recorded:**
    - `docs/topics/devices.md`: a "Recorded properties" table (Nova column, a "date read" row because the
      models are read on different days) and a "Results" table: check 1 passed; check 5 n/a (Android 13);
      check 8 n/a on the three one-screen models;
    - impl-01 Task 4 `profiles.yaml`: rp-nova `match: {model: "Retroid Pocket Nova"}`.
  - **Findings:**
    - the codename is the platform name (kalama), so it can't tell 8 Gen 2 models apart;
    - the manufacturer is the board maker;
    - `adb devices -l` replaces spaces in the model with underscores.

- 2026-10-12 15:37 CDT: read-only look at the Nova before Task 2 (Task 2 Step 1, plus versions):
  - **Installed, from the user's old setup:**
    - RetroArch 1.22.2_GIT (versionCode 1763607214, first installed 2026-09-13);
    - Obtainium 1.6.15 (23543);
    - Azahar (33755511);
    - melonDS (40) and melonDS nightly (41);
    - melonDualDS (39).
  - Asked how checks 2–7 should treat that setup. The user: "i thought you were just getting the device
    information. the nova is in some partially setup state from the old app. i can wipe it so it can be the
    test device for this new app".
  - **Decision:** stop at reading. The user wipes the Nova, and it becomes the clean test device for checks
    2–7.
  - The recorded identity stays valid after a wipe (same hardware and firmware). Re-read only if the Android
    version changes.

- 2026-10-12 15:40 CDT: the user connected the Pocket DMG.
  - At first `adb devices -l` listed nothing, though macOS saw it on USB (`ioreg`: vendor AYANEO, product
    `SG_KALAMAP-QRD…`). `adb kill-server; adb start-server` fixed it; the tip is now in impl-00 Task 1 Step 1.
  - **Result:** model "Pocket DMG", manufacturer AYANEO, codename PocketDMG; SoC QTI SG8275 (already in
    `snapdragon_8_gen_2`, so no chipset change); board kalama; same ABIs; SDK 33 (Android 13); GLES 196610.
  - **Recorded:** the DMG column in `docs/topics/devices.md`; check 1 passed; check 5 n/a (Android 13);
    impl-01 `profiles.yaml` pocket-dmg `match: {model: "Pocket DMG"}`.
  - **Correction:** the Nova note had said the codename can't tell models apart "on this platform". The DMG
    has a real codename on the same platform, so the note now says the codename isn't reliable across makers.

- 2026-10-12 15:42 CDT: the user connected the Thor. Ran Task 1 Step 2.
  - **Result:** model "AYN Thor", manufacturer AYN, codename kalama; SoC QTI QCS8550; board kalama; same ABIs;
    SDK 33 (Android 13); GLES 196610.
  - **The Thor's part number is now confirmed:** QCS8550, already in `snapdragon_8_gen_2`, so no chipset
    change. "Not yet confirmed" is replaced in the devices.md target-models table and the defaults.md chipset
    table, whose paragraph now says what was read and what is still from earlier work (the RP5's SM8250).
  - **Recorded:** the Thor column; check 1 passed; check 5 n/a (Android 13); impl-01 `profiles.yaml` thor
    `match: {model: "AYN Thor"}`.
  - **Finding:** the Nova and the Thor share the codename (kalama) and the part number (QCS8550). Only the
    model string separates them, which confirms matching built-in profiles on `model`.

- 2026-10-12 15:43 CDT: the user connected the RP5.
  - It showed `unauthorized` until the user accepted the prompt ("try again").
  - **Result:** model "Retroid Pocket 5", manufacturer Moorechip, codename kona; SoC QTI SM8250 (matches
    earlier work, in `snapdragon_865`); board kona; same ABIs; SDK 33 (Android 13); GLES 196610.
  - **Check 1 complete:** all four report `ro.soc.model`, so no `board_platforms` fallback is needed. All
    four profile match strings are in impl-01's `profiles.yaml` block. `defaults.md` and `configuration.md`
    no longer say "open check 1", and the worked example now uses `AYN Thor`.
  - **All four ran Android 13.** impl-00 Task 5's skip rule ("SDK < 34: skip the task") would also have
    dropped two things that apply from Android 12: the prompt observation, and the Obtainium half of
    check 7. Corrected:
    - Steps 2–3 run everywhere, and Steps 4–5 (ownership) only on SDK ≥ 34;
    - the check 5 row and results in `devices.md` split into "prompt: not run" and "`adb install -r`: n/a
      (Android 13)".

- 2026-10-12 15:47 CDT: the user wiped the Nova and reconnected it (`6624e18`, same serial).
  - Read only: Android 13 (SDK 33), model and SoC unchanged, so the recorded identity still holds.
  - `pm list packages -3` is empty, and there's no RetroArch or Obtainium, so the device is clean (Task 2
    Step 1).
  - Asked the user before Task 2, which changes the device.

- 2026-10-12 15:49 CDT: the user said "yes" to Task 2.
  - **Step 2 done:** downloaded stable RetroArch 1.22.2 (183,956,821 B) and the nightly Gambatte zip into
    `scratchpad/dl-task2/`. The index lists `2026-10-12 23597600 gambatte_libretro_android.so.zip`, and the
    CRC32 of the extracted `.so` is `23597600`. That confirms the CRC is over the extracted `.so`
    (`docs/topics/retroarch.md#index-and-crc`).
  - **Step 3 didn't start:** `adb: device '6624e18' not found`. The Nova was gone from both adb and USB
    (`ioreg` listed no device), so nothing was installed. Waiting for the user to reconnect.

- 2026-10-12 15:51 CDT: the Nova reconnected ("its back"); Task 2 Steps 3–6.
  - **Step 3, install:** `Success`. Stable 1.22.2 is versionCode 1763607214, versionName `1.22.2_GIT`; the
    pre-wipe RetroArch was this same build, not a nightly as I'd told the user.
  - **Step 3, grant: the documented grant doesn't apply.**
    - `appops set --uid … MANAGE_EXTERNAL_STORAGE allow` exited 0, but `appops get` (package and `--uid`)
      showed `default`. Package mode then showed "No operations".
    - `dumpsys package` shows why: the build targets SDK 28 (`PRIVATE_FLAG_REQUEST_LEGACY_EXTERNAL_STORAGE`,
      appop `LEGACY_STORAGE: allow`) and requests only `READ_EXTERNAL_STORAGE` and `WRITE_EXTERNAL_STORAGE`,
      both runtime permissions. It never requests `MANAGE_EXTERNAL_STORAGE`.
    - `pm grant` of both runtime permissions: `granted=true`.
    - **Consequence:** `docs/topics/install.md#grants`, `docs/topics/retroarch.md#procedure` step 1, impl-02
      Task 13 (`GRANTS` and `needed_grants` use appops), impl-03's fake RetroArch handlers and impl-00 Task 2
      Step 3 all assume `MANAGE_EXTERNAL_STORAGE`. They need the runtime-permission route, decided with the
      user.
  - **Step 4, first launch:** monkey, 3 s, force-stop, run device-side because the local shell blocks `sleep`.
    Waiting for the user's observation of the screen (prompt or not).
  - **Step 5, sideload: check 2 passed.** Both logcat lines appeared after one poll (about 1 s):
    `Copying /data/local/tmp/reap/gambatte_libretro_android.so to /data/user/0/com.retroarch.aarch64/cores/…`
    and `Running RetroArch with core …`. Check 3 passed too: the first launch was enough for the cores folder.
    The pushed file kept mode 0777 from the unzip, which is harmless.
  - **Step 6, cleanup:** force-stop, then `rm` the staged file; `/data/local/tmp/reap/` is empty (the folder
    stays).
  - **Recorded** in `docs/topics/devices.md` results: Nova checks 2 and 3 passed. Check 7 is pending the screen
    observation and the grant decision.

- 2026-10-12 15:52 CDT: the user, asked what they saw: "you didn't tell me to watch the device so idk".
  - I had written "watch the Nova" in the middle of my turn and run the step straight away, so there was no
    real chance to watch. The Step 4 (no prompt) and Step 5 (Gambatte starts) observations are lost.
  - **Fix:** a protocol note in impl-00's header: say what to look for, wait for "ready", run that step alone,
    then ask.
  - **Redo:** both observations are repeatable. The permissions are now granted, so a relaunch shows whether
    RetroArch starts without a prompt, and a second sideload of the same core is harmless.

- 2026-10-12 16:00 CDT: the user: "i don't understand the point of any of this. i just opened retroarch and didn't show
  any permissions dialog. and you just found out one of the key things this whole app will depend on: the
  storage api an app uses ...".
  - The revoke-and-relaunch plan was dropped. The user's own launch is the check 7 observation: no dialog. The
    sideload's screen observation is redundant, because logcat already showed `Running RetroArch with core`.
  - **Results:** Nova check 7, RetroArch half, passed with `pm grant`; the Obtainium half hasn't run.
  - **Fixed everywhere:**
    - `install.md`: the grants table; the `plan` rule (`dumpsys` `granted=true` for permissions, `appops get`
      `allow` for app ops); a new "Storage access" section (legacy, all-files, scoped, and what reap can do
      for each);
    - `retroarch.md`: "Which RetroArch" says why it's the buildbot build; Procedure step 1 is "Grant the two
      storage permissions"; the check 2 sentence now gives the result;
    - `devices.md`: the check 7 row and the result;
    - `spec.md`: feature 5 ("the build matters") and a note above the planned features;
    - impl-02 Task 13: `Grant(package, kind, name)`, with kinds "permission" (`pm grant`, in place when
      `dumpsys` shows `granted=true`) and "appop" (`appops set`); 4 tests rewritten. Task 16 uses
      `grant.name`;
    - impl-03's fake RetroArch device answers `pm grant` and lists granted permissions in `dumpsys`;
    - impl-00 Task 2 Steps 3–4.
  - **Checks:** imports 453 names, 0 problems; counts 31 of 31; links 314, 0 problems; no leftover
    all-files grant.

- 2026-10-12 16:09 CDT: the user: "do 3 and 4". The SDK check is deferred to the settings work, where each app's target SDK
  and manifest permissions get recorded per app, and the install-time check compares against that record.
  - **Task 3 (Nova):**
    - Obtainium v1.6.17. The `.sha256` is the bare lowercase hash plus `\n` (65 bytes, no file name), and it
      matches the computed `ce1aa654…08d4`.
    - Install `Success`: versionCode 23563, targetSdk 36. `appops get` shows `REQUEST_INSTALL_PACKAGES: allow`.
    - `POST_NOTIFICATIONS` is not granted, so Obtainium asks on first open.
  - **Task 4 Step 1:** pack v7.19.0. The import is 5 entries, 9,279 bytes: RetroArch (id changed to
    `com.retroarch.aarch64`) plus four track-only entries. The script is `scratchpad/build_import.py`.
  - **Task 4 Step 2:** Obtainium had never been opened, so it held no entries.
  - **Task 4 Step 3, cold start:** force-stop, then the `apps` link (`am start` exit 0).
    - On screen, in order: the notification prompt (the user allowed it), Obtainium's welcome dialog, then
      "Import apps". The link survives the first-run screens.
    - The user tapped Import.
    - RetroArch shows installed at 1.22.2, so the id change works. The four track-only entries are listed.
      Obtainium hadn't checked for updates yet.
  - **Then `obtainium://refresh`:** delivered to the running instance, but it brought up a second import dialog
    with the same JSON (the user: "it looked like the same import json as before").
    - Obtainium v1.6.17 `lib/pages/home.dart` lines 296–311 handle the launch link via `getInitialLink()`, then
      subscribe to `uriLinkStream` with a one-time `uri == initialLink` dedupe.
    - The repeat suggests the stream re-delivered the launch link and the dedupe missed it. That's a likely
      cause, not a confirmed one.
    - **Design consequence:** reap's "apps link(s), then refresh" (`docs/topics/obtainium.md#how-it-is-sent`)
      shows the import twice after a cold start. Options: drop the refresh, or open Obtainium normally before
      sending the import. Decide with the user.

- 2026-10-12 16:14 CDT: check 4's last question. After a manual pull-to-refresh, Obtainium shows RetroArch as
  "1.22.2_GIT Installed / 1.22.2 Latest" and wants to update it. That's a false update: the same APK.
  - **Root cause,** read in a local clone of Obtainium v1.6.17 (`scratchpad/obtainium-v1.6.17`):
    - `lib/utils/version_normalization.dart` `_analyze` lowercases the string, maps `_` to `-` and splits it
      into tokens. `1.22.2_GIT` becomes core `[1, 22, 2, git]`.
    - `git` isn't in `_ignorableVersionTokens` (strip, debug, release, stable, final, standard, build, signed,
      unsigned, universal, nogms). So `installedMatchesRemote("1.22.2_GIT", "1.22.2")` is false, and
      `reconcileTrackedVersion` doesn't collapse the two.
    - `lib/services/version_service.dart` `isAppUpdateable`: installed is not equal to latest, so it's
      updateable.
  - **Things reap can't use:**
    - Import (`apps_provider_import_export.dart` about line 196) always sets
      `installedVersion = realInstalledVersionOf(...)`, the device's versionName, so a version in the JSON is
      ignored.
    - "Mark updated" (`lib/pages/app.dart` about line 712) is offered only when version detection isn't
      standard, and the pack sets `versionDetection: true`.
  - **What clears it:** one Update in Obtainium (the same 184 MB APK). Obtainium then tracks "1.22.2", and step
    4 of `reconcileInstallStatus` turns version detection off for the app, so it doesn't come back.
  - **Pack settings:** RetroArch is `exemptFromBackgroundUpdates: true` and `skipUpdateNotifications: true`.
  - **Check 4 result (Nova):** the import works (after the first-run screens), the id change works, and the
    track-only entries are listed. Two problems: RetroArch's false update, from the version string; and the
    refresh link re-shows the import dialog.

- 2026-10-12 16:19 CDT: the user: "i don't think this matters. reap did its job. it installed retroarch. as long as the
  same app data is used after the "update" then it doesn't really matter".
  - **The false update:** no change to reap. Android keeps data across a same-signer update, and Obtainium's
    update is the identical APK. Documented as a harmless note in `docs/topics/obtainium.md#updates`.
  - **The refresh link** (it re-showed the import dialog):
    - dropped from reap: `obtainium.md` "How it is sent" step 4 removed, with a paragraph explaining why;
    - impl-04: Architecture line; Task 3 `send()` sends only the links, with `REFRESH` and `_view` removed and
      the test renamed `test_each_link_as_a_view_intent_and_no_refresh`; Task 5's last-command assertion now
      expects the apps link;
    - impl-00 Task 4 Step 4: pull-to-refresh instead of the link.
  - **`devices.md` results (Nova):**
    - check 4 passed, with notes;
    - check 6 not run;
    - check 7: RetroArch passed, and Obtainium's app op shows `allow` but its install screen wasn't
      observed;
    - a note that checks 2–7 ran on the Nova, the test device.
  - **Checks:** imports 0 problems; counts 31 of 31; links 320, 0 problems.

- 2026-10-12 16:24 CDT: the user:
  - "it just updated and asked to install the update";
  - "what does 'verified' mean. because doing this install flow again on those is really dumb";
  - "the rest of implementions need to be by the main thread so i can answer questions and react".
  - **The update** (read-only check): RetroArch kept `firstInstallTime=2026-10-12 15:49:22`, with only
    `lastUpdateTime` at 16:20:38, so its data was kept. `installerPackageName=dev.imranr.obtainium`; same
    versionCode.
    - Check 5's prompt half: Android asks before Obtainium updates an app adb installed.
    - Check 7 for Obtainium: installed with no "install unknown apps" screen.
    - Recorded in `devices.md` and `obtainium.md#updates` (the "Expected, to confirm" wording is now a
      result).
  - **"Verified" removed.** Checks 2–7 test Android and app behaviour, not the model. All four target models
    run Android 13 with the same app builds, so one test device stands for all four, and reap confirms each
    action per device at runtime.
    - Changed: the spec's Terms (Target model) and "What reap is" line; the `devices.md` target-models
      paragraph; the Results table, now "result / where and when"; impl-00's Goal, Architecture and Task 8
      Step 1.
  - **Execution:** all five plan headers now say "run in the main session with superpowers:executing-plans,
    not subagents".
  - **Memories saved:** `implement-in-main-session`, `lean-verification-no-rituals`,
    `device-steps-wait-for-ready`.

## Open / blocked

- **Check 6** (link size) not run, judged low value.
- **Check 8** (WatermelonDS on both Thor screens) is deferred to the settings revision.
- Re-run checks 2–7 if a target model gets a newer Android version (check 5's `adb install -r` half needs
  Android 14+), or when an app build they depend on changes.
- **Lesson:** the user expected "connected" to mean "read the device information" only. I asked about the
  next tasks too early. Stick to what was asked, and offer the next step.
