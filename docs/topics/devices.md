# Devices

## Target models

reap's built-in model profiles are written for the four models below, its **target models**.

The [open checks](#open-checks) test Android and app behaviour, not the handheld. All four run
Android 13 and get the same app builds, so checks 2–7 need one device and stand for all four. They ran
on the Nova. Check 4 was answered on the Thor, which also ran check 6 with the dual-screen link.
A check that depends on the model or its chipset names it. A check runs again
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
  in each of four. The earlier probe's raw captures have the key first on the DMG and on the Thor too, one pull of each trigger
  in each arrangement. Its summary, which is what reap imported, kept only the axis for the Thor, so the Thor's facts hold the axis
  alone until `reap-scan models probe --slots l2,r2` is run on it.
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

What reap relies on that no device has shown. Each says what reap, or you, would do differently if it failed, then how to
look. A check is here only while both hold: no result, on any device, answers it, and something would change.
What tests Android or an app, not the handheld, isn't repeated on another model or for another file.

One is worth running on purpose: 52, which holds back Vulkan, and so every shader, on the Snapdragon 8 Gen 2. 62 needs only the next
`reap apply` that imports the pack, and your tap, 71 to 74 the first that copies your library, 75 a handheld with a card in it, 76 that with `library.artwork` in the config, 77 only a look at a handheld with ES-DE set up, 80 and 81 that and a theme in your workspace's `themes/`, and 82 that and a few minutes in ES-DE's menus. The rest wait for someone who uses that app on such a handheld.

The numbers are kept when a check is answered, so a number that isn't here is in [Results](#results). No check has the number 31.

| # | check | if it fails | how |
|---|---|---|---|
| 5 | Obtainium and reap can take turns updating an app on Android 14 or later | reap stops trying to upgrade that app, and says "updated by Obtainium; update it there". | On Android 14 or later, which none of the target models ran when read: let Obtainium update one app, then `adb install -r` a newer build. |
| 8 | WatermelonDS uses both of the Thor's screens with its settings at their defaults | reap lists the setting to change, for you to do by hand: every WatermelonDS key is private. | Launch a DS game on the Thor. `external_display_mode` is `melon_dual_ds`, which drives a secondary display when the system offers one; the dual-screen preset is off. |
| 11 | Going to the background makes Cemu write `settings.xml` | `plan` asks you to open Cemu once and leave it, where reap would otherwise do that itself. It matters once Cemu has a mapping, which it hasn't. | Launch Cemu once, press Home, wait, then force-stop it, and look for the file ([writing.md](writing.md#closing-an-app)). |
| 18 | ES-DE accepts a gamelist reap created | reap writes the file in another form, taken from ES-DE's source. Until then a system could start in ES-DE's default emulator, not the one your config names. | Enable a system whose wanted emulator isn't ES-DE's default (`sony_playstation` on DuckStation), let `reap apply` create its gamelist, and start ES-DE: no `<INVALID>` dialog at start, and the system's alternative-emulator menu shows the label reap wrote ([writing.md](writing.md#a-frontends-emulator-for-each-system)). |
| 20 | ARMSX2's default controls match `controls.layout: xbox` | `plan` lists the four face buttons for you to set in ARMSX2, where it now says nothing because the app starts with them. | On the RP5 in the `xbox` arrangement, with nothing changed in ARMSX2: Cross is the south button, Circle east, Square west, Triangle north. |
| 27 | Dolphin takes the binds reap writes | The control names reap writes, or the mapping's slots, are corrected from Dolphin's source. Until then a button does nothing, or the wrong thing, in every GameCube game. | In a GameCube game, every button, both sticks, the d-pad, and a light and a full press of each trigger. |
| 28 | An app needs its system's own ROM folder picked | If a game starts with only `ROMs` picked, `plan` stops asking you for a pick for each system. If it doesn't start with `ROMs/gc` picked, `plan` asks for the wrong folder. | With ES-DE installed: a GameCube game starts from it with `ROMs/gc` picked in Dolphin, and doesn't with only `ROMs` picked. |
| 34 | Flycast takes the hotkeys and face buttons reap writes | The form reap writes them in is corrected from Flycast's source. If only Select+R2 fails, that is the form of a trigger that sends a key and an axis, as every target model's do. | After an `apply`, in a Dreamcast game: Select+X opens the menu, Select alone doesn't, X still works, Select+R2 turns fast-forward on or off once for each pull, slow or fast, and A, B, X, Y are south, east, west, north. |
| 37 | ES-DE starts Flycast's games | reap writes another of ES-DE's commands for these systems, or `plan` says they don't start from ES-DE. | With `ROMs/dreamcast` and `ROMs/naomi` picked in Flycast, start a Dreamcast and a NAOMI game from ES-DE. Whether `ROMs` alone would do is check 28's. |
| 38 | A NAOMI game uses the Dreamcast's pad file | reap writes the pad's `_arcade` file too. | With no `_arcade` file in `mappings/`, the hotkeys work in a NAOMI game. |
| 40 | ES-DE starts hakuX's games | The launch needs something hakuX's source didn't show: `plan` tells you to start Xbox games from hakuX, not from ES-DE. | With `ROMs/xbox` picked in hakuX, start an Xbox game from ES-DE. Whether `ROMs` alone would do is check 28's. |
| 42 | hakuX's own button map follows position on the RP5 | `plan` lists hakuX's swap of A with B and X with Y for this model, and the reading behind its `by_keycode` is corrected. | In the Xbox arrangement, with nothing changed: Settings > Physical controllers > the pad > Test, then press the south button. It shows A. |
| 52 | RetroArch's two OpenGL ES cores start under Vulkan on a Snapdragon 8 Gen 2 | That chipset's profile doesn't get `display.backend: vulkan`, so its handhelds get no shader unless you ask, or those two cores get a driver of their own. If it passes, the profile gets Vulkan. | On the Nova, the Thor or the Pocket DMG, with `video_driver = "vulkan"`, start an N64 game (mupen64plus_next) and a Saturn game (yabasanshiro): each shows its picture. The 865 passed ([Results](#results)); this is another GPU and driver. |
| 54 | ARMSX2's and hakuX's display lines lead to the setting | The screen, label or value `plan` tells you to look for is corrected in the scanner that reads it. | Set `display.aspect: "4:3"` and `display.resolution_scale: 2` for both, and `display.filter: nearest` and `display.backend: opengl` for ARMSX2, and follow `plan`'s lines: each screen, label and value is there as written. |
| 60 | The two looks of several presets, `game-boy-advance` and `game-boy-color`, load and look right | The look is corrected, or taken out, and the Game Boy Advance and the Game Boy Color get none by default. If neither loads, the form reap writes such a look in is wrong: a file that lists its passes, where every preset seen so far names one other. If both look right, they become the two systems' defaults. | On Vulkan, `reap apply` with the look for each system, and start a game of each: it shows what its presets show appended one after another in RetroArch's menu, and a second `plan` lists nothing. |
| 62 | Obtainium imports the link's present form, and reap sees it arrive | If Obtainium shows "Invalid input" or no dialog, reap goes back to the path with every sign escaped, which is known to work, in more links ([obtainium.md](obtainium.md#how-long-a-link-can-be)). If Obtainium says it imported the apps but reap doesn't see them, or names some as not as the pack has them, what reap compares is corrected ([obtainium.md](obtainium.md#reading-the-list-back)). | The first `reap apply` with an import to send shows it by itself: tap Continue, and it ends with "Obtainium has pack v9.0.0's 84 apps", or the number it sent. A second `plan` lists no import. |
| 63 | Several links make several dialogs, and every part is imported | If the second dialog doesn't come when Obtainium starts cold, reap opens Obtainium before it sends the first link. If it doesn't come either way, the second part waits for the next `reap apply`. | Needs a pack over the limit, or `LIMIT` in `src/reap/obtainium/link.py` lowered to 60000 for the test, which makes two links of `v9.0.0`. `reap apply --reimport` twice, each time after removing the pack's first and last app from Obtainium, so that reap can see each part arrive: once with Obtainium force-stopped, once with it open. Each time two Import apps dialogs come, and after Continue in both, `apply` says Obtainium has all the pack's apps; if one part is missing, `plan` says which. |
| 65 | ARMSX2 writes a setting changed in the app to its settings copy | ARMSX2's settings copy isn't what its source says: the scanner stops recording `written` for it and ARMSX2 is accepted again, so reap no longer reads it back, and ARMSX2's display lines go back to being listed once. | On a handheld where ARMSX2 is already set up, change Display Mode in the app, then `adb shell cat` the `armsx2-settings.json` in its data folder: `aspectRatio`, under `global`, has the new number, such as 2 for 4:3 ([writing.md](writing.md#reading-a-setting-back)). |
| 66 | Dolphin takes the hotkeys file reap makes | If Select+X does nothing, `Hotkeys.ini` is no use as adb leaves it in Dolphin's folder, or the form reap writes a hotkey in is wrong: the file goes back to Dolphin to make, with a step for you, or the form is corrected from Dolphin's source. If Select alone opens the menu, the chord's form is wrong. | On a handheld where Dolphin was just installed and set up by `reap apply` alone, with nothing changed in Dolphin's settings: in a GameCube game, Select+X opens Dolphin's menu, and Select alone doesn't. |
| 67 | RetroArch reads a core options file reap wrote | If the option keeps its old value, the file is in the wrong place or form, and reap stops writing options until RetroArch's source says why. | With no `config/Gambatte/Gambatte.opt` on the handheld and `cores.gambatte.options: {gambatte_gb_colorization: internal, gambatte_gb_internal_palette: GB - Pocket}` in the config, run `reap apply` and start a Game Boy game: it is drawn in the grey of a Game Boy Pocket. |
| 68 | The Jaguar core at `2x` runs its games at full speed, with the picture whole | The 865's profile, or both chipsets', gets a ceiling of 1 for that core, so it stays at its default ([defaults.md](defaults.md#chipset-profiles)). | On an RP5 with no size of your own set in the core, run `reap apply`, then play a Jaguar game that is heavy to run and one that isn't, with the frame rate shown: each keeps its speed, and the picture is whole and in its shape, as at `1x`. |
| 69 | The Nintendo 64 core at `1280x960` runs at full speed on a Snapdragon 8 Gen 2 | That chipset's profile gets a lower ceiling for the core. | Only once the model's screen is read (`reap-scan models probe --screen`), since nothing sets the size before. On that model run `reap apply` and play a heavy N64 game with the frame rate shown: it keeps its speed. |
| 71 | Your copy tool copies the games when `reap apply` starts it, and the handheld doesn't go to sleep on it | If the tool's progress line doesn't show, reap isn't giving it the terminal. If a second `plan` still lists what was copied, the tool and reap don't compare the same folders. If the copy stalls when the screen goes off, reap keeps the handheld awake while plugged in for the length of the copy, and puts the setting back. | With `library:` in the config and more than an hour of games left to copy, run `reap apply` and leave the handheld alone: the tool's own lines show while it copies, with one that counts up, and it goes on with the screen off. It ends with "games for … systems copied", and a second `plan` lists nothing for the library and gives a time for what you add later ([library.md](library.md#the-long-copy)). |
| 72 | Ctrl-C stops a real copy, and the next `apply` goes on from there | If the tool goes on after reap has ended, or ends with a traceback, reap passes Ctrl-C on in another way. If reap goes on to the artwork, the tool ended with another exit code than 130, and reap has to know that one too. If the next `plan` lists as much as before, finished files aren't kept, and the line that says so goes. | In the middle of the copy of check 71, press Ctrl-C once: the tool ends with one line, reap says that you stopped the copy and how much is left, no artwork copy starts, and the prompt is back with what you type showing. Then `reap apply` copies the rest, and the file that was being written has its full size. |
| 73 | ssh can ask for a password while a copy has the terminal | reap has the tool connect before it hands the terminal over, or says that a library needs an ssh key. | On a computer with no ssh key for the library's machine, run `reap apply` with games left: ssh's question shows each time it is asked, what you type doesn't, and the copy starts. |
| 74 | Your copy tool copies the system files when `reap apply` starts it, and the settings step uses them | If a second `plan` still lists them, the tool and reap don't compare the same files. If an app's copy that `plan` listed fails with `run plan again`, the files arrive under other names or sizes than the report gave, and what reap counts on is corrected. | On a handheld whose `folders.system_files` is empty, with `library:` in the config and RetroArch and a system that needs a BIOS enabled: `reap plan` lists the system files and, on RetroArch's line, `once copied from your library`. `reap apply` ends with "system files for … systems copied", then "retroarch: copied … files". A second `plan` lists neither, and a game of that system starts ([library.md](library.md#the-system-files)). |
| 75 | reap finds the SD card a folder written with `card:` is on | If `plan` says the device has no SD card, `sm list-volumes public` prints something else than reap reads, or adb's user may not run it, and reap reads the card's id another way. | On a handheld with a card in, set `folders.roms: card:ROMs` and run `reap config show`: the row shows `/storage/<the card's id>/ROMs (card:ROMs)`, and `adb shell ls /storage` lists that id ([settings.md](settings.md#a-folder-on-the-sd-card)). |
| 76 | ES-DE shows artwork from a `MediaDirectory` reap set, on the card | If ES-DE shows no pictures, or puts the key back, the form reap writes the folder in is corrected from ES-DE's source; if it can't be made to read the card, `library.artwork: card` goes. If your copy tool refuses, or a second `plan` still lists the artwork, the tool's folder on the card is another than reap's. | On a handheld with a card, where ES-DE has been opened, put `library.artwork: card` in the config and run `reap apply`: ES-DE's `es_settings.xml` gets `MediaDirectory`, and the artwork is copied to `ES-DE/downloaded_media` on the card. Start ES-DE: the pictures show in a system whose artwork was never on internal storage. Close ES-DE and `adb shell cat` its `es_settings.xml`: the key is as reap wrote it, and a second `plan` lists neither ([library.md](library.md#where-the-artwork-goes)). |
| 77 | adb lists ES-DE's two themes folders, and only `linear-es-de` ships in the app | If `modern-es-de` or `slate-es-de` can be chosen in ES-DE with no folder in either place, reap takes them as shipped too, where it now asks you to download them. If adb can't list the downloader's folder, `plan` asks for a theme that is there, and reap looks another way. | On a handheld with ES-DE set up: `adb shell ls /storage/emulated/0/Android/data/org.es_de.frontend/files/themes` and the same for `themes` in ES-DE's data folder; then compare with the themes ES-DE offers in Main menu > UI Settings > Theme. |
| 78 | ES-DE uses the theme and the choices reap wrote, and keeps them | If ES-DE shows another theme or look, the names reap takes from `capabilities.xml` are corrected from ES-DE's source. If a second `plan` has a note on `Theme`, or lists it again, ES-DE undid it, and reap's rule for a theme that is there is wrong. | Download a theme in ES-DE, name it in `apps.esde.theme` with a `variant` and a `color_scheme` that aren't its first, run `reap apply`, open ES-DE and look, close it, and run `reap plan`: it says nothing of `es_settings.xml`. |
| 79 | ES-DE scrapes with the account reap wrote | If ES-DE says the account is wrong, or asks for one, the form reap writes the two keys in is corrected from ES-DE's source. If a second `plan` lists either key again, ES-DE saved it another way, and reap compares it so. | On a handheld with ES-DE set up, name your account in `accounts.screenscraper` and run `reap plan`: it lists `ScraperUsernameScreenScraper` and `ScraperPasswordScreenScraper` as `(absent)`, `(empty)` or `(another)`, then `(secret)`, and no line shows either value. Run `reap apply`, open ES-DE: Main menu > Scraper > Account settings has your user name, and one game scrapes from ScreenScraper. Close ES-DE and run `reap plan`: it lists neither key ([writing.md](writing.md#an-account)). |
| 80 | ES-DE lists and loads a theme adb copied into `themes/` in its data folder, and reap can read how much is free there | If ES-DE doesn't list it, or shows it without its pictures, reap copies into the folder ES-DE's downloader fills instead, where ES-DE can read it and its downloader can't change it. If `plan` can't tell how much room there is, `df` prints something else than reap reads. | On a handheld with ES-DE set up, put a theme it hasn't got in `themes/` in your workspace, name it in `apps.esde.theme`, and run `reap apply`. Open ES-DE: it shows that theme, and Main menu > UI Settings > Theme has it. A second `reap plan` lists nothing of it. This answers 78 too. |
| 81 | With ES-DE's data folder on a card, a theme there doesn't make ES-DE start or browse noticeably slower | reap copies into the downloader's folder, on internal storage. | As 80, on a handheld whose ES-DE data folder is on an exFAT card, next to the same handheld with `linear-es-de`. |
| 82 | ES-DE saves what you change in its menus where reap reads it, and changes no key reap wrote by itself | If a key you changed isn't named in a note, ES-DE saved it elsewhere or later than reap reads, and the next `apply` can write over it. If a note names a key you never touched, ES-DE changes it by itself, and reap has to leave that key out of the rule or know the change, as it does for `Theme`. | On a handheld with ES-DE set up and a config that names a theme with at least two colour schemes, and a `color_scheme`, and two or three of ES-DE's own keys under `raw`: run `reap apply`, open ES-DE, browse, start a game, close ES-DE, and run `reap plan`: it says nothing of `es_settings.xml`. Then choose another one in Main menu > UI Settings > Theme color scheme (not Menu color scheme), close ES-DE, and run `reap plan`: one note says it is left. `reap apply` has nothing to do, and ES-DE still has your choice ([writing.md](writing.md#a-key-you-changed-on-the-device)). |

### Results

| # | check | result | where and when |
|---|---|---|---|
| 1 | Identity properties | passed | one device of each target model, 2026-10-12 ([Recorded properties](#recorded-properties)) |
| 2 | RetroArch can read a staged core | passed; staged in `/data/local/tmp/reap/` | the Nova, Android 13, 2026-10-12 |
| 3 | RetroArch's first launch creates its cores folder | passed | the Nova, Android 13, 2026-10-12 |
| 4 | The Obtainium import works as designed | passed for an import of the installed apps, with ids rewritten to their packages; see the notes below | the Nova, Android 13, 2026-10-12 |
| 4 | The Obtainium import works as designed | the whole pack, ids unchanged: RetroArch (placeholder `487343354`) showed as "Not Installed" although adb had installed it; one Install tap fixed it ([obtainium.md](obtainium.md#updates)). See the notes below | the Thor, Android 13, 2026-10-14 |
| 5 | reap and Obtainium updates live together | Android asks before Obtainium updates an app that adb installed. The `adb install -r` half is n/a: it needs Android 14+ | the Nova, Android 13, 2026-10-12 |
| 6 | The whole pack arrives in one link | passed: the whole standard v7.19.0 pack (65 entries) as one 110,773-byte link; Obtainium showed "Imported 65 apps". See the notes below | the Nova, Android 13, 2026-10-13 |
| 6 | The whole pack arrives in one link | passed: the whole dual-screen v7.19.0 pack (69 entries) as one 117,537-byte link, sent by reap; Obtainium reported 69 apps imported. See the notes below | the Thor, Android 13, 2026-10-14 |
| 7 | The grants take effect | passed: RetroArch with `pm grant`; Obtainium's app op shows `allow`, and its update installed with no "install unknown apps" screen | the Nova, Android 13, 2026-10-12 |
| 8 | WatermelonDS uses both of the Thor's screens with its settings at their defaults | deferred to the settings revision | the Thor |
| 9 | adb can write an app's `Android/data` folder | passed, from the earlier project: a `settings.ini` pushed into DuckStation's `Android/data` folder landed there. The app ignored it, which is a separate fact ([scanning.md](scanning.md#starting-facts)) | the Nova, Android 13, 2026-09-17 |
| 10 | The device reports each app's storage access | answered by the earlier project: `dumpsys package` showed RetroArch's two permissions as granted, `appops get` showed `LEGACY_STORAGE: allow`, and a permission capped below the device's SDK was missing from an app's requested ones (seen on Eden, not on ARMSX2). On the RP5 reap went by the same reads when it wrote RetroArch's files in shared storage (check 60) | the Nova, Android 13, 2026-09-25, by the earlier project; the RP5, Android 13, 2026-12-24 |
| 12 | adb can write a folder on the SD card | passed: on an exFAT card, reap (as the adb shell user) created a folder's file and wrote existing ones: ES-DE's gamelists under `ES-DE/gamelists/`, 11 of them, each read back | the RP5, Android 13, 2026-12-24 |
| 13 | An app reads, and later rewrites, a file reap wrote in its `Android/data` folder | passed, with reap copying into the existing file: after `apply` wrote 13 keys, RetroArch's `retroarch.cfg` kept its owner (uid 10113) and mode 660; RetroArch read the binds, and a setting changed in its menu followed by a normal quit rewrote the file (its time and size changed, `menu_show_advanced_settings` went to `"false"`) with every key reap wrote still in it, and the next `plan` listed nothing. The first try, pushing the file and moving it over the old one, had failed this half: the file became the adb shell user's (uid 2000, mode 644, group 1078), which RetroArch's process (groups 3003, 1023 and 1015) could read but not write, so a normal quit with `config_save_on_exit = "true"` left it untouched | the Nova, Android 13, 2026-10-21 |
| 14 | Writing an SD card by path | answered, and not as expected: RetroArch, with legacy storage, made its own folders for saves in a folder on the card, by path, so it isn't kept to its own folder there. No save file was written in that test. ES-DE, with all-files access, saved the artwork it fetched to the card; its folder there was also picked | the Nova, Android 13, 2026-09-25, by the earlier project; the RP5, Android 13, 2026-12-24 |
| 15 | `dumpsys` shows an app's picker grants | passed: `dumpsys activity permissions` lists each app's persisted picker grants under its uid: ES-DE's data folder (`primary:ES-DE`) and ROM folder (`75D7-DC5F:ROMs`), and Azahar's, Cemu's and DuckStation's picked folders | the Thor, Android 13, 2026-10-14 |
| 15 | `dumpsys` shows an app's picker grants | passed: right after ES-DE's first-run wizard (all-files access, then Android's folder picker for the data folder and for the ROM folder, each any folder, each with a persistable grant, then an optional "create system directories" step), the two grants `6AA3-1574:ES-DE` and `6AA3-1574:ROMs` appeared under ES-DE's uid; nothing was created under `Android/data`, and an existing data folder with `settings/es_settings.xml` was accepted as is | the Nova, Android 13, 2026-10-14 |
| 16 | An app saves over a file reap created in shared storage | answered by check 58: RetroArch saved over a file adb had made in shared storage, so a file there being the adb shell user's doesn't stop an app that has path access. Neither an override saved from RetroArch's menu nor an emulator changed in ES-DE's was looked at by itself. In `Android/data` it does stop it (check 13) | the RP5, 2026-12-24 |
| 17 | RetroArch reads an override at the stored `library_name` | answered by checks 56 and 60: RetroArch read three overrides reap wrote, `Snes9x/snes.cfg`, `Genesis Plus GX/gamegear.cfg` and `Gambatte/gb.cfg` (each look showed, with the switch off in `retroarch.cfg`), so the folder it reads is the stored `library_name`. A core's own file, such as `Snes9x/Snes9x.cfg`, wasn't looked at by itself: RetroArch reads it from the same folder, in the same function (`config_load_override`, `configuration.c:4577`, v1.22.2), which reap's scanner reads at every scan | the RP5, RetroArch 1.22.2, 2026-12-24 |
| 19 | ARMSX2's menu paths and its two-button hotkeys | answered: the user set ARMSX2's hotkeys from `plan`'s six lines and named none that was missing. Whether they work in a game wasn't reported; that part is ARMSX2's own | the RP5, Android 13, 2026-12-24 |
| 21 | ARMSX2's picks are in the grant table | passed: under ARMSX2's uid the table lists `ROMs/ps2`, `BIOS/sony_playstation_2` and the data folder picked in its setup, and the next `plan` listed no pick | the RP5, Android 13, 2026-12-24 |
| 22 | ARMSX2 takes `data_folder` | passed for a folder picked in setup's Custom folder: `Emulators/ARMSX2` holds `PCSX2-Android.ini`, and with `data_folder` naming it `plan` notes `armsx2 keeps its saves in .../Emulators/ARMSX2/memcards` | the RP5, Android 13, 2026-12-24 |
| 23 | ARMSX2 reads a BIOS adb put in its folder | retired: nothing changes if it fails, since reap asks for the BIOS pick in ARMSX2's own setup, which works (check 49) | — |
| 24 | ARMSX2's version name is its tag | passed: `versionName=3.0.5` | the RP5, Android 13, 2026-12-24 |
| 25 | Dolphin's first launch makes its settings files | passed: after one launch with no tap both files were there within the 30 s, Dolphin's own (`u0_a105`, mode 660), and still so after reap wrote them. `GFX.ini` was there too, empty | the RP5, Android 13, 2026-12-24 |
| 26 | A handheld's own pad is controller number 1 | passed in the `xbox` arrangement: `ControllerNumber: 1`. The earlier project's captures have it as 1 in every arrangement of all four models | the RP5, Android 13, 2026-12-24 |
| 29 | reap reads the folders picked in Dolphin | passed: `ISOPaths = 1`, `ISOPath0` is the address of `ROMs/gc`, and `plan` listed no pick | the RP5, Android 13, 2026-12-24 |
| 30 | Dolphin and reap can both write Dolphin's files | answered: after `apply` had written Dolphin's binds, a game folder was picked in Dolphin, which saved it in `Dolphin.ini`; the next plan had only the new layout's four buttons for Dolphin, and that `apply` wrote them. The earlier project saw values it wrote kept after Dolphin was started again | the RP5, Android 13, 2026-12-24; the Nova, 2026-09-19 |
| 32 | Flycast's first launch asks nothing | passed for the files: `emu.cfg` and `data`, and no `mappings`. Whether it showed a dialog wasn't asked; the files are there with no tap, which is all reap needs | the RP5, Android 13, 2026-12-24 |
| 33 | Flycast makes the pad's file at the first press | passed in the `xbox` arrangement: `mappings/Android_Xbox Wireless Controller.cfg`, `version = 4`, but `triggers = 17,18,22,23`. The earlier project saw one press make the file in each arrangement, on the Nova | the RP5, Android 13, 2026-12-24 |
| 35 | Flycast and reap can both write the pad's file | answered by check 13, which is Android's part: written in place, an app's file stays its own, and the app can save over it. The earlier project saw the values it wrote in Flycast's pad file kept after Flycast was started again. That Flycast understands reap's form is check 34 | the Nova, Android 13, 2026-10-21 and 2026-09-19 |
| 36 | Flycast's picked game folders show in the grant table | passed for the table: `ROMs/dreamcast` and `ROMs/naomi` under Flycast's uid. The game list wasn't looked at, and nothing reap does goes by it | the RP5, Android 13, 2026-12-24 |
| 39 | A chord on a trigger that sends a key and an axis works in Flycast | answered by the captures: the key comes before the axis on all four models ([Controllers](#controllers)), which is what the check would have found out. That a pull of R2 turns fast-forward on or off once is part of check 34 | all four models, 2026-09-19 to 2026-12-24 |
| 41 | hakuX's picked folder shows in Android's grant table | passed: `ROMs/xbox` under hakuX's uid, and `plan` listed no pick for it | the RP5, Android 13, 2026-12-24 |
| 43 | hakuX's first start asks only for the games folder | answered by check 41: hakuX's folder was picked in its setup, and read back. Which dialogs came with it wasn't noted, and nothing reap does goes by them | the RP5, Android 13, 2026-12-24 |
| 44 | A launch from ES-DE before hakuX's setup opens the setup | retired: nothing changes if it fails, since `plan` lists hakuX's pick either way | — |
| 45 | The Back button opens hakuX's menu | retired: nothing changes if it fails. reap neither writes nor lists anything for hakuX's menu; that Back opens it is read from its source ([scanning.md](scanning.md#starting-facts)) | — |
| 46 | adb can list, compare and copy files | answered: `apply` listed the system files on the card, copied them with `cp`, `stat` and `mv -n`, and gave each its name; and shared storage finds `DCIM` asked for as `dcim`. `cmp` wasn't looked at by itself | the RP5, Android 13, 2026-12-24 |
| 47 | A core reads a file reap copied | answered by checks 55 and 60: RetroArch reads files adb and reap put in its folders in shared storage, where its system folder is too. No game that needs a BIOS was reported started | the RP5, 2026-12-24 |
| 48 | An app reads a file adb put in its own storage, and still saves beside it | answered by checks 13 and 32: an app can read a file adb made in its `Android/data` folder, and it can save beside it, since reap copies only into a folder the app made itself, as Flycast made `data`. No NAOMI game was started | the Nova, 2026-10-21; the RP5, 2026-12-24 |
| 49 | ARMSX2's setup takes the folder reap names | passed for the copy: two BIOSes, each with its `.mec`, in `Android/data/com.armsx2/files/bios`, and `plan` no longer asks. No game was reported started | the RP5, Android 13, 2026-12-24 |
| 50 | WatermelonDS starts with a BIOS of yours | answered: the BIOS folder was picked where the instruction says, and read back. That a renamed `BIOS7.BIN` isn't taken, and the DSi profile, rest on WatermelonDS's source. No DS game was reported started | the RP5, Android 13, 2026-12-24 |
| 51 | Where DuckStation takes its BIOS | DuckStation 0.1-8969 imports a file: `scph5501.bin`, picked by the user, is in `Android/data/com.github.stenzek.duckstation/files/bios` under the name of its MD5, and its grants hold `ROMs/psx` alone | the RP5, Android 13, 2026-12-24 |
| 52 | RetroArch's two OpenGL ES cores start under Vulkan | passed on the Snapdragon 865: with `video_driver = "vulkan"`, an N64 game (mupen64plus_next, the GLES 3 build) and a Saturn game (yabasanshiro) both worked. On an 8 Gen 2 it's still [open](#open-checks) | the RP5, RetroArch 1.22.2, 2026-12-24 |
| 53 | RetroArch shows the whole multiple the rule names | never looked at, and kept as a note on the rule ([defaults.md](defaults.md#settings)), not as a check to run: it would show itself, as a picture that looks small | — |
| 55 | A preset that names the bundled shaders loads | passed: the three-line preset in `RetroArch/config/Snes9x/snes.slangp` gave an SNES game the CRT look. `dataDir` and `bundle_assets_dst_path` were both `/data/user/0/com.retroarch.aarch64` | the RP5, RetroArch 1.22.2, 2026-12-24 |
| 55 | A preset that names the bundled shaders loads | read only, no preset loaded: `dataDir` and `bundle_assets_dst_path` are both `/data/user/0/com.retroarch.aarch64` on a second model, and `video_shader_dir` is `shaders` under it | the Nova, Android 13, RetroArch 1.22.2, 2026-12-25 |
| 56 | The shader switch works from one folder's override | the first half passed: with the switch true in `Snes9x/snes.cfg` and false in `retroarch.cfg`, an SNES game had the shader and an NES game didn't. That `"false"` in a folder stops a core's preset wasn't looked at, and is answered by this and the source: the folder's switch is the one RetroArch goes by, and with it off it looks for no preset (`gfx/video_shader_parse.c:3089-3090`, v1.22.2) | the RP5, 2026-12-24 |
| 57 | How long RetroArch takes to unpack its shaders | after the unpacking the record was the versionCode, 1763607214. How long it takes was never timed, and needs no check: where 180 seconds isn't enough, `apply` says so and holds the presets ([writing.md](writing.md#retroarchs-shader-presets)) | the RP5, 2026-12-24 |
| 57 | How long RetroArch takes to unpack its shaders | read only: the record was the versionCode, 1763607214, on an install of 2026-10-12. Nothing was timed | the Nova, 2026-12-25 |
| 58 | RetroArch saves over a preset reap made | passed: RetroArch wrote over the file adb had made, kept the `#reference` line as the same absolute path, and wrote `warpY = "0.000000"` and `sat = "1.200000"`. It writes a number even where it equals the referenced preset's own. Over a look of several presets it wasn't tried; no system has one by default | the RP5, 2026-12-24 |
| 59 | Playing leaves a preset and its override as they were | passed: after an SNES and an NES game and RetroArch closed, the preset, the override and `retroarch.cfg` were byte for byte what was written | the RP5, 2026-12-24 |
| 60 | Each built-in look, written by reap | `crt`, `lcd-grid` and `game-boy` passed, one system of each, though not by `reap apply`: a script gave reap's settings step RetroArch's lines alone, on the branch that built the setting, and it wrote the driver, and the preset and the switch for the SNES (`crt`), the Game Gear (`lcd-grid`) and the Game Boy (`game-boy`). The user started a game of each ("All three look right"), and a second plan of RetroArch's settings listed nothing. Later that day `main`'s reap wrote the other ten systems' looks, and none of those was reported seen in a game; they use two of the same three looks, so they aren't checked one by one. `game-boy-advance` and `game-boy-color` are still [open](#open-checks) | the RP5, RetroArch 1.22.2, 2026-12-24 |
| 61 | A Slang preset under the `gl` driver does nothing | passed as far as it shows: under `gl` an SNES game looked as it does without the preset, and both files were unchanged | the RP5, 2026-12-24 |
| 64 | RetroArch loads a folder's shader preset before a core's, and a core's before the one for every game | answered by RetroArch's source: it tries the game's preset, the content folder's, the core's, then the one for every game, and stops at the first it finds (`video_shader_load_auto_shader_preset`, `gfx/video_shader_parse.c:2843-2927`, v1.22.2). reap's scanner reads that order at every scan and stops if it changes | source, 2026-12-25 |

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
    accident. reap had recorded the send, since it couldn't see the tap then, so `reap apply --reimport` sent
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
