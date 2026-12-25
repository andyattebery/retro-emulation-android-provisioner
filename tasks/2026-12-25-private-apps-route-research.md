# Research: ways into the apps reap can only list by hand

## Status: Done
Started: 2026-12-25 16:48 CST · Updated: 2026-12-25 17:12 CST
All five apps and adb's limits are read and written up; the design view draws on this file.

## Goal
For ARMSX2, WatermelonDS, melonDS, hakuX and DuckStation: every way a computer can get a setting into the app over adb,
without root, other than a person tapping through its settings; where each of reap's settings lives; what the app does
with a file put where it reads; and what scripted taps would need. Input to `plans/2026-12-25-private-apps-route-design.md`.
The run's own record is `tasks/2026-12-25-private-apps-route.md`.

## Method

- **Sources,** each a clone in the session scratchpad at the commit reap's stored scan names:

  | app | release | commit | read from |
  |---|---|---|---|
  | ARMSX2 | `3.0.5` | `c1bd6b2a6f3f5d1f204aa04a06629ce9177d1fe1` | `github.com/ARMSX2/ARMSX2`, the Android app's Kotlin, manifests and `native-lib.cpp`; other files one at a time |
  | WatermelonDS | `0.8.1` | `5545a7585ea015253fcd68b7c743409f967a5ea2` | `github.com/SapphireRhodonite/WatermelonDS`, whole |
  | melonDS | `2.0.1` | `5ec3648d68382dea9c17d6fbf02544e5c2c0afed` | `github.com/rafaelvcaetano/melonDS-android`, whole |
  | hakuX | `v1.3.0` | `a90f01ee4629977b36a76175cbd781d383056293` | `github.com/rfandango/hakuX`, whole |
  | DuckStation | `0.1-8969` (the build the pack installed on the RP5) | `611bb8fb4fb68ad93c3ccc2981a3d7836e085ee9` | `github.com/stenzek/duckstation`: the shared core only. The Android app's own code isn't public. `git describe --match 0.1` names this commit `0.1-8969`; that the app's native library is built from it is inferred from the number |

- **Who read:** one subagent on Opus for each of ARMSX2, the melonDS family, hakuX and DuckStation, and one for what adb
  can do on Android 13. Each wrote its findings with a file and line for every fact. The facts a decision rests on were
  then read again here, at the lines cited; the sections below say which.
- **Marks:** *read* is what the source says at the line given; *inferred* is a conclusion, with what it rests on; *seen*
  is something a person saw on a device, with the device and the day; *device check* is what only a device can show.
- **Nothing was built or run, no APK was opened and no device was used.**
- **These are research notes, not reap's data.** A fact reaches reap's data only through a scanner that reads it again at
  each release; the design says which scanner reads what.

## Where the 24 by-hand lines went

The RP5's first `reap apply` (2026-12-24 00:01 CST) listed 24 by-hand lines; reap recorded each, so they are in the RP5's
`state.json` (`var/rp5-gift/var/devices/2d469d9a/state.json` in the main checkout, `settings.<app>.listed`, entries stamped
06:01 UTC). Folder picks are a separate count: eleven more lines, listed two minutes later.

| app | lines | which |
|---|---|---|
| DuckStation | 10 | `hotkeys.modifier`, the six hotkeys, `controls.layout`, `folders.roms`, `folders.system_files` |
| ARMSX2 | 7 | the six hotkeys, `controls.layout` |
| WatermelonDS | 6 | five hotkeys (it has no frame-rate hotkey), `controls.layout` |
| hakuX | 1 | `controls.layout` |
| melonDS | 0 | not installed: WatermelonDS is the DS default |

- **What the user did by hand** (`tasks/2026-12-23-rp5-run.md`, 2026-12-24): ARMSX2's six hotkeys; WatermelonDS's five;
  DuckStation's setup, its hotkeys but the exit, and "i had to auto configure the controller". hakuX had no game, so its
  line was left.
- **Lines that asked for nothing:** on the RP5 in the Xbox arrangement the south button sends `BUTTON_A`
  (`src/reap/data/models/rp5.json`), and ARMSX2 and hakuX both start with their A or Cross there. Their `controls.layout`
  lines were listed anyway, because a by-hand line with no key has no default for reap to compare with.
- **A display setting adds a line** for each of these apps once you set one: none was set on the RP5 that night.

## hakuX v1.3.0

`K/` is `android/app/src/main/java/com/rfandango/haku_x/`; `strings` is `android/app/src/main/res/values/strings.xml`.
Read by the subagent; read again here: `K/data/Controllers.kt:268-273`, `K/data/hdd/Backup.kt:131-139`,
`native/app/present.c:109-121`, `K/LauncherActivity.kt:114-131`, `K/ui/common/Components.kt:226-259`, and that no file under
`android/app/src/main` holds `testTag`.

### Ways in other than its settings screens: none that carries a setting

| candidate | what the source shows | verdict |
|---|---|---|
| a settings import or export | every document or folder picker in the app takes a games folder, a logs folder, a GPU driver zip, a dashboard zip or ISO, a disk image, a backup or a console dump (`K/ui/setup/SetupScreen.kt:41`, `K/ui/settings/SettingsScreen.kt:115`, `:129`, `K/ui/driver/GpuDriverScreen.kt:56`, `K/ui/hdd/HddScreen.kt:102-127`); none writes the preferences, `controllers.json` or `overlay_layout.json` (inferred from each consumer) | none |
| the Hard disk backup zip | restore skips every entry not under `hdd` or `states` (`K/data/hdd/Backup.kt:133-139`) and replaces the whole disk, saves included (`:162-165`) | carries no setting, and isn't harmless |
| the 0.3.x migration | takes four paths from `[sys.files]` of `x1box/xemu.toml`, a disk image and three console dumps (`K/data/PreviousVersion.kt:23-67`); every other section of the file is skipped (`:58-62`) | no setting, no button map |
| a launch intent | only `LauncherActivity` is exported (`android/app/src/main/AndroidManifest.xml:30-49`); it builds a new intent for the core with the disc alone (`K/LauncherActivity.kt:114-131`), and the core's `scale=`, `aspect=` arguments come from the preferences (`K/NativeCoreActivity.kt:235-264`) | a launch carries a game and nothing else |
| a file beside a game, or in `Android/data` | the scan keeps `.iso`, `.xiso`, `.cso`, `.cci` (`K/data/GameScanner.kt:25`); `Android/data/<pkg>/files` is read for `x1box/` and `gpu_drivers/` only (`K/data/PreviousVersion.kt:23`, `K/data/hdd/ConsoleFiles.kt:77`, `K/GpuDriverHelper.kt:30`) | none. A GPU driver zip adb puts in `gpu_drivers/` is listed, and takes one tap to use |
| per-game overrides | private `shared_prefs/per_game_settings.xml` (`K/data/GameSettings.kt:28-35`) | private |
| a system property | `debug.hakux.present` holding `bilinear` or `sgsr` overrides the upscale filter while a game shows, `fxaa` or `nofxaa` FXAA (`native/app/present.c:111-122`, `:171-172`); read with no debug-build condition (`hw/xbox/hle/prop.h:20-29`). adb's shell may set a `debug.` property, and it is gone at reboot (Android's rule) | a tap-free way to one setting, until the next reboot, which the settings screen doesn't show. The author documents these as debugging aids (`HANDOFF.md:38-39`). Not aspect, scale or binds: those come only from the launch arguments (`native/app/present.c:56-59`, `native/core/options.c:45-47`) |
| Android's own backup | `allowBackup="false"` (`AndroidManifest.xml:21`), target SDK 36 | see "What adb can do" below |

### Where reap's settings live

| setting | stored | starts as | reached by |
|---|---|---|---|
| `controls.layout` | private `files/controllers.json` (`K/data/Controllers.kt:208`, `:353-378`) | by keycode: Xbox A on `BUTTON_A` (`:270-273`), with no exception per device | taps: "Swap A/B and X/Y" |
| `controls.on_screen` | no stored setting: `val shown = controlsShown ?: !hasPad` (`K/NativeCoreActivity.kt:710-715`), hidden while a pad is connected | hidden on a handheld (device check: that it counts a built-in pad) | nothing to set |
| `display.aspect` | `x1box_prefs.xml` `aspect_ratio` | `auto` | taps |
| `display.filter` | `upscale_filter` | `bilinear`, the one value reap maps | nothing to set |
| `display.resolution_scale` | `render_scale`, 1 to 4 | `1` | taps |
| hotkeys | none: the menu opens on Back or Guide | | nothing to set |
| the games folder | Android's picker, in the grant table | | a pick, as today |

- **What a model needs for `controls.layout`** (inferred from `:270-273` and reap's model files): the RP5 and the Nova in the
  Xbox arrangement send `BUTTON_A` from south, so `xbox` is what hakuX starts with and nothing needs setting; the Thor and the
  Pocket DMG send `BUTTON_B` from south, so `xbox` takes the one swap there and `nintendo` nothing. Open check 42 is the same
  fact seen on a device.
- **Reading back:** nothing adb can read holds the settings. At each game start the core logs `aspect ratio <value>`,
  `render scale <n>x` and the filter to logcat under `hakuX-app` (`native/app/app_main.c:569`, `native/core/options.c:47`,
  `native/app/present.c:41`): the values from the app's settings, not a property's override. The settings rows show the
  current value on their second line (`K/ui/settings/SettingsScreen.kt:297-298`).

### Scripted taps

- **The screens are Compose, with fixed paths** (`K/ui/settings/SettingsScreen.kt:142-371`, `K/ui/controllers/ControllersScreen.kt:68-106`,
  `K/ui/controllers/ControllerMappingScreen.kt:202-246`):
  - a display setting: the gear (content description "Settings", `strings:104`), the row ("Aspect ratio" `strings:189`,
    "Resolution scale" `:180`, "Upscaling filter" `:196`), a radio row in a dialog that stores on the tap and closes
    (`K/ui/common/Components.kt:226-259`). No slider.
  - the swap: the gear, "Physical controllers" (`strings:506`), the pad's row, "Swap A/B and X/Y" (`strings:530`).
- **Labels are all a script can match:** no `testTag` anywhere, and content descriptions only on the gear and Back. The strings
  exist in English only (`res/` has `values`, `values-night` and `values-v31`), so they don't follow the device's language.
  reap's stored scan already holds the three display keys' labels, values and `menu_path`.
- **The swap is a toggle that shows no state** (`ControllerMappingScreen.kt:235`), so tapping it twice undoes it. The row "A" on
  the same screen shows its bound key (`:239-246`): a script reads it, taps only if it's wrong, and reads it again.
- **The pad is listed only while connected, under Android's name for it** (`ControllersScreen.kt:33-48`, `:92`, `:102`), which
  reap's model facts hold. The mapping is saved for the pad's model (`K/data/Controllers.kt:235`), so a handheld with two
  arrangements has one for each.
- **What stands in the way:** with no games folder the app shows Setup, which has no way to Settings
  (`K/ui/HakuXApp.kt:95-99`), so the pick comes first; the library opens behind a "Loading games" dialog
  (`K/ui/library/LibraryScreen.kt:637-651`); once, on a Qualcomm device, "A Turnip driver is recommended" (`K/ui/HakuXApp.kt:115-136`).
- **What an update breaks:** a reworded label, a row moved, a dialog changed to another widget, translations added. Each is in a
  file the scanner already reads, so a scan can say so before a device meets it.
- **Device check:** how `uiautomator dump` shows a Compose row (whether a label is a node of its own, whether a radio row says
  it's checked), and whether rows scrolled off the screen are in the dump.

## ARMSX2 3.0.5

`K/` is `platforms/android/app/src/main/java/com/armsx2/`; `CS` is `K/config/ConfigStore.kt`, `RT` is
`K/runtime/MainActivityRuntime.kt`, `CM` is `K/input/ControllerMappings.kt`, `ST` is `K/config/Settings.kt`, `I18` is
`K/i18n/I18n.kt`, `N` is `platforms/android/app/src/main/cpp/native-lib.cpp`, `MF` is the main `AndroidManifest.xml`.
Read by the subagent; read again here: `CS:536-582`, `:604-674`, `K/BackupManager.kt:28-56`, `:112-150`.

### Ways in

| # | way in | what starts it | reaches | doesn't reach | what it overwrites |
|---|---|---|---|---|---|
| 1 | **`armsx2-settings.json` in the data folder** | nothing: read once at the first core start, when the private `config.global` and the flag `config.migrated.folderReconcile` are both absent (`CS:648-663`; called from `kickoffEmucoreInit`, `RT:2539`, which runs only once setup is complete, `RT:3051-3053`, `:3107-3111`) | every global setting (`aspectRatio`, `displayBilinear`, `renderer`, `upscaleFloat` among them, `ST:2046-2047`, `:2142`, `:2198`) and each game's own set | hotkeys, binds, the on-screen controls, the folder choices: `mirrorSnapshot` copies `config.global` and `config.game.*` alone (`CS:604-616`) | nothing: it adds only keys the preferences don't hold (`CS:660`) |
| 2 | **Restore app data,** a zip | `☰` > Settings > App > "Restore app data" (`I18:422`, `K/ui/settings/AppTab.kt:1259`), then Android's document picker; no confirmation; the app restarts itself (`AppTab.kt:1248`) | everything private: `prefs/ARMSX2.xml` is written over the preferences file (`K/BackupManager.kt:119-149`) | the picker's folder grants | each file named in the zip, whole. A preferences file holding a few keys loses every other one, `setupComplete` included |
| 3 | **Import game settings,** a JSON | Settings > App > "Import game settings" (`I18:435`, `AppTab.kt:1344`), the picker, then "Games and global" (`AppTab.kt:1391-1406`) | global settings, laid over those in use, a key not in the file keeping its value (`K/GameSettingsFiles.kt:62-71`); a game's set replaces that game's | hotkeys, binds, the on-screen controls | nothing else |
| 4 | **A mapping profile,** `<data>/inputprofiles/<name>.pad.json` | the drawer's Controls > "Mapping Profiles" > the name (`K/ui/controls/ControllerManagerScreen.kt:121`, `:241-247`); listed from the folder each time the list opens (`CM:854-878`) | the 25 binds and the stick modes, `{"name", "values": {"pad.map.<id>": <keycode>}}` (`CM:782-803`, `:842`); a partial file sets the keys it has (`CM:806-819`) | hotkeys: no file of the kind exists for them | a profile of that name saved in the app wins, and the file is ignored (`CM:854-878`) |
| 5 | `PCSX2-Android.ini` as input | as 1, when the JSON gives no global settings (`CS:664-673`) | what `readFromIni` maps (`ST:1259-1270`) | as 1 | a partial INI makes the core skip its own first-run defaults (`N:568-664`), so 1 is the better way |
| 6 | a launch intent | `.Main` takes a game as data or a `path` extra (`RT:6674-6696`); `LaunchExtras` holds PINE and the GPU driver for one launch (`K/LaunchExtras.kt:13-32`) | no setting | | |
| 7 | PINE, a socket | a launch extra, then `adb forward`; a game running (`K/LaunchExtras.kt:17-20`, `pcsx2/PINE.cpp:997-1014`) | reads and sets live INI values (`PINE.md:100-104`) | a set isn't in `config.global`, so the next game start undoes it (`RT:1145`) | for checking only |
| 8 | Android's own backup | `allowBackup="true"` (`MF:79`), target SDK 37 | see "What adb can do" | | |

- **The backup zip's layout** (`K/BackupManager.kt:33-50`, `:71-101`): `prefs/<name>.xml`, `files/<a file or folder of the data
  folder>`, and a manifest `armsx2-backup.json` that restore skips. Restore checks no version and no package, and fails only on
  a zip with no entry it takes (`:146`). So a zip reap builds, holding `prefs/ARMSX2.xml` alone, is accepted (read). The
  earlier research had `shared_prefs/`; an entry under that name is skipped (`:132`).
- **What a zip built for a fresh install could hold** (inferred): `setupComplete`, `bios`, `romsDirs`, the hotkey and bind
  numbers, `touch.visibilityMode`, and either `config.global` or neither it nor the flag, so that way 1 runs again from an
  `armsx2-settings.json` in the same zip. On an install in use, a sparse preferences file destroys what reap can't read:
  the theme, touch layouts, play time, a game's own binds, recent games.
- **A wrong type is harmful** (inferred from `CS:571`, `:599`, `:656-659`): a known key of the wrong JSON type rejects
  `armsx2-settings.json` whole; the recovery returns without setting its flag, and every global save is refused until the
  file is fixed or gone.
- **The data folder at that moment** is the one chosen in setup, else `Android/data/com.armsx2/files` (`RT:2283-2289`, `:2531`).
  Setup can't write over the file first: `saveGlobal`, the mirror writer and `saveSetupChoices` all refuse until the
  recovery has run (`CS:241`, `:253`, `:636`).

### Reading back

- **`armsx2-settings.json` is rewritten at every global or per-game save** (`writeBackupMirror`, `CS:633-642`, called at `:249`,
  `:255`, `:397`, `:422`), from the live preferences, so it then holds every global key. adb can read the data folder, so reap
  can read ARMSX2's display settings back from it. It never holds the hotkeys, the binds or the on-screen controls.
- **`PCSX2-Android.ini`** is what the last game ran with, pushed at each game start (`RT:1145`).

### Where reap's settings live

| setting | stored | starts as | reached by |
|---|---|---|---|
| the six hotkeys | 48 private numbers, `<prefKey>` and `<prefKey>.mod` (`CM:1104-1205`, `:1227`) | unbound | way 2, or taps |
| `controls.layout` | `pad.map.<id>`, private (`CM:20-62`, `:95`) | Cross on `BUTTON_A` (`CM:25-28`): `xbox` already on a model whose south sends it | way 2 or 4, or taps |
| `controls.on_screen` | `touch.visibilityMode`, private: 0 off, 11 auto, 12 always (`K/ui/touch/TouchControls.kt:83`, `:467-479`) | auto, which hides them while a pad is attached (`:481-486`) | way 2, or taps |
| `display.aspect`, `.filter`, `.backend`, `.resolution_scale` | `config.global` | | way 1 on a fresh install, way 3 after, way 2, or taps |
| the data folder, the ROM folder, the BIOS | setup's pickers | | picks, as today |

### A first start prepared over adb (inferred; nobody has tried it)

`adoptPreparedSetup` (`RT:2111-2133`) marks setup complete when a file in `Android/data/com.armsx2/files/bios` parses as a
console BIOS and the app is started with a game (`extractLaunchUri(intent) != null`, `RT:2967`). The settings file is then
adopted by the ordinary path. So: the BIOS and `armsx2-settings.json` copied in, all-files access granted with `appops`, and
`am start -n com.armsx2/com.armsx2.Main -a android.intent.action.VIEW --es path <a game>`. The ROM folder still needs its
pick for ARMSX2's own library, not for a game started from a frontend (`RT:2974-2976`).

### Scripted taps

- **Compose, no `testTag`:** rows are found by their text. Hotkey and bind names are fixed English in the source (`CM:20-62`,
  `:1104-1205`); tab names, section names and "Clear" follow the device's language, among 20 (`I18:40-62`, `:77-118`).
- **Paths:** `☰` > Settings > the chip "Hotkeys" > scroll > the row; chip "Controls" > open "Button Mapping" > the row; chip
  "Renderer" > "Display & Resolution" (`K/ui/settingshub/SettingsScreen.kt:387-388`, `K/ui/settings/PadTab.kt:463`,
  `K/ui/settings/RendererTab.kt:105`). Not fixed: Settings reopens on the tab last used, a section may have been left open,
  PS2 Mode is another interface (`K/ui/settings/HotkeysTab.kt:66-79`), a boot video and a driver offer may come first.
- **Hotkey capture** is in the activity's `dispatchKeyEvent`, with no check of the event's source or device (`RT:3811-3841`). One
  button binds on its release. Two need the first still held when the second goes down, at least 40 ms later (`RT:137`).
  Capture has no timeout and no cancel, and Back is captured like any key (`RT:3806-3808`).
- **What adb can send** is under "What adb can do": a single key should bind; a chord needs two keys held with a gap.
- **reap's stored labels** for the four display keys match the source (`K/ui/settings/RendererTab.kt:105-108`, `:158`, `:246`,
  `:452-457`). `menu_path` leaves out the `☰` step. The other 46 keys with a path weren't compared.
- **What an update breaks:** a renamed label or tab, a section's open or closed default, a new prompt at start, a row moved to
  another tab. The source notes such moves in its own comments (`SettingsScreen.kt:451-452`).

## WatermelonDS 0.8.1

`J/` is `app/src/main/java/me/magnum/melonds/`, `R/` is `app/src/main/res/`; `SBM` is `J/impl/SettingsBackupManager.kt`, `SPR` is
`J/impl/SharedPreferencesSettingsRepository.kt`, `FSR` is `J/impl/FileSystemRomsRepository.kt`, `REL` is
`app/src/release/java/me/magnum/melonds/debug/ReleaseStateCommandReceiver.kt`. Read here in full: `SBM` (514 lines),
`J/ui/settings/fragments/SystemPreferencesFragment.kt:226-258`, `RomsPreferencesFragment.kt:84-115`, `SPR:1815-1829`,
`R/xml/pref_system.xml:53-58`, `R/values/strings.xml:335-356`, `J/impl/dtos/input/ControllerConfigurationDto.kt`,
`InputConfigDto.kt:1-80`, `J/impl/input/DefaultControllerConfigurationFactory.kt`. The rest is the subagent's read.

### Ways in

| # | way in | what starts it | reaches | doesn't reach | what it overwrites |
|---|---|---|---|---|---|
| 1 | **The settings mirror,** `melonDualDS.opts` in the mirror folder | Settings > System > "Save internal config as a file" turned on with the file already there shows "Previous settings detected"; "Restore" takes it in (`SystemPreferencesFragment.kt:226-253`, strings `:335`, `:353-356`). Four taps from the game list once a ROM folder is picked | every key of the default preferences file but six, merged key by key (`SBM:316-356`), and the binds file whole, hotkeys included (`SBM:358-365`) | the folder picks and `ra_token` (`SBM:50-57`) | `controller_config.json` whole; all cheats when the file holds `cheats` (`SBM:406-443`); layouts are merged, and a clash there stops the restore before anything is applied |
| 2 | **A game's own file,** `<rom name>.opts` beside the ROM, or in a picked saves folder (`FSR:789-802`) | nothing: read at every launch of that game, from the app's list or from a frontend (`FSR:333-353`, `:567-585`, `:648-660`, `:717-734`; `J/ui/emulator/EmulatorViewModel.kt:787-812`) | that game's renderer, internal resolution and filter, and with `inputMode: CUSTOM` a whole button map, hotkeys included (`J/impl/dtos/rom/RomConfigDto.kt:14-49`) | any global setting; the on-screen controls | that game's stored config, whole (`FSR:650-655`) |
| 3 | **A broadcast,** `ReleaseStateCommandReceiver`, exported in the release build (`app/src/release/AndroidManifest.xml:8-44`) | `adb shell am broadcast` naming the component, after `setprop debug.melonds.release_state_commands 1` (`REL:54-61`, `:1127-1142`) | `video_renderer` (`SET_RENDERER`, `REL:101-122`), `video_internal_resolution` (`SET_IR`, `:142-151`), and seven keys reap has no setting for | binds, hotkeys, the filter, the on-screen controls (`REL:63-98`, `:1338-1353`) | the keys it writes |
| 4 | Layouts | Settings > Screens > "Import layouts", or Settings > System > "Restore layout" (`R/xml/pref_video.xml:12-15`, `pref_system.xml:107-127`) | custom screen layouts, merged | everything else | nothing |
| 5 | a launch intent | `EmulatorActivity` takes a ROM and firmware switches (`J/ui/emulator/model/LaunchArgs.kt:22-51`) | no setting | | |
| 6 | the hidden "Restore settings" row | unreachable: hidden by `settings_backup_restore_enabled`, and `SettingsActivity` isn't exported (`app/src/main/AndroidManifest.xml:155-163`) | | | |

### The mirror, as read

- **The file:** `{"version": 1, "settings": {…}, "controllerConfig": {…}, "layouts", "backgrounds", "roms", "cheats"}`
  (`SBM:204-214`). `version` is written and never read. Every part is optional in a restore (`SBM:307-314`): the check before
  the dialog asks only that the file parses as a JSON object (`SBM:119-128`).
- **A setting's type comes from the JSON value** (`SBM:324-353`): `"4"` is stored as a string, `4` as a number. The app
  keeps `video_internal_resolution` as a string, so a number there would fail when it's read (inferred). A key not in the
  file keeps its value: one `edit()` with no `clear()`.
- **The binds:** `{"inputMapper": [{"input": "QUICK_SAVE", "assignment": {"type": "chord", "deviceId": null, "keyCode": 103,
  "modifierKeyCode": 109}, "altAssignment": {…}}, …]}` (`ControllerConfigurationDto.kt:8-12`, `InputConfigDto.kt:24-80`). Types
  are `none`, `key`, `chord`, `axis`. These names are constants of kotlinx's serializer, so a release build writes them as
  the source does (inferred).
  - **An input left out of the list is unbound,** not given its default (`J/domain/model/ControllerConfiguration.kt:39-44`), so
    a file must hold every bind wanted, the DS's own buttons and d-pad too. One bad entry makes the app fall back to its
    default map whole, and the restore still says it worked (`SPR:166-168`).
  - **The 25 inputs** (`ControllerConfiguration.kt:8-34`): the 12 DS controls, and `PAUSE`, `QUICK_SAVE`, `QUICK_LOAD`,
    `FAST_FORWARD`, `HOLD_FAST_FORWARD`, `EXIT_GAME`, `HINGE`, `MICROPHONE`, `RESET`, `SWAP_SCREENS`, `REWIND`, `CYCLE_LAYOUT`,
    `SCREENSHOT`.
  - **Defaults** (`DefaultControllerConfigurationFactory.kt:12-26`): DS A on `BUTTON_B`, B on `BUTTON_A`, X on `BUTTON_Y`, Y on
    `BUTTON_X`; the d-pad on the hat and the left stick; L, R, Start, Select; Pause on `BUTTON_MODE`. Every other action unbound.
  - **A chord is two keycodes from one device,** for the app's own actions only, never a DS button
    (`J/ui/emulator/input/InputProcessor.kt:42-48`, `:101-113`). It can't hold an axis, so a trigger that sends only an axis
    (the Thor's) can't be half of one. The first button still does its own action (`:122-127`).
  - **A bind names no pad:** `deviceId` is `null` for every bind the app records (`J/ui/inputsetup/InputSetupViewModel.kt:114`,
    `:139`, `:150`).
- **When the binds take effect:** the file is read once per process (`SPR:159-171`), and the restore doesn't refresh the copy
  in memory. If a game or the key mapping screen ran earlier in that process, the app has to be closed first, and a bind
  changed before that writes the old map back (inferred).
- **The mirror folder** (`SBM:168-174`): the picked saves folder when "Save next to ROM file" is off; else the last ROM folder
  picked while the mirror was on; else the first of the ROM folders, which is the first of an unordered set (inferred).
- **What the app does to the file:**
  - **Switch off:** never touches it. Turning the switch on stores nothing until the dialog is answered
    (`SystemPreferencesFragment.kt:165-175`), and the check comes before any write (`:227-232`). So a file put there while the
    switch is off is safe until "Restore".
  - **Switch on:** the app rewrites the file from its own state at each start (`J/MelonDSApplication.kt:76`), each preference
    change (`SBM:445-450`), each bind change (`SPR:1829`), and each saved change to layouts, cheats or a game's data. A file put
    there is lost unread at the next start. It also deletes the file from every other folder it could have been in
    (`SBM:190-202`).
  - **"Do not use"** writes the app's own state over the file (`SystemPreferencesFragment.kt:247-251`).
- **Reading back:** after "Restore" the switch is on, so the file in the ROM folder is the app's own settings and binds, which
  adb can read. A write asked for while another runs is dropped (`SBM:93-95`), so the last change may be missing until the next.
  `controllerConfig` is left out while the binds file doesn't exist yet (`SBM:232-247`).
- **Not a trigger:** the first-run "Set ROM directory" button (`J/ui/romlist/RomListViewModel.kt:331-340`).
- **To take a file in again with the switch on:** switch off, put the file, switch on, "Restore". Five taps, with reap's write
  between two of them.

### A game's own file, as read

- `{"version": 1, "a": {…the game's config…}}` (`FSR:1411-1414`); `version` isn't checked (`FSR:725-727`).
- **The button map's field names may differ in the release build** (inferred): that class goes through Gson by reflection
  (`J/utils/ControllerConfigurationDtoTypeAdapter.kt:24`, `:36-39`) and carries no Gson names, and the release build is minified
  with `-keep,allowobfuscation` for its package (`app/build.gradle.kts:76`, `app/proguard-rules.pro:61`). The video fields have
  Gson names and are safe.
- A map there replaces the global one for that game, and an input left out is unbound: the game stops following a later
  change to the app's own map.
- The app writes the file only when that game's config changes in the app (`FSR:378-390`, `:700-715`). Deleting it doesn't
  put the game back: the stored config stays (`FSR:649`).

### Where reap's settings live

| setting | stored | starts as | reached by |
|---|---|---|---|
| five hotkeys | `controller_config.json`, private | Pause on `BUTTON_MODE`, the rest unbound | way 1, way 2 per game, or taps |
| `controls.layout` | the same file | DS A on `BUTTON_B`: `nintendo` on a model whose east sends it | the same |
| `controls.on_screen` | `soft_input_behaviour`: `always_visible`, `hide_system_buttons_when_controller_connected`, `hide_mapped_buttons_when_controller_connected`, `always_invisible` (`SPR:684-691`, `R/values/arrays.xml:126-131`) | the second | way 1, or taps |
| `display.filter` | `video_filtering` | `none` | way 1, way 2, or taps |
| `display.backend` | `video_renderer` | `software` | ways 1, 2, 3, or taps |
| `display.resolution_scale` | `video_internal_resolution`, a string | `"1"` | ways 1, 2, 3, or taps |

### Scripted taps

- **The settings screens are preference XML** in one activity that swaps fragments (`J/ui/settings/SettingsActivity.kt:150-159`);
  the game list, Key mapping and "Soft input behaviour" are Compose. No test tags. Labels are string resources, translated
  into seven languages, so the device's language matters.
- **Paths,** from the game list's Settings icon: Settings > Input > Key mapping > the row; Settings > Screens > Renderer, Image
  filter, Internal resolution; Settings > Input > Soft input behaviour. With no ROM folder, Settings is in the toolbar's menu.
- **A key is captured** in `dispatchKeyEvent`, the first key down but Back, with no check of source or device
  (`J/ui/inputsetup/InputSetupActivity.kt:140-155`). **A chord** is the row's "Combo" button, then two keys down together from
  one device (`InputSetupViewModel.kt:119-145`). **An axis** comes through `onGenericMotionEvent` from a joystick or gamepad
  source (`InputSetupActivity.kt:96-138`), which `input` can't send.
- **A tap on a bound row adds a second bind** and never replaces the first (`InputSetupViewModel.kt:202-219`): "Clear" first.

## melonDS 2.0.1

Read by the subagent; read again here: `R/values/feature_switches.xml:3`, `R/xml/pref_general.xml:46-56`, `app/src/main/AndroidManifest.xml:79-87`, and that the manifest holds no receiver.

- **No way in but its screens.** The backup and restore rows are hidden by `settings_backup_restore_enabled`, `false`
  (`R/xml/pref_general.xml:46-56`, `R/values/feature_switches.xml:3`), and so are all four layout rows (`R/xml/pref_system.xml:25-47`).
  The code runs only from a tap on those rows (`J/ui/settings/fragments/GeneralPreferencesFragment.kt:87-94`). `SettingsActivity`
  isn't exported (`app/src/main/AndroidManifest.xml:79-87`). No receiver, no mirror, no `.opts` file, no deep link. A game's
  config is private and holds no binds or video settings (`J/domain/model/rom/config/RomConfig.kt:5-11`).
- **If a release turns the rows on,** the restore reads `settings.json`, `controller_config.json`, `layouts.json` and
  `rom_data.json` from a folder you pick, merges the settings and writes over the other three (`SBM:96-172`).
- **Its settings** are the same four preference keys with fewer values, and 21 inputs in `controller_config.json`: no
  chords, no Exit game (`J/domain/model/ControllerConfiguration.kt:5-27`, `J/impl/dtos/input/InputConfigDto.kt:8-39`).
- **Scripted taps:** as WatermelonDS, with the video settings under Settings > Video, Settings in the game list's overflow
  menu (`R/menu/rom_list_menu.xml:69-74`), and no "Combo" (`J/ui/inputsetup/InputSetupActivity.kt:96-105`).

## DuckStation 0.1-8969

The Android app's own code isn't public. Two things are: the shared core at `611bb8fb`, whose name `git describe --match 0.1`
gives as `0.1-8969` (APKMirror lists the release as `0.1-8969-g611bb8fb4`, by the subagent's search), and the project's own
pages. A line below with no commit named is at `611bb8fb`; "head" is `c9c53b00` (2026-12-25). Read by the subagent; read again
here: `src/core/system.cpp:1265-1296`, `:1402-1428`, `src/core/hotkeys.cpp:140-170`, `src/core/host.cpp:39-48`, and
`src/core/core.cpp:262-306` at head. The project's beta page was fetched a second time, by a separate agent.

### What is known of the installed build

- **Seen** (the Nova, Android 13, 2026-09-17, an earlier build; `tasks/_where-things-stand.md:1076-1156` in the earlier
  project): the data root is `Android/data/com.github.stenzek.duckstation/files`, by the app's own log; a `settings.ini` adb
  put there was ignored; a setting changed in the app left no file anywhere adb can read; the games folder is a picker's
  address kept privately. With the app's debug logging on, each settings read is logged as
  `Get<Type>Value(<Section>, <Key>) -> <value>`.
- **Seen** (the RP5, Android 13, 2026-12-24, 0.1-8969; `tasks/2026-12-23-rp5-run.md`): the BIOS the user picked was copied into
  `…/files/bios` under its MD5; the hotkeys are one list under Controller Settings, with `Save To Selected Slot`,
  `Load From Selected Slot`, `Reset System`; "i don't see a exit hotkey"; no frame-rate hotkey; "i had to auto configure the
  controller".
- **Read:** the core's base settings layer is whatever object the frontend hands it (`src/core/host.cpp:318-323`), and nothing
  public at this commit shows the Android one. Portable mode is off on Android (`src/core/host.cpp:41-48`).
- **Inferred:** the base layer is Android's SharedPreferences, private. The Android code that was public until 2021 did
  that, and its log lines have the form seen on the Nova (`android/app/src/cpp/android_settings_interface.cpp:124-137` at
  `81da9be2`); no such log line is in `src/` at `611bb8fb`.
- **Read:** on Android the core compiles three hotkeys out: Open Pause Menu, Toggle Pause and Power Off System
  (`DEFINE_NON_ANDROID_HOTKEY`, `src/core/hotkeys.cpp:142-165`, `:169`, `:199`, `:236`). That matches what the user saw. Save To
  Selected Slot, Load From Selected Slot and Fast Forward (Toggle) are there (`:664`, `:659`, `:218`). Nothing toggles the
  frame rate alone: `ToggleOSD` flips it only while `[Display] ShowFPS` is on (`:125-140`, `:377`).

### Ways in, from the public core

| # | way in | what the core does | reaches | stands |
|---|---|---|---|---|
| 1 | **a game's own file,** `gamesettings/<serial>.ini` under the data root | read at every game start, with no Android exclusion (`src/core/system.cpp:1407-1428`, `:1723-1724`, `:4187-4188`); it logs `Loading game settings from '<serial>.ini'...` or `No game settings found (tried '<serial>.ini')` (`:1425`, `:1489`) | for that game: `[GPU] Renderer`, `ResolutionScale`, `TextureFilter`, `[Display] AspectRatio`, `ShowFPS` (`src/core/settings.cpp:212-333`); with `[ControllerPorts] UseGameSettingsForController = true`, its pad binds | one file per game, named by the disc's serial. No file for all games is tried (`:1416-1497`). Whether the Android app's game-settings folder is under the data root is a device check |
| 2 | **an input profile,** `inputprofiles/<name>.ini`, named by a game's file with `InputProfileName` | read when a game's file names it (`:1402-1405`, `:1506-1510`); with `[ControllerPorts] UseProfileHotkeyBindings = true` in the profile, the hotkeys come from it too (`:1283-1295`). The profile is used alone: a bind it lacks is unbound (`src/util/input_manager.cpp:1970-1971`) | binds and hotkeys, per game | the strings an Android pad's button is written as aren't in public source: the Android input source is declared (`src/util/input_source.h:92`) and not implemented there. A chord is `<a> & <b>`, up to four (`src/util/input_manager.cpp:205-233`, `:371-385`) |
| 3 | `settings.ini` in the data root | not read (seen, above) | | ruled out at this build |
| 4 | a launch intent | ES-DE passes `bootPath` and `resumeState` to `.EmulationActivity` (ES-DE's `es_systems.xml`, by the subagent's fetch); the core's boot parameters hold no setting (`src/core/system.h:38-57`) | no setting | |
| 5 | the app's Transfer Data | said by a user guide to export and import a folder, "game settings" included and controller mappings not | unknown | a device check; its contents aren't documented |

- **On Android the core also looks for games in `<data root>/games`,** with no folder picked
  (`src/core/game_list.cpp:1009-1011`). Not seen on a device.
- **`[Hotkeys]` in a game's file is ignored at this commit** (`src/core/system.cpp:1283-1295`): hotkeys come from the base layer
  or from a profile that says so.
- **The public fullscreen interface is compiled out on Android** (`src/core/fullscreen_ui.cpp:170-8864`), so its labels say
  nothing about what the app shows.

### The app is being replaced

- **Read** (`https://downloads.duckstation.org/android-testing/`, fetched twice on 2026-12-25): "The Android app has been
  completely rewritten in Jetpack Compose and updated to match the desktop versions." It is a beta, linked from the
  project's front page as "Android Beta". Newest build: 2026/12/24, `duckstation-12813.apk`. Entry of 2026/12/21: "Add
  migration of stable version settings to new settings.ini." and "Re-add input profiles and allow them to be selected
  per-game." Entry of 2026/10/25: controllers now go by SDL's controller database. The page's undated "before you install"
  note still says migration is "not implemented"; the dated entry is the newer. It says the APK has the Play Store builds'
  signing key. Nothing on the page says where `settings.ini` or the data folder is.
- **Read:** at head the core opens the base layer itself, from `<data root>/settings.ini` (`src/core/core.cpp:262-306` at
  `c9c53b00`), and writes that file when it isn't there. The public repository now holds the new app's texts
  (`src/core/android_strings.h` at head). Open Pause Menu and Power Off System are no longer compiled out at head
  (`src/core/hotkeys.cpp` has no `__ANDROID__` left).
- **Read:** the new app's texts are public at head (`src/core/android_strings.h` at `c9c53b00`). They name the folder adb can
  write: "Additional GLSL, ReShade, and Slang shaders can be added in
  [storage]/Android/data/com.github.stenzek.duckstation/files/shaders" (`:759`). They say "Your settings, controller
  bindings, game folders and achievements login have been carried over from the previous version" (`:965`); that each
  kind of data, "Game Settings" and "Input Profiles" among them, can be given another folder (`:421-428`, `:1023-1033`); and
  that Transfer Data exports and imports "saves, settings and other files" as a folder or a ZIP (`:1047-1055`).
- **Inferred:** once the rewritten app is the one the pack installs, DuckStation's settings are an INI file in its data
  folder. If that folder is still `Android/data/…/files`, adb can write it, and its keys can be read from the public core by a
  scanner, as any other app's. The binding strings will be SDL's, not the ones 0.1-8969 writes.

### Scripted taps

Nothing can be read: the screens' code isn't public. The earlier public app (2021) was Android views; whether 0.1-8969's
settings are views a dump can read, or drawn by the app itself, is a device check. A script for a closed app would rest on
labels nobody can scan, so a release could change them unseen.

## What adb can do on Android 13

Read by a subagent from AOSP's `android13-release` branch and developer.android.com; none of it was read again here, and
none of it was run. "AOSP" below is that branch; `fb` is `frameworks/base`, `fn` is `frameworks/native`. A handheld maker's
build can differ, so each "open" is a device check.

### Sending keys and taps

| what | verdict | source |
|---|---|---|
| `input tap`, `input swipe` | work; a swipe on one point is a long press | `fb services/core/java/com/android/server/input/InputShellCommand.java` |
| `input gamepad keyevent <key>` | the event's source is the gamepad's, its device is always the virtual keyboard, id -1, which has no gamepad class. An app that goes by keycode or by the event's source takes it; one that asks the device doesn't | the same file; `fn services/inputflinger/dispatcher/InputDispatcher.cpp`, `injectInputEvent`; `fn services/inputflinger/reader/EventHub.cpp`, `createVirtualKeyboardLocked` |
| `input keyevent` with no source named | source 0, not the keyboard the help text says | `runKeyEvent` |
| `input keycombination [-t ms] a b` | Android 12 on, `-t` from 13: every key down in order with one event time, then all up after `-t`. So two buttons are down together, with no gap between their downs | `sendKeyCombination` |
| a trigger's axis | not with `input`: a motion event carries x and y only | `injectMotionEvent` |
| `sendevent` to the handheld's own pad | closed: SELinux gives the shell the input nodes to read only (`neverallow shell input_device:chr_file no_w_file_perms`) | `system/sepolicy public/shell.te` |
| `uinput`, a made-up pad | open in source: `/dev/uinput` is the shell's to write (`allow shell uhid_device:chr_file rw_file_perms`, outside any debug-build block), and the `uinput` command is in the base system from Android 12. It reads `register`, `delay` and `inject` lines, so it can hold one button, wait, and press a second, and send an axis. The pad is a second device, with its own name and id, and lasts while the command runs | `system/sepolicy private/shell.te`, `fb cmds/uinput/README.md`, `build target/product/base_system.mk` |

- **What that means for each bind screen** (inferred from the apps' capture code above): ARMSX2, WatermelonDS and melonDS check
  neither source nor device, so a single button from `input gamepad keyevent` should bind. ARMSX2's chord wants 40 ms between
  the two downs, which `keycombination` can't give; WatermelonDS's "Combo" wants two keys down together from one device, which
  it can. A made-up pad can do both, and an axis. A bind is stored by keycode in all three, so one captured from another
  device still fits the handheld's own pad.

### Reading the screen

- **`uiautomator dump`** waits for one second with no accessibility event, up to ten, and writes the front window as XML
  (`fb cmds/uiautomator/…/DumpCommand.java`, `fb core/java/android/app/UiAutomation.java`). Its exit code says nothing: the
  success line is `UI hierchary dumped to: …`. Two to three seconds each (from memory).
- **What it shows:** for preference screens, each row's text, id, `checked` and bounds, for the rows on screen only; for
  Compose, displayed text and content descriptions, a `testTag` only where the app turns that on
  (developer.android.com/develop/ui/compose/testing/interoperability); for a surface an app draws itself, nothing (from memory).
- **While it runs,** other accessibility services are suppressed (`fb services/accessibility/…/UiAutomationManager.java`).
- **`am instrument`** needs a test package installed, which reap doesn't do.
- **Language:** `cmd locale set-app-locales <package> --locales en-US` sets one app's language on Android 13
  (`LocaleManagerShellCommand.java`); the old value is read first and put back.
- **A locked screen** can't be passed; `wm dismiss-keyguard` works only where there's no PIN.

### Starting things, and handing over a file

- **A non-exported activity or receiver can't be started** from the shell. A broadcast to an exported one names the component,
  and needs `--include-stopped-packages` after a force-stop.
- **No grant without the picker:** `am` and the grants service have no shell command for a persisted folder grant
  (`ActivityManagerShellCommand.java`, `UriGrantsManagerService.java`), and the shell can't grant a document address in
  shared storage.
- **Android's picker is ordinary views:** "Use this folder" is `android:id/button1`, and so is "Allow" after it
  (`packages/apps/DocumentsUI`, `res/layout/fragment_pick.xml`). Nothing found blocks an injected tap there. It refuses a
  volume's root, `Download`, `Android`, `Android/data` and `Android/obb`. It opens where that app last used it.

### Private storage stays closed

- **`run-as`** needs a debuggable app (`system/core run-as/run-as.cpp`).
- **`adb backup` and `adb restore`** leave out the data of an app that targets SDK 31 or later
  (developer.android.com/about/versions/12/behavior-changes-12; `fb services/backup/…/BackupEligibilityRules.java`). ARMSX2 targets
  37, the others 36. For an app that targets 30 or lower with backups allowed, a restore of a hand-made archive is open in
  source, after a tap on the device, and it clears the app's data first (`FullRestoreEngine.restoreOneFile`).
  DuckStation 0.1-8969's target isn't known here.
- **`bmgr` with the local transport** is on user builds, but its store belongs to the system, so a made-up backup can't be
  put there. Device-to-device mode lets more apps be backed up and restored as they are; it doesn't open the store
  (`LocalTransport.java`, `LocalTransportParameters.java`).
- **A `debug.` property** is the shell's to set and any app's to read, until the next reboot.

## What isn't known

- **Whether an app can read, and write over, a file adb made** in its `Android/data` folder or in a folder it holds by a pick:
  seen for RetroArch's shader preset (result 58) and its `retroarch.cfg` only after reap learned to write into the file
  (check 13); not for any of these five.
- **Everything marked device check above.** The design numbers them.
- **DuckStation's rewritten app:** where its `settings.ini` is, and when the pack installs it.
- **The release APKs:** none was opened. The source at a tag is taken to be what was built.
