# Devices

## Target models

reap's built-in model profiles are written for the four models below, its **target models**.

The [open checks](#open-checks) test Android and app behaviour, not the handheld. All four run
Android 13 and get the same app builds, so checks 2–7 ran once, on the Nova, and stand for all four.
Only check 1 (identity) and check 8 (the Thor's second screen) depend on the model. A check runs again
when the Android version or an app build it depends on changes. On every run, reap also confirms each
action on the device it acts on: the install result, `granted=true`, the sideload's log line. So a
device that behaves differently fails there, with the reason. See [Results](#results).

| model | chipset family | SoC part number | notes |
|---|---|---|---|
| Retroid Pocket 5 | snapdragon_865 | SM8250 | |
| Retroid Pocket Nova | snapdragon_8_gen_2 | QCS8550 | the IoT part of the 8 Gen 2 |
| AYANEO Pocket DMG | snapdragon_8_gen_2 | SG8275 | sold as Snapdragon G3x Gen 2 |
| AYN Thor | snapdragon_8_gen_2 | QCS8550 | two screens: uses the `dual-screen` pack variant, and runs DS on WatermelonDS ([defaults.md](defaults.md#model-profiles)) |

Check 1 read each part number from a device of that model on 2026-10-12
([Recorded properties](#recorded-properties)).

## Other models

- Any Android device with ADB works with the built-in defaults.
- A device whose model has no built-in profile gets no model-specific settings.
- A device whose SoC isn't in the chipset table has no family, and no chipset tier applies to it.
  `reap devices` shows it as "no family".

To support another model:

1. Connect a device of that model and run `reap devices` to see its model, codename and SoC part
   number ([cli.md](cli.md)).
2. Put its settings in a profile that matches its model
   ([configuration.md](configuration.md#matching-a-device)), or contribute a built-in model profile.
3. If its SoC part number is missing, add it to a chipset family.
4. Probe its controller with `reap-scan models probe` ([scanning.md](scanning.md#the-model-probe)),
   and put the facts in its profile under `controller:`. Without them, reap writes no controller binds
   on that model ([writing.md](writing.md#the-controller-mode)).

## How a device is identified

| property | used for |
|---|---|
| `ro.serialno` | the device's identity: matching `serial` and naming its state folder. The ADB connection id isn't used, because it changes under wireless debugging |
| `ro.product.manufacturer`, `ro.product.model`, `ro.product.device` | the `manufacturer`, `model` and `codename` match keys, which identify the model |
| `ro.soc.model` | finding the chipset family. This property exists on Android 12 and later |
| `ro.product.cpu.abilist` | choosing the APK ([pack.md](pack.md#choosing-one-apk)) and the ABI check ([install.md](install.md#outcomes)) |
| `ro.build.version.sdk` | the `minSdkVersion` check |
| `ro.opengles.version` | choosing the core build ([retroarch.md](retroarch.md#build-choice)) |

### Recorded properties

Read with `getprop` from one device of each target model, with values exactly as printed. Serials are
left out on purpose: each one identifies a single unit, and nothing built-in uses them.

| property | Retroid Pocket 5 | Retroid Pocket Nova | AYANEO Pocket DMG | AYN Thor |
|---|---|---|---|---|
| date read | 2026-10-12 | 2026-10-12 | 2026-10-12 | 2026-10-12 |
| ro.product.manufacturer | Moorechip | Moorechip | AYANEO | AYN |
| ro.product.model | Retroid Pocket 5 | Retroid Pocket Nova | Pocket DMG | AYN Thor |
| ro.product.device | kona | kalama | PocketDMG | kalama |
| ro.soc.manufacturer | QTI | QTI | QTI | QTI |
| ro.soc.model | SM8250 | QCS8550 | SG8275 | QCS8550 |
| ro.board.platform | kona | kalama | kalama | kalama |
| ro.product.cpu.abilist | arm64-v8a,armeabi-v7a,armeabi | arm64-v8a,armeabi-v7a,armeabi | arm64-v8a,armeabi-v7a,armeabi | arm64-v8a,armeabi-v7a,armeabi |
| ro.build.version.sdk | 33 | 33 | 33 | 33 |
| ro.build.version.release | 13 | 13 | 13 | 13 |
| ro.opengles.version | 196610 | 196610 | 196610 | 196610 |

- `adb devices -l` replaces spaces in the model with underscores (`Retroid_Pocket_5`,
  `Retroid_Pocket_Nova`, `Pocket_DMG`, `AYN_Thor`). Matching uses the property, which has the spaces.
- The codename isn't reliable across makers. The Pocket DMG reports its own (`PocketDMG`), but the RP5,
  the Nova and the Thor report their platform's name (`kona` for the Snapdragon 865, `kalama` for the
  8 Gen 2). The Nova and the Thor share the part number too (QCS8550), so only the model string tells
  them apart. That's why the built-in profiles match on `model`.
- `ro.product.manufacturer` on the RP5 and the Nova is the board maker, Moorechip, not Retroid.
- All four ran Android 13 (SDK 33) when read.

## Controllers

Each target model's built-in controller, as the user's earlier work probed it on one device of each
model in 2026-09 (`retro-emulation-scripts/discovered/device_specs.yaml`). These facts go into each
model's built-in profile under `controller:` ([defaults.md](defaults.md#model-profiles)).
`reap-scan models` probes a model again ([scanning.md](scanning.md#the-model-probe)).

| model | arrangement switch | pad, Xbox arrangement | pad, retro arrangement | face keycodes | printed labels |
|---|---|---|---|---|---|
| Retroid Pocket Nova | `system flip_button_layout`: `1` xbox, `0` retro | "Xbox Wireless Controller", 2022:3002 | "Retroid Pocket Controller", 2022:3001 | follow position in the Xbox arrangement: the switch swaps A with B and X with Y | Nintendo: A east |
| Retroid Pocket 5 | the same | "Xbox Wireless Controller", 2022:3002 | "Retroid Pocket Controller", 2022:3001 | follow position in the Xbox arrangement | Xbox: A south |
| AYN Thor | the same | "Xbox Wireless Controller", 2020:0112 | "Odin Controller", 2020:0111 | follow the printed letter in both arrangements: the switch changes only the pad's identity and its trigger axes | Nintendo: A east |
| AYANEO Pocket DMG | none: one arrangement | — | — | follow the printed letter. The pad is always "AYANEO Controller", 4001:0428 | Nintendo: A east |

- **Axes:**
  - on all four, the left stick is axes 0 and 1, the right stick is 11 and 14, and the d-pad is a hat
    on axes 15 and 16, with no d-pad keycodes;
  - the triggers are 17 and 18 on the RP5 and the Thor in the Xbox arrangement, and 23 and 22 in retro;
  - the Nova (measured in the Xbox arrangement) and the DMG report 23 and 22.
- **Back buttons:** M1 and M2 are assigned in the vendor's own app and differ between units, so the
  built-in profiles leave them unset. A profile that matches one unit by serial can name them.
- **The DMG's other buttons:** its "…" button sends `BUTTON_MODE` but also opens AYANEO's overlay, so
  it's not bound. Its pad powers off when the screen sleeps, and
  `settings put global stay_on_while_plugged_in 7` keeps the screen awake during a session.

## Open checks

These are facts reap depends on but that haven't been confirmed on the target models yet. Each is
listed with how to check it and what changes if it fails. Running them is the first implementation
plan.

| # | check | how | if it fails |
|---|---|---|---|
| 1 | Identity properties | Read every property in the table above from one device of each target model, plus `ro.board.platform` and the Android version, and record them here, without serials. Put the model strings and the part numbers into the built-in data the code reads ([defaults.md](defaults.md#model-profiles)). | If `ro.soc.model` is empty on any device, chipset families gain a `board_platforms` fallback list. |
| 2 | RetroArch can read a staged core | Sideload one core from `/data/local/tmp/reap/` and look for the success line ([retroarch.md](retroarch.md#procedure)). | First try `/data/local/tmp` itself, which worked on the Nova in earlier work. If that fails too, stage cores in RetroArch's own `Android/data/<pkg>/files/` folder. |
| 3 | RetroArch's first launch creates its cores folder | After the one launch and force-stop, the first sideload succeeds. | Lengthen the wait. If that's not enough, the first launch becomes a manual step that reap asks you to do. |
| 4 | The Obtainium import works as designed | Cold-start the import. Check that the dialog appears; that after Import every app reap installed shows as installed with its version, RetroArch included; and that none shows an update straight away. | An app reap installed showing as not installed means Obtainium doesn't match its pack id to it, and will offer to install the same build once: document that ([obtainium.md](obtainium.md#what-reap-cant-verify)). An update showing straight away means reap chose a different APK from Obtainium: fix the resolver ([pack.md](pack.md#resolving-an-entry-to-one-apk)). |
| 5 | reap and Obtainium updates live together | Note whether Obtainium asks before each update of an app ADB installed (Android 12+). Then, on Android 14+ only, let Obtainium update one app and `adb install -r` a newer build. | If `adb install -r` is refused after an Obtainium update, reap reports "updated by Obtainium; update it there" for that app. |
| 6 | The whole pack fits in one link | Send the whole pack as one `obtainium://apps/` link, the way reap does ([obtainium.md](obtainium.md#how-it-is-sent)), and tap Import. | If Obtainium doesn't import every entry, the link has to be split, with one dialog per part. |
| 7 | The grants take effect | RetroArch's two storage permissions show `granted=true` in `dumpsys package`, and it starts without a storage prompt. Obtainium's `appops get` shows `allow`, and it installs without the unknown-sources prompt. | That grant becomes a documented manual step. |
| 8 | WatermelonDS uses both Thor screens | Launch a DS game on the Thor. | If it needs a setting changed, that setting goes into the settings revision. |
| 9 | adb can write an app's `Android/data` folder | Push a file into an app's `Android/data/<pkg>/files/` and read it back. | Settings kept in those folders become by-hand settings ([writing.md](writing.md#routes)). |
| 10 | The device reports each app's storage access | For an app with a storage permission capped below the device's SDK (ARMSX2's write permission stops at 28): `dumpsys package` doesn't list it as requested. For RetroArch: `appops get <pkg> LEGACY_STORAGE` shows legacy storage in effect ([install.md](install.md#storage-access)). | reap works the access out from the APK's manifest and Android's rules instead, and says it's a prediction. |
| 11 | Going to the background makes Cemu write `settings.xml` | Launch Cemu once, press Home, wait, then force-stop it, and look for the file ([writing.md](writing.md#closing-an-app)). | Cemu's first run becomes a by-hand step: open it once and leave it. |
| 12 | adb can write a folder on the SD card | Create a folder and push a file into it on the SD card volume, then read it back. | Folders on the SD card can't be created or filled by reap: `plan` says to create them by hand, or to keep `device.storage` on the primary volume. |
| 13 | An app reads, and later rewrites, a config file reap replaced in its `Android/data` folder | Replace RetroArch's `retroarch.cfg` the way reap writes ([writing.md](writing.md#the-file-route)), start RetroArch, change a setting, quit normally, and read the file back. Check 9 showed only that adb can write there. | The file route can't own files in `Android/data`: those settings become by-hand settings. |
| 14 | Writing an SD card by path | RetroArch (legacy storage) can read a folder on the SD card outside its own folder, but can't write it. An app with all-files access, ES-DE or ARMSX2, can write it ([install.md](install.md#by-volume)). | If all-files access can't write the card, its row in the By volume table changes to read only, and saves and states on the card need the picker. |
| 15 | `dumpsys` shows an app's picker grants | After picking a folder in PPSSPP, look for the folder's URI in `dumpsys activity permissions` for PPSSPP's uid. | Where a place was moved privately, reap uses its marker alone ([writing.md](writing.md#where-a-place-is-now)). |

### Results

| # | result | where and when |
|---|---|---|
| 1 | passed | one device of each target model, 2026-10-12 ([Recorded properties](#recorded-properties)) |
| 2 | passed; staged in `/data/local/tmp/reap/` | the Nova, Android 13, 2026-10-12 |
| 3 | passed | the Nova, Android 13, 2026-10-12 |
| 4 | passed for an import of the installed apps, with ids rewritten to their packages; see the notes below. Not yet run for the whole pack with its ids unchanged | the Nova, Android 13, 2026-10-12 |
| 5 | Android asks before Obtainium updates an app that adb installed. The `adb install -r` half is n/a: it needs Android 14+ | the Nova, Android 13, 2026-10-12 |
| 6 | passed: the whole standard v7.19.0 pack (65 entries) as one 110,773-byte link; Obtainium showed "Imported 65 apps". The dual-screen link is 117,537 bytes. See the notes below | the Nova, Android 13, 2026-10-13 |
| 7 | passed: RetroArch with `pm grant`; Obtainium's app op shows `allow`, and its update installed with no "install unknown apps" screen | the Nova, Android 13, 2026-10-12 |
| 8 | deferred to the settings revision | the Thor |
| 9 | passed, from the user's earlier work: a `settings.ini` pushed into DuckStation's `Android/data` folder landed there. The app ignored it, which is a separate fact ([scanning.md](scanning.md#starting-facts)) | the Nova, Android 13, 2026-09-17 |

- Checks 2–7 ran on the Nova, which was wiped to serve as the test device.
- Check 4 on the Nova:
  - Obtainium showed its first-run screens first (the notification prompt, then a welcome dialog), and
    then the import dialog.
  - After Import, RetroArch showed as installed under its real package name, and the four track-only
    entries were listed.
  - Obtainium then offered RetroArch's own build as an update, because of its version name `1.22.2_GIT`.
    That's harmless ([obtainium.md](obtainium.md#updates)). Taking the update kept RetroArch's data
    (`firstInstallTime` unchanged), and Obtainium became RetroArch's installer of record.
  - A refresh link sent afterwards was followed by the import dialog coming back. Check 6 saw the
    dialog come back with no refresh sent at all, so the refresh probably wasn't the cause. reap
    sends no refresh either way ([obtainium.md](obtainium.md#how-it-is-sent)).
- Check 6 on the Nova, with Obtainium installed:
  - The link went into a one-line script (`am start -a android.intent.action.VIEW -d '<link>'`),
    pushed to `/data/local/tmp/reap/` and run with `adb shell sh`, which avoids adb's command-length
    limit. The staged script was then deleted.
  - Obtainium was already open. `am start` exited 0 with "Activity not started, its current task has
    been brought to the front", and the link was delivered anyway.
  - After Import, the dialog came back once more, and a second Import also said 65.
  - RetroArch and Obtainium showed as installed. RetroArch had earlier been updated through Obtainium
    itself, so this doesn't show whether Obtainium matches RetroArch's pack id `487343354` to a copy
    installed by adb (check 4).
