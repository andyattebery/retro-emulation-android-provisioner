# Devices

## Target models

reap's built-in model profiles are written for the four models below, its **target models**.

The [open checks](#open-checks) test Android and app behaviour, not the handheld. All four run
Android 13 and get the same app builds, so checks 2–7 need one device and stand for all four. They ran
on the Nova. Check 4 was answered on the Thor, which also ran check 6 with the dual-screen link.
Only check 1 (identity) and check 8 (the Thor's second screen) depend on the model. A check runs again
when the Android version or an app build it depends on changes. On every run, reap also confirms each
action on the device it acts on: the install result, `granted=true`, the sideload's log line. So a
device that behaves differently fails there, with the reason. See [Results](#results).

| model | chipset family | SoC part number | notes |
|---|---|---|---|
| Retroid Pocket 5 | snapdragon_865 | SM8250 | |
| Retroid Pocket Nova | snapdragon_8_gen_2 | QCS8550 | the IoT part of the 8 Gen 2 |
| AYANEO Pocket DMG | snapdragon_8_gen_2 | SG8275 | sold as Snapdragon G3x Gen 2 |
| AYN Thor | snapdragon_8_gen_2 | QCS8550 | two screens: whether WatermelonDS, the default DS emulator ([defaults.md](defaults.md#systems)), uses both is [open check 8](#open-checks) |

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
3. If its SoC part number is missing, add it to a chipset family. It then gets that family's built-in profile, which turns
   systems on ([defaults.md](defaults.md#chipset-profiles)).
4. Probe its controller and read its screens with `reap-scan models probe` ([scanning.md](scanning.md#the-model-probe)).
   - For a built-in model profile, `reap-scan models accept <profile>` stores the facts in
     `src/reap/data/models/<profile>.json`. No `controller:` or `screen:` goes into `profiles.yaml` by hand: one there
     beside a models file is refused.
   - For a profile of your own in `config.yaml`, copy each block of the session's `facts.json` (under
     `var/probes/`) that isn't `null` into the profile, as `controller:` or `screen:`
     ([configuration.md](configuration.md#validation)).

   Without the facts, reap writes no controller binds on that model
   ([writing.md](writing.md#the-controller-mode)).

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

Each target model's controller facts are the `controller` block of `src/reap/data/models/<profile>.json`, which reap
attaches to the model's built-in profile as `controller:` when it loads
([defaults.md](defaults.md#model-profiles)). Their fields are in [scanning.md](scanning.md#the-facts).

- **Imported:** all four models' controller facts, from the earlier project's probe of one device of each model
  (`retro-emulation-scripts/discovered/device_specs.yaml`). That file records no build fingerprint, so
  `probed.fingerprint` is `imported`, and `probed.date` is 2026-09-19, the date it gives for the Thor's
  and the DMG's reads. `probed.android` is 13, which check 1 read on 2026-10-12
  ([Recorded properties](#recorded-properties)), not that file. Where that probe recorded an axis but
  not its direction, the sign is Android's convention: `-` for up and left, `+` for down, right and a
  pulled trigger. Every direction it did record agrees.
- **Probed by reap:** the Nova's triggers, `--slots l2,r2` on 2026-10-20, and the RP5's on 2026-12-24, which gave their files
  reap's own fingerprint and date. The RP5's probe also read its retro pad's descriptor, which isn't the one the earlier project
  recorded, and the file holds the one read. The rest of the two models' controller facts are the imported ones, which the Nova's
  pre-checks confirmed where they looked (the switch, both pads, the layout file, south). `reap-scan models probe` probes a model again
  ([scanning.md](scanning.md#the-model-probe)), and `accept` replaces its file's facts. The probe's record, every
  command's raw output beside the facts, stays under `var/probes/` in the maintainer's workspace
  ([scanning.md](scanning.md#the-files)); `var/` is never committed ([cli.md](cli.md#workspace)).

| model | arrangement switch | pad, Xbox arrangement | pad, retro arrangement | face keycodes | printed labels |
|---|---|---|---|---|---|
| Retroid Pocket Nova | `system flip_button_layout`: `1` xbox, `0` retro | "Xbox Wireless Controller", 2022:3002 | "Retroid Pocket Controller", 2022:3001 | follow position in the Xbox arrangement: the switch swaps A with B and X with Y | Nintendo: A east |
| Retroid Pocket 5 | the same | "Xbox Wireless Controller", 2022:3002 | "Retroid Pocket Controller", 2022:3001 | follow position in the Xbox arrangement | Xbox: A south |
| AYN Thor | the same | "Xbox Wireless Controller", 2020:0112 | "Odin Controller", 2020:0111 | follow the printed letter in both arrangements: the switch changes only the pad's identity and its trigger axes | Nintendo: A east |
| AYANEO Pocket DMG | none: one arrangement, stored as `xbox` | "AYANEO Controller", 4001:0428 | — | follow the printed letter | Nintendo: A east |

- **Axes:**
  - on all four, the left stick is axes 0 and 1, the right stick is 11 and 14, and the d-pad is a hat
    on axes 15 and 16, with no d-pad keycodes;
  - the triggers are 17 and 18 on the RP5 and the Thor in the Xbox arrangement, and 23 and 22 in retro;
  - the Nova, in both arrangements, and the DMG report 23 and 22.
- **Trigger keycodes:** the DMG's, the Nova's and the RP5's triggers send a keycode as well as the axis, 104 and 105:
  each press sent both (the DMG in the earlier probe, the Nova by reap on 2026-10-20 and the RP5 on 2026-12-24, in
  both arrangements). On the Nova the key came first, then the axis, in each of five recorded pulls, and on the RP5
  in each of four; the DMG's order wasn't recorded. For the Thor the earlier probe recorded only the axis; its key
  layout also maps the triggers to 104 and 105, but no recorded press sent them, so its facts hold the axis alone until
  `reap-scan models probe --slots l2,r2` is run on it.
- **Back buttons:** M1 and M2 are assigned in the vendor's own app and differ between units, so they
  aren't slots, and no controller facts name them.
- **The DMG's other buttons:** its "…" button sends `BUTTON_MODE` but also opens AYANEO's overlay, so
  it's not bound. Its pad powers off when the screen sleeps, and
  `settings put global stay_on_while_plugged_in 7` keeps the screen awake during a session.

## Screens

A model's screen facts are its built-in screens, in Android's display order, so the first is the one apps open on.
For each:

- **`name`:** Android's name for it, in the device's language.
- **`held`:** its whole width and height with the handheld as it's held, system bars included.
- **`panel`:** its panel's own width and height. A handheld's panel is often mounted on its side, so these are the
  same two numbers, often the other way round. A size changed with `wm size` is another pair, and the probe
  refuses it.
- **`rates`:** the refresh rates of its modes.
- **`presentation`:** set where Android flags the screen for a second picture, as the Thor's lower one is.

They're the `screen` block of the model's file, `src/reap/data/models/<profile>.json`
([scanning.md](scanning.md#the-facts)), `null` until `reap-scan models probe --screen` has read a device of the
model. reap attaches it to the model's built-in profile as `screen:` when it loads, and a profile of your own may
hold one ([configuration.md](configuration.md#validation)). The rules that work a setting's value out go by the first
screen's `held` ([settings.md](settings.md#values-reap-works-out)).

| model | screen facts |
|---|---|
| Retroid Pocket 5 | read by reap: one screen, 1920x1080 as held, 60 Hz |
| Retroid Pocket Nova, AYN Thor, AYANEO Pocket DMG | none yet |

Density isn't kept: the RP5 reports dots per inch that would make its 5.5" panel 6.9". Nor are HDR types and brightness.

## Open checks

These are facts reap depends on that need confirming on the target models. Each is listed with how
to check it and what changes if it fails. [Results](#results) says what each showed; a check with no
result there is still open. Checks 16 to 18 wait on the device step for RetroArch's per-core files and
ES-DE's gamelists, on the Nova; those from 19 on ran in part on the RP5, and the rest wait on a device where each app is set up from the
start; 39 needs a Nova or a Pocket DMG, and 52 still needs a device on the Snapdragon 8 Gen 2. Checks 55 to 61 and 64 are the
shaders': each needs RetroArch installed, started once and, but for 61, on Vulkan. Checks 62 and 63 need any device with
Obtainium. No check has the number 31.

| # | check | how | if it fails |
|---|---|---|---|
| 1 | Identity properties | Read every property in the table above from one device of each target model, plus `ro.board.platform` and the Android version, and record them here, without serials. Put the model strings and the part numbers into the built-in data the code reads ([defaults.md](defaults.md#model-profiles)). | If `ro.soc.model` is empty on any device, chipset families gain a `board_platforms` fallback list. |
| 2 | RetroArch can read a staged core | Sideload one core from `/data/local/tmp/reap/` and look for the success line ([retroarch.md](retroarch.md#procedure)). | First try `/data/local/tmp` itself, which worked on the Nova in earlier work. If that fails too, stage cores in RetroArch's own `Android/data/<pkg>/files/` folder. |
| 3 | RetroArch's first launch creates its cores folder | After the one launch and force-stop, the first sideload succeeds. | Lengthen the wait. If that's not enough, the first launch becomes a manual step that reap asks you to do. |
| 4 | The Obtainium import works as designed | Cold-start the import. Check that the dialog appears; that after Continue every app reap installed shows as installed with its version, RetroArch included; and that none shows an update straight away. | An app reap installed showing as not installed means Obtainium doesn't match its pack id to it, and will offer to install the same build once: document that ([obtainium.md](obtainium.md#updates)). An update showing straight away means reap chose a different APK from Obtainium: fix the resolver ([pack.md](pack.md#resolving-an-entry-to-one-apk)). |
| 5 | reap and Obtainium updates live together | Note whether Obtainium asks before each update of an app ADB installed (Android 12+). Then, on Android 14+ only, let Obtainium update one app and `adb install -r` a newer build. | If `adb install -r` is refused after an Obtainium update, reap reports "updated by Obtainium; update it there" for that app. |
| 6 | The whole pack arrives in one link | Send the whole pack as one `obtainium://apps/` link and tap Continue. | If Obtainium doesn't import every entry, the pack goes in more, shorter links ([obtainium.md](obtainium.md#how-long-a-link-can-be)). |
| 7 | The grants take effect | RetroArch's two storage permissions show `granted=true` in `dumpsys package`, and it starts without a storage prompt. Obtainium's `appops get` shows `allow`, and it installs without the unknown-sources prompt. | That grant becomes a documented manual step. |
| 8 | WatermelonDS uses both Thor screens with its settings at their defaults (`external_display_mode` is `melon_dual_ds`, which drives a secondary display when the system offers one; the dual-screen preset is off) | Launch a DS game on the Thor. | If it needs a setting changed, that setting goes into the settings revision; every WatermelonDS key is private, so by hand or through its settings mirror. |
| 9 | adb can write an app's `Android/data` folder | Push a file into an app's `Android/data/<pkg>/files/` and read it back. | Settings kept in those folders become by-hand settings ([writing.md](writing.md#routes)). |
| 10 | The device reports each app's storage access | For an app with a storage permission capped below the device's SDK (ARMSX2's write permission stops at 28): `dumpsys package` doesn't list it as requested. For RetroArch: `appops get <pkg> LEGACY_STORAGE` shows legacy storage in effect ([install.md](install.md#storage-access)). | reap works the access out from the APK's manifest and Android's rules instead, and says it's a prediction. ES-DE never passes `SDCARD` or `EXTERNAL`: every RetroArch command in its `es_systems.xml` passes `CONFIGFILE` (`Android/data/<pkg>/files/retroarch.cfg`), read from the source on 2026-10-14. |
| 11 | Going to the background makes Cemu write `settings.xml` | Launch Cemu once, press Home, wait, then force-stop it, and look for the file ([writing.md](writing.md#closing-an-app)). | Cemu's first run becomes an instruction: open it once and leave it. |
| 12 | adb can write a folder on the SD card | Create a folder and push a file into it on the SD card volume, then read it back. | Folders on the SD card can't be created or filled by reap: `plan` says to create them by hand, or to keep `device.storage` on the primary volume. |
| 13 | An app reads, and later rewrites, a file reap wrote in its `Android/data` folder | Write RetroArch's `retroarch.cfg` the way reap writes ([writing.md](writing.md#the-file-route)), start RetroArch, change a setting, quit normally, and read the file back; its time changes, its owner stays RetroArch's and its mode stays 660. Then a second `apply` writes it with no failure (at 644 the shell's group couldn't write it, and reap's `cp` would fail). Check 9 showed only that adb can write there. | The file route can't own files in `Android/data`: those settings become by-hand settings. |
| 14 | Writing an SD card by path | RetroArch (legacy storage) can read a folder on the SD card outside its own folder, but can't write it. An app with all-files access, ES-DE or ARMSX2, can write it ([install.md](install.md#by-volume)). | If all-files access can't write the card, its row in the By volume table changes to read only, and saves and states on the card need the picker. |
| 15 | `dumpsys` shows an app's picker grants | After picking a folder in PPSSPP, look for the folder's URI in `dumpsys activity permissions` for PPSSPP's uid. PPSSPP takes a persistable read-and-write grant on the tree it picks (`DocumentResultProxyActivity.java`, v2.0.2), and never releases an old folder's (`ContentUri.java`). | Where `dumpsys` doesn't show a `kept: grant` place's grant, reap finds the place by its marker, its pick stays listed ([writing.md](writing.md#where-a-place-is-now)), and from the second run on its settings wait for the pick ([writing.md](writing.md#moving-files-when-a-folder-changes)). Where it does, reap reads the place's folder from the grant table. |
| 16 | An app saves over a file reap created in shared storage | With RetroArch's data folder in shared storage (path access) and ES-DE's data folder picked there, let `reap apply` create a core override (`config/Snes9x/Snes9x.cfg`) and a system's gamelist (`gamelists/<system>/gamelist.xml`) the way it creates them ([writing.md](writing.md#the-file-route)), so each is the adb shell user's. Then save a core override from RetroArch's menu and change that system's emulator in ES-DE's menu, and read each file back: its time changes and the app's change is in it. Check 13 asked the same of a file that was already there, in `Android/data`. | Creating a file with `cp` leaves the app unable to save its own: the step needs another way to create one, such as asking you to save it once in the app first. |
| 17 | RetroArch reads an override at the stored `library_name` | With `cores.snes9x.settings.controls.layout: nintendo`, `reap apply` creates `config/Snes9x/Snes9x.cfg`. Load an SNES game and check A is on the east button, then a game on another core and check it isn't ([writing.md](writing.md#retroarchs-per-core-and-per-system-files)). | The folder RetroArch reads isn't the stored `library_name`, or the override isn't read: the core's `Spec` or RetroArch's place facts are fixed from the source, and accepted again ([scanning.md](scanning.md#cores)). |
| 18 | ES-DE accepts a gamelist reap created | Enable a system whose wanted emulator isn't ES-DE's default (`sony_playstation` on DuckStation), let `reap apply` create its gamelist, and start ES-DE: no `<INVALID>` dialog at start, and the system's alternative-emulator menu shows the label reap wrote ([writing.md](writing.md#a-frontends-emulator-for-each-system)). | The form reap creates ([writing.md](writing.md#encoders-and-formats)) or the label rule is wrong, and is fixed from ES-DE's source. |
| 19 | ARMSX2's menu paths and its two-button hotkeys | Follow `plan`'s by-hand lines for ARMSX2: Settings > Hotkeys lists each name as written, and holding Select then pressing R2 on Fast Forward (toggle) binds both and works in a game. | The `where` texts in `armsx2.yaml` are corrected; a trigger that can't be bound gets a note there. |
| 20 | ARMSX2's default controls match `controls.layout: xbox` | On the RP5 in the `xbox` arrangement, with nothing changed in ARMSX2: Cross is the south button, Circle east, Square west, Triangle north. | The defaults the scan stores aren't what the app uses, or the model's facts are wrong. |
| 21 | ARMSX2's picks are in the grant table | After its setup, `dumpsys activity permissions` lists the ROM folder under ARMSX2's uid, and the data folder where one was picked. Run `reap plan` again: it lists no pick for either. | reap can't tell where either is, and the places' `kept` changes. |
| 22 | ARMSX2 takes `data_folder` | With `apps.armsx2.data_folder` set, setup's Custom folder accepts that folder, `PCSX2-Android.ini` appears in it, and the next `plan` notes `armsx2 keeps its saves in <that folder>/memcards`. | The note still names `Android/data/com.armsx2/files`: the grant, the marker or the mover is wrong. |
| 23 | ARMSX2 reads a BIOS adb put in its folder | Copy a BIOS to `Android/data/com.armsx2/files/bios` with adb. (a) On an ARMSX2 already set up, its BIOS Location screen lists it, and a game starts with it chosen. (b) On one that was never set up, starting a PS2 game from ES-DE skips setup and boots the game. | None needed: reap asks for the BIOS pick in ARMSX2's own setup ([writing.md](writing.md#system-files)). If (a) and (b) both pass, a copy could take the pick's place. |
| 24 | ARMSX2's version name is its tag | `dumpsys package com.armsx2` gives `versionName=3.0.5` for release `3.0.5`. | The scanner's version rule changes: with another version, `plan` notes on every run that the app is newer than its mapping. A suffix after `3.0.5` gives no note, so read the version itself. |
| 25 | Dolphin's first launch makes its settings files | On a fresh install, open Dolphin once with no tap and look in `Android/data/org.dolphinemu.dolphinemu/files/Config/`: `Dolphin.ini`, `GFX.ini` and `GCPadNew.ini` are there. Note how long they took, and their owner and mode ([writing.md](writing.md#files-that-dont-exist-yet)). | reap has to create `GCPadNew.ini`, once a check shows Dolphin can still save over a file adb made. |
| 26 | A handheld's own pad is controller number 1 | `ControllerNumber` in the pad's block of `dumpsys input`, in each arrangement. The Nova's is 1 in both. Dolphin's mapping writes it in the pad's `Device`, `Android/1/<name>`. | The number is read from the device on each run. |
| 27 | Dolphin takes the binds reap writes | In a GameCube game, every button, both sticks, the d-pad, and a light and a full press of each trigger. | The control names the encoder writes, or the mapping's slots, are wrong, and are fixed from Dolphin's source. |
| 28 | An app needs its system's own ROM folder picked | With ES-DE installed: a GameCube game starts from it with `ROMs/gc` picked in Dolphin, and doesn't with only `ROMs` picked. | If it starts with `ROMs` alone, a pick of `ROMs` counts as enough. If it doesn't start with `ROMs/gc`, the rule's reason is wrong. |
| 29 | reap reads the folders picked in Dolphin | After picking `ROMs/gc`, `[General]` in `Dolphin.ini` has `ISOPaths = 1` and an `ISOPath0` whose address is that folder's. Run `reap plan` again: it lists no pick for that folder. | How reap reads the list is wrong. |
| 30 | Dolphin and reap can both write Dolphin's files | After an `apply`, change a setting in Dolphin and leave it, then run `plan` and change `controls.layout` and `apply`: reap's keys are still there, and the write succeeds. Dolphin saves by renaming a new file over the old one. | The file route can't own Dolphin's files, and its binds go by hand. |
| 32 | Flycast's first launch asks nothing | Launch it once after the install, with no taps: no dialog, and `Android/data/com.flycast.emulator/files/` holds an empty `emu.cfg` and a `data` folder, and no `mappings`. | What reap says about its first run ([writing.md](writing.md#files-that-dont-exist-yet)) is corrected. |
| 33 | Flycast makes the pad's file at the first press | On the RP5 in the `xbox` arrangement, open Flycast, press any button on the pad and leave it: `mappings/Android_Xbox Wireless Controller.cfg` is there, with `triggers = 17,18` and `version = 4`. In the `retro` arrangement the same makes `Android_Retroid Pocket Controller.cfg`. | The place's path is wrong, or the file needs more than a press. |
| 34 | Flycast takes the hotkeys and face buttons reap writes | After an `apply`, in a Dreamcast game: Select+X opens the menu, Select alone doesn't, X still works, Select+R2 fast-forwards, and A, B, X, Y are south, east, west, north. | The encoder's form or the handler's is wrong, and is fixed from Flycast's source. If only Select+R2 fails, R2 sends a key too: run `reap-scan models probe --slots l2,r2`. |
| 35 | Flycast and reap can both write the pad's file | After an `apply`, change a bind in Flycast's own screen and leave it: the file holds the change and reap's hotkeys, and the next `plan` lists only what you changed of reap's. | The file route can't own the file (check 13), and the hotkeys go by hand. |
| 36 | Flycast's picked game folders show in the grant table | Pick `ROMs/dreamcast` with Add Game Folder, which shows while the game list is empty, then `ROMs/naomi` at Settings > General > Content Location > Add. `dumpsys activity permissions` lists both under Flycast's uid, and its game list shows both systems' games. | The `roms` place's pick is read from `Dreamcast.ContentPath` in `emu.cfg`, which holds every picked folder's URI. |
| 37 | ES-DE starts Flycast's games | With each system's folder picked, start a Dreamcast and a NAOMI game from ES-DE. Then with only `ROMs` picked: ES-DE's guide says neither starts. | If `ROMs` alone works, one pick is enough for Flycast. If neither works, ES-DE's link needs another command. |
| 38 | A NAOMI game uses the Dreamcast's pad file | With no `_arcade` file in `mappings/`, the hotkeys work in a NAOMI game. | reap writes the `_arcade` file too. |
| 39 | A chord on a trigger that sends a key and an axis works in Flycast | On the Nova and the Pocket DMG, with Select held, pull R2 slowly ten times and fast ten times: each pull turns fast-forward on or off. With R2 held, pressing Select doesn't. Then, with `hotkeys.modifier: l2`, L2 and X open the menu ten times out of ten. | That model's triggers send the axis before the key (`getevent` shows it): the order becomes a fact of the model, and `flycast_binding` follows it. |
| 40 | ES-DE starts a game in hakuX when hakuX's games folder is the system's own | In hakuX, pick `ROMs/xbox` and start an Xbox game from ES-DE. Then pick `ROMs` in its place and start the game again. | Expected: it starts with `ROMs/xbox` and not with `ROMs`, as ES-DE's guide says of apps that use Android's folder picker. If it starts with both, hakuX's pick can be either. If it starts with neither, the launch needs something the source didn't show, and Xbox isn't ready on hakuX. |
| 41 | hakuX's picked folder shows in Android's grant table | After picking `ROMs/xbox`, look for its tree URI under hakuX's uid in `dumpsys activity permissions`, and run `reap plan` again: it lists no pick for hakuX. | The `roms` place isn't `kept: grant`: its stored scan says where the pick is kept instead ([scanning.md](scanning.md#places)). |
| 42 | hakuX's own button map follows position on the RP5 | In the Xbox arrangement, with nothing changed: Settings > Physical controllers > the pad > Test, then press the south button. It shows A. | The RP5 needs the swap too: hakuX reads the pad some other way than its source shows, and the reading behind its `by_keycode` is corrected. |
| 43 | hakuX's first start asks only for the games folder | Start hakuX on a device it has never run on. One setup screen asks for the folder; at most one dialog follows, recommending a Turnip GPU driver, and can be dismissed. | The mapping's `first_run` is corrected. |
| 44 | A launch from ES-DE before hakuX's setup opens the setup | Start an Xbox game from ES-DE before picking a games folder in hakuX. | None needed: `plan` lists the pick either way. The answer goes into what `plan` says about the first run. |
| 45 | The Back button opens hakuX's menu | In a game, press Back on the RP5. | Leaving a game and saving a state then need another way in, and hakuX's row in [scanning.md](scanning.md#starting-facts) is corrected. |
| 46 | adb can list, compare and copy files | `adb shell "find /storage/emulated/0/BIOS -type f -exec stat -c '%s %n' {} +"` prints each file's size and path, and `cmp -s` on two files answers by its exit code. Then, on internal storage and on a card, with `A` a file of yours, `P` the place it goes and `T` a name beside it, `P.reap-tmp`: `cp A T && stat -c %s T` prints the copy's size, `mv -n T P` gives it a free name and leaves both files alone where `P` is there, and `ls` finds `P` asked for in another case ([writing.md](writing.md#system-files)). | List with `ls -lR`, compare sizes alone, and look for `P` again just before a plain `mv`. Where `ls` doesn't find a name in another case, names on that storage are matched as they are written: reap would otherwise look for `sega_cd` where the folder is `Sega_CD`, and take `BIOS_CD_U.BIN` in an app's folder for the `bios_CD_U.bin` its core looks for. |
| 47 | A core reads a file reap copied | With a Sega CD and a Saturn BIOS in `BIOS/sega_cd` and `BIOS/sega_saturn`, each of the region of the game you'll start, `reap apply` copies them into RetroArch's system folder. Start a game of each. | The copy needs another way in, such as RetroArch's own. |
| 48 | An app reads a file adb put in its own storage, and still saves beside it | Open a fresh Flycast once. With `naomi.zip` in `BIOS/sega_naomi` and nowhere else, start a NAOMI game whose set, and its parent's, has no BIOS in it: Flycast can't load it, so what comes next is the copy's doing. Run `reap apply` and start the game again: it starts. Leave it, and look for its `.nvmem` in `Android/data/com.flycast.emulator/files/data`, where the BIOS went. | Flycast's becomes a pick. |
| 49 | ARMSX2's setup takes the folder reap names | Pick `BIOS/sony_playstation_2` on the BIOS page of its setup. A BIOS appears in `Android/data/com.armsx2/files/bios`, the next `plan` no longer asks, and a game starts. | The instruction is listed once: reap can't see whether it's done. |
| 50 | WatermelonDS starts with a BIOS of yours | Pick `BIOS/nintendo_ds` where the instruction says, with Use custom BIOS and firmware on, and start a game. The instruction's menu path is right, and `BIOS/nintendo_ds/dsi` can be picked as a DSi profile. With `bios7.bin` renamed `BIOS7.BIN`, the app doesn't take the folder. | The path in its mapping changes, or case stops counting for a folder you pick. |
| 51 | Where DuckStation takes its BIOS | Find the BIOS setting, and whether it takes a folder or a file. | Its line names the folder and no more. |
| 52 | RetroArch's two OpenGL ES cores start under Vulkan | With `video_driver = "vulkan"`, start an N64 game (mupen64plus_next) and a Saturn game (yabasanshiro) on a device of each chipset family: each shows its picture. | `display.backend: vulkan` isn't a chipset's default for RetroArch, or those two cores get a driver of their own. |
| 53 | RetroArch shows the whole multiple the rule names | On the RP5 with `display.integer_scale: true`, start a Game Boy game and measure its picture in a screenshot: 1120x1008, 7x, as `plan` said. RetroArch may be given less than the 1920x1080 the rule goes by, inside the system bars. | The rule goes by the size RetroArch is given, and the model probe stores that. |
| 54 | ARMSX2's and hakuX's display lines lead to the setting | Set `display.aspect: "4:3"` and `display.resolution_scale: 2` for both, and `display.filter: nearest` and `display.backend: opengl` for ARMSX2, and follow `plan`'s lines: each screen, label and value is there as written. Nobody has seen them on a device. | The scanner's reading of that screen is wrong, and is fixed from the source. |
| 55 | A preset that names the bundled shaders loads | With `video_driver = "vulkan"`, put a file in RetroArch's config folder, `<library_name>/<folder>.slangp`, holding `#reference "<dataDir>/shaders/shaders_slang/crt/crt-gdv-mini-ultra-trinitron.slangp"` and a `sat` and a `warpY` line, with shaders on for that folder. Start a game there: it has the CRT look. `dumpsys package` prints `dataDir`, and `bundle_assets_dst_path` in `retroarch.cfg` is the same ([writing.md](writing.md#retroarchs-shader-presets)). | reap copies the pack out of the APK into shared storage and names that copy, which is its own plan. |
| 56 | The shader switch works from one folder's override | With `video_shader_enable = "false"` in `retroarch.cfg`, `video_shader_enable = "true"` in `<library_name>/<folder>.cfg` shows the shader for that folder's games and for no other system's. `"false"` in one stops a core's preset for that folder. | The switch goes into `retroarch.cfg` while any system has a look, and `none` under a core's look can't be honoured. |
| 57 | How long RetroArch takes to unpack its shaders | On a fresh install, read `bundle_assets_extract_last_version` in `retroarch.cfg` as RetroArch starts for the first time, and time how long until it is the versionCode. Start a game from ES-DE before it has finished, and note what shows. | `apply`'s wait for the unpacking, 180 seconds, stays unmeasured. |
| 58 | RetroArch saves over a preset reap made | With a preset reap wrote loaded, change a parameter in Quick Menu > Shaders and choose Save > Save Content Directory Preset. The file changes, keeps its `#reference` line, and holds the new number. Over a look of several presets, it becomes a full preset with paths relative to the file, which `plan` reads as the same look with that number changed. | `plan` says a preset reap made can't be changed from the menu, and how to remove it. |
| 59 | Playing leaves a preset and its override as they were | Start and leave a game with a preset loaded, quit RetroArch, and compare the preset and the override with what was written. | The compare learns what RetroArch rewrote, so that a second `plan` lists nothing. |
| 60 | Each built-in look, written by reap | `reap apply` with a look for one system of each: `crt`, `lcd-grid`, `game-boy`, `game-boy-advance`, `game-boy-color`. Start a game of each: the look loads, and looks right. For a look of several presets, it shows what its presets show appended one after another in RetroArch's menu. A second `plan` lists nothing. | The look is corrected, or no system gets it by default. |
| 61 | A Slang preset under the `gl` driver does nothing | With `video_driver = "gl"`, the preset of check 55 and the switch on: a game starts as without it, with no error. | The note for a look on `gl` says what happens. |
| 62 | Obtainium imports the link's present form | With Obtainium installed, `reap apply --reimport`. In the Import apps dialog open Raw JSON: it starts with `[{"id":` and ends with the pack's last entry. Tap Continue: Obtainium says it imported as many apps as the pack has entries (84 for `v9.0.0`). Then read its app list over adb ([obtainium.md](obtainium.md#what-reap-cant-verify)): every pack entry is there, written since the tap, with the pack's address and settings, backslashes included. | An "Invalid input" message, no dialog, or a changed expression means the query form is read differently from Dart's source: go back to the path with every sign escaped, which is known to work, in more links ([obtainium.md](obtainium.md#how-long-a-link-can-be)). |
| 63 | Several links make several dialogs, and every part is imported | Needs a pack over the limit, or `LIMIT` in `src/reap/obtainium/link.py` lowered to 60000 for the test, which makes two links of `v9.0.0`. `reap apply --reimport` twice: once with Obtainium force-stopped, once with it open. Each time two Import apps dialogs come, and after Continue in both, the two "Imported" counts add up to the pack's entries, and its app list, read over adb, has every one written since. | If the second dialog doesn't come when Obtainium starts cold, reap opens Obtainium before it sends the first link. If it doesn't come either way, the second part waits for the next `reap apply`. |
| 64 | RetroArch loads a folder's shader preset before a core's, and a core's before the one for every game | With `video_driver = "vulkan"` and shaders on, save a different preset as `global.slangp`, `Snes9x/Snes9x.slangp` and `Snes9x/snes.slangp` in RetroArch's `config` folder. Start an SNES game: it shows the last. Remove that file and start it again: it shows the core's. Remove that too: it shows the global one. | reap skips a built-in look for the systems your own preset covers ([settings.md](settings.md#shaders)), and which systems those are goes by this order. If it differs, the levels in [writing.md](writing.md#retroarchs-shader-presets) and the stored scan's `layering` are wrong. |

### Results

| # | result | where and when |
|---|---|---|
| 1 | passed | one device of each target model, 2026-10-12 ([Recorded properties](#recorded-properties)) |
| 2 | passed; staged in `/data/local/tmp/reap/` | the Nova, Android 13, 2026-10-12 |
| 3 | passed | the Nova, Android 13, 2026-10-12 |
| 4 | passed for an import of the installed apps, with ids rewritten to their packages; see the notes below | the Nova, Android 13, 2026-10-12 |
| 4 | the whole pack, ids unchanged: RetroArch (placeholder `487343354`) showed as "Not Installed" although adb had installed it; one Install tap fixed it ([obtainium.md](obtainium.md#updates)). See the notes below | the Thor, Android 13, 2026-10-14 |
| 5 | Android asks before Obtainium updates an app that adb installed. The `adb install -r` half is n/a: it needs Android 14+ | the Nova, Android 13, 2026-10-12 |
| 6 | passed: the whole standard v7.19.0 pack (65 entries) as one 110,773-byte link; Obtainium showed "Imported 65 apps". See the notes below | the Nova, Android 13, 2026-10-13 |
| 6 | passed: the whole dual-screen v7.19.0 pack (69 entries) as one 117,537-byte link, sent by reap; Obtainium reported 69 apps imported. See the notes below | the Thor, Android 13, 2026-10-14 |
| 7 | passed: RetroArch with `pm grant`; Obtainium's app op shows `allow`, and its update installed with no "install unknown apps" screen | the Nova, Android 13, 2026-10-12 |
| 8 | deferred to the settings revision | the Thor |
| 9 | passed, from the earlier project: a `settings.ini` pushed into DuckStation's `Android/data` folder landed there. The app ignored it, which is a separate fact ([scanning.md](scanning.md#starting-facts)) | the Nova, Android 13, 2026-09-17 |
| 13 | passed, with reap copying into the existing file: after `apply` wrote 13 keys, RetroArch's `retroarch.cfg` kept its owner (uid 10113) and mode 660; RetroArch read the binds, and a setting changed in its menu followed by a normal quit rewrote the file (its time and size changed, `menu_show_advanced_settings` went to `"false"`) with every key reap wrote still in it, and the next `plan` listed nothing. The first try, pushing the file and moving it over the old one, had failed this half: the file became the adb shell user's (uid 2000, mode 644, group 1078), which RetroArch's process (groups 3003, 1023 and 1015) could read but not write, so a normal quit with `config_save_on_exit = "true"` left it untouched | the Nova, Android 13, 2026-10-21 |
| 15 | passed: `dumpsys activity permissions` lists each app's persisted picker grants under its uid: ES-DE's data folder (`primary:ES-DE`) and ROM folder (`75D7-DC5F:ROMs`), and Azahar's, Cemu's and DuckStation's picked folders | the Thor, Android 13, 2026-10-14 |
| 15 | passed: right after ES-DE's first-run wizard (all-files access, then Android's folder picker for the data folder and for the ROM folder, each any folder, each with a persistable grant, then an optional "create system directories" step), the two grants `6AA3-1574:ES-DE` and `6AA3-1574:ROMs` appeared under ES-DE's uid; nothing was created under `Android/data`, and an existing data folder with `settings/es_settings.xml` was accepted as is | the Nova, Android 13, 2026-10-14 |
| 12 | passed: on an exFAT card, reap (as the adb shell user) created a folder's file and wrote existing ones: ES-DE's gamelists under `ES-DE/gamelists/`, 11 of them, each read back | the RP5, Android 13, 2026-12-24 |
| 21 | passed: under ARMSX2's uid the table lists `ROMs/ps2`, `BIOS/sony_playstation_2` and the data folder picked in its setup, and the next `plan` listed no pick | the RP5, Android 13, 2026-12-24 |
| 22 | passed for a folder picked in setup's Custom folder: `Emulators/ARMSX2` holds `PCSX2-Android.ini`, and with `data_folder` naming it `plan` notes `armsx2 keeps its saves in .../Emulators/ARMSX2/memcards` | the RP5, Android 13, 2026-12-24 |
| 24 | passed: `versionName=3.0.5` | the RP5, Android 13, 2026-12-24 |
| 25 | passed: after one launch with no tap both files were there within the 30 s, Dolphin's own (`u0_a105`, mode 660), and still so after reap wrote them. The time wasn't measured, and `GFX.ini`, which the check asks for too, wasn't looked at | the RP5, Android 13, 2026-12-24 |
| 26 | passed in the `xbox` arrangement: `ControllerNumber: 1`. `retro` wasn't looked at | the RP5, Android 13, 2026-12-24 |
| 29 | passed: `ISOPaths = 1`, `ISOPath0` is the address of `ROMs/gc`, and `plan` listed no pick | the RP5, Android 13, 2026-12-24 |
| 32 | passed for the files: `emu.cfg` and `data`, and no `mappings`. Whether it showed a dialog wasn't asked | the RP5, Android 13, 2026-12-24 |
| 33 | passed in the `xbox` arrangement: `mappings/Android_Xbox Wireless Controller.cfg`, `version = 4`, but `triggers = 17,18,22,23`. `retro` wasn't tried | the RP5, Android 13, 2026-12-24 |
| 36 | passed for the table: `ROMs/dreamcast` and `ROMs/naomi` under Flycast's uid. The game list wasn't looked at | the RP5, Android 13, 2026-12-24 |
| 41 | passed: `ROMs/xbox` under hakuX's uid, and `plan` listed no pick for it | the RP5, Android 13, 2026-12-24 |
| 49 | passed for the copy: two BIOSes, each with its `.mec`, in `Android/data/com.armsx2/files/bios`, and `plan` no longer asks. No game has been started yet | the RP5, Android 13, 2026-12-24 |
| 51 | DuckStation 0.1-8969 imports a file: `scph5501.bin`, picked by the user, is in `Android/data/com.github.stenzek.duckstation/files/bios` under the name of its MD5, and its grants hold `ROMs/psx` alone | the RP5, Android 13, 2026-12-24 |
| 52 | passed on the Snapdragon 865: with `video_driver = "vulkan"`, an N64 game (mupen64plus_next, the GLES 3 build) and a Saturn game (yabasanshiro) both worked. Not tried on an 8 Gen 2 | the RP5, RetroArch 1.22.2, 2026-12-24 |
| 55 | passed: the three-line preset in `RetroArch/config/Snes9x/snes.slangp` gave an SNES game the CRT look. `dataDir` and `bundle_assets_dst_path` were both `/data/user/0/com.retroarch.aarch64` | the RP5, RetroArch 1.22.2, 2026-12-24 |
| 55 | read only, no preset loaded: `dataDir` and `bundle_assets_dst_path` are both `/data/user/0/com.retroarch.aarch64` on a second model, and `video_shader_dir` is `shaders` under it | the Nova, Android 13, RetroArch 1.22.2, 2026-12-25 |
| 56 | the first half passed: with the switch true in `Snes9x/snes.cfg` and false in `retroarch.cfg`, an SNES game had the shader and an NES game didn't. The second half, `"false"` in a folder over a core's preset, wasn't looked at | the RP5, 2026-12-24 |
| 57 | half: after the unpacking the record was the versionCode, 1763607214. Not timed: it needs a fresh install | the RP5, 2026-12-24 |
| 57 | read only: the record was the versionCode, 1763607214, on an install of 2026-10-12. Not timed: not a fresh install | the Nova, 2026-12-25 |
| 58 | passed: RetroArch wrote over the file adb had made, kept the `#reference` line as the same absolute path, and wrote `warpY = "0.000000"` and `sat = "1.200000"`. It writes a number even where it equals the referenced preset's own. Over a look of several presets it wasn't tried | the RP5, 2026-12-24 |
| 59 | passed: after an SNES and an NES game and RetroArch closed, the preset, the override and `retroarch.cfg` were byte for byte what was written | the RP5, 2026-12-24 |
| 60 | three looks passed, one system of each, though not by `reap apply`: a script gave reap's settings step RetroArch's lines alone, on the branch that built the setting, and it wrote the driver, and the preset and the switch for the SNES (`crt`), the Game Gear (`lcd-grid`) and the Game Boy (`game-boy`). The user started a game of each ("All three look right"), and a second plan of RetroArch's settings listed nothing. Later that day `main`'s reap wrote the other ten systems' looks, and none of those was reported seen in a game. `game-boy-advance` and `game-boy-color` weren't looked at on any device, so no system has either by default | the RP5, RetroArch 1.22.2, 2026-12-24 |
| 61 | passed as far as it shows: under `gl` an SNES game looked as it does without the preset, and both files were unchanged | the RP5, 2026-12-24 |

- Checks 2–7 ran on the Nova, which was wiped to serve as the test device.
- Check 4 on the Nova:
  - Obtainium showed its first-run screens first (the notification prompt, then a welcome dialog), and
    then the import dialog.
  - After the import, RetroArch showed as installed under its real package name, and the four track-only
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
  - After the import, the dialog came back once more, and a second import also said 65.
  - RetroArch and Obtainium showed as installed. RetroArch had earlier been updated through Obtainium
    itself, so this doesn't show whether Obtainium matches RetroArch's pack id `487343354` to a copy
    installed by adb (check 4).
- Checks 4 and 6 on the Thor, with reap's own sending code:
  - Obtainium had been uninstalled. RetroArch (`com.retroarch.aarch64`, 1.22.2_GIT, versionCode
    1763607214) had been installed by adb on 2026-04-27 and never updated since.
  - reap ran with no `config.yaml`, so it installed only Obtainium 1.6.17, granted its app op and sent
    the whole dual-screen pack. It printed the "sent pack" line and exited 2, and
    `/data/local/tmp/reap/` was empty afterwards.
  - Obtainium started cold on the link: the notification prompt, its welcome screens, then the import
    dialog ("Import apps", with Cancel and Continue).
  - The first send imported nothing: Continue did nothing visible, and the dialog was then closed by
    accident. reap had recorded the send, since it can't see the tap, so `reap apply --reimport` sent
    the pack again, to the open Obtainium.
  - The dialog came back. The first Continue press showed as pressed, but the dialog stayed open, with
    nothing in logcat. A second press imported 69 apps, and the dialog didn't come back. The cause isn't
    known. It isn't the Raw JSON section, which was closed at the first failure, nor the link's size:
    the dialog's Raw JSON showed the pack's last entry, so the whole link arrived. Obtainium 1.6.17
    closes the dialog first thing on Continue (`GeneratedFormModal` in
    `lib/components/generated_form_renderer.dart`). The Nova didn't show this.
  - Flutter logged "Null check operator used on a null value" in `_WidgetsAppState._onUnknownRoute`
    when the link reached the open Obtainium; it didn't stop the import.
  - RetroArch (AArch64) showed as "Not Installed". Other pack apps that adb had installed, whose pack
    ids are their packages (Vita3K, Azahar and melonDS, for example), were recognised: Obtainium's
    background check logged "App will not be installed silently: Obtainium is not the installing
    package (current installer: null)" for each.
  - Tapping Install on RetroArch's entry: Obtainium downloaded the build, and Android asked "Do you
    want to update this app?". After Update, Obtainium showed RetroArch as installed. `dumpsys package`
    showed the same versionCode and versionName, the same `firstInstallTime` (so it kept its data), a
    new `lastUpdateTime`, and `installerPackageName=dev.imranr.obtainium`.
  - Its entry in Obtainium then showed "A pseudo-version is in use", "1.22.2 Installed / Latest" and
    the file name `72917211-RetroArch_aarch64.apk`. Obtainium 1.6.17 shows that notice for a track-only
    app, or for an installed one whose `versionDetection` setting is off (`isVersionPseudo` in
    `lib/models/app.dart`). The pack sets `versionDetection: true` for RetroArch, so Obtainium turned it
    off itself when it installed the app. Why isn't verified.
  - Why the Nova looked different: its check 4 imported ids rewritten to real packages, an approach
    dropped on 2026-10-13, and its check 6 imported into that same Obtainium, which already tracked
    RetroArch. The Thor's was the first run with a fresh Obtainium and the ids unchanged.
  - A second `reap plan` printed "nothing to do" and exited 0: the `firstInstallTime` reap had recorded
    for Obtainium matched the device's.
- Check 15: neither result recorded the lines' exact shape. reap reads the table as `uri_grants` does:
  every tree URI in the lines under the app's `* UID <uid> holds:` header, skipping one marked as not
  persisted, each decoded to a folder on the primary volume or an SD card
  ([writing.md](writing.md#where-a-place-is-now)). On the RP5 a kept grant is three lines: `UriPermission{<hash> <uri> [user 0]
  [prefix]}`, then `targetUserId=… sourcePkg=… targetPkg=…`, then `mode=… persistable=0x3 persisted=0x1 persistedCreate=…`. The dump can
  stop part way with a Java exception, and the grants after that point are then missing: a grant with no owner, which the picker leaves behind
  after it has shown Dolphin's own folder, does it. `am force-stop com.android.documentsui` takes that grant away.
