# Flycast: source research, the scanner's design and its plan

## Status: In progress
Started: 2026-12-22 12:58 CST · Updated: 2026-12-22 16:30 CST
Stage 1 is built on this branch from `plans/2026-12-22-flycast-scanner.md`: the scanner, the stored scan at `v2.7`, the by-hand
mapping and Flycast's rows in the docs, reviewed, fixed and ready to merge. Stage 2's plan, `plans/2026-12-22-flycast-pad-file.md`,
is built on this branch too: reap writes the pad's hotkeys and face buttons. Nothing was seen on a device.

- **Repository:** `https://github.com/flyinghead/flycast.git`
- **Tag:** `v2.7` (lightweight), commit `5aa091fde632fb332c8d8c34e280d62dc951954c` (2026-08-14); release published
  2026-08-19, asset `flycast-2.7.apk`.
- **Cloned:** 2026-12-22 12:59 CST, `--depth 1`, no submodules, nothing built or run.
- **Not read here:** the APK. Its version name and code came from the orchestrator's `reap plan` (A).

Paths are Flycast's, at `v2.7`. `J/` is `shell/android-studio/flycast/src/main/java/com/flycast/emulator/`, `N/` is
`shell/android-studio/flycast/src/main/jni/src/`. `reap:` is this repository. "Inferred" marks a conclusion the source
doesn't state.

## Goal

Read Flycast's source once, at the release reap's pack resolves, into a factual report the design view is built from.
No scanner is written here.

## Decisions

- **Which tag:** the one the pack's entry resolves to (A), not the highest tag by assumption. The two agree today.
- **Counting by script, not by eye:** a scratch script evaluated `core/cfg/option.cpp`'s `#if`s as an Android arm64
  build takes them and listed every declaration. Checked against the file: 153 lines declare an option by name; 10
  aren't compiled (3 alternates of one key, 3 `VIDEO_ROUTING`, 2 `USE_OMX`, 1 `_WIN32`, 1 `USE_LUA`); 143 are, plus 2
  declared through their own classes = 145.
- **`USE_LUA` counted as off:** it needs `find_package(Lua)` to succeed (`CMakeLists.txt:566-569`), which a
  cross-compile for Android doesn't have. Inferred; it decides one key, `LuaFileName`.
- **reap's `ini` handler tried on made-up `emu.cfg` text** in the form `IniFile::save` writes: it reads, rewrites and
  adds keys, starts from an empty file, and renders the rest byte for byte.

## A. Release rule and version

- **The pack's entry** (v9.0.0, `com.flycast.emulator`): GitHub source, no prereleases, `sortMethodChoice: date`,
  `fallbackToOlderReleases: true`. It resolves to `v2.7`.
- **The highest tag is not always a release with an APK:** `v2.3.2` ("iOS re-release", 2024-05-13) has no assets, so
  the highest-tag rule would have scanned a version the pack never installs. Tags also include `V2.1`, `r6` and
  `r7-rc1`.
- **`versionName`** is `git describe --tags --always` at build time (`flycast/build.gradle.kts:5-9`, `:25`). At the
  tag that's `v2.7`. The release's APK says `v2.7-1-g44e4c7b50` (read by `reap plan` against the RP5, 2026-12-22): it was
  built from `44e4c7b50`, an empty commit ("empty commit to trigger CI builds") pushed 9 minutes after the release was
  published. That commit's tree is the tag's, `6384bacac6a2be89164a923372052a7ad1dff05a`, so the tag is the right commit to read.
- **`versionCode`:** 8 in source (`build.gradle.kts:24`), replaced by the CI run number
  (`.github/workflows/android.yml:45`). The APK's is 3302, the run of `44e4c7b50`.

## B. The Android build

- Package `com.flycast.emulator`, `minSdk` 21, `targetSdk` 35 (`flycast/build.gradle.kts:21-23`), no product flavors.
- The Gradle project's root is `shell/android-studio/`, not the repository's; it includes one module, `:flycast`, whose
  source sets are `main`, `debug` and `androidTest`.
- Defined on Android: `__ANDROID__`, `USE_OPENGL` (`core/rend/CMakeLists.txt:17`), `USE_RACHIEVEMENTS`
  (`CMakeLists.txt:1059`). Not defined: `LIBRETRO`, `_WIN32`, `__APPLE__`, `TARGET_UWP`, `VIDEO_ROUTING`, `USE_OMX`.

## C. Storage access

- Asks for `READ_EXTERNAL_STORAGE` and `WRITE_EXTERNAL_STORAGE`, no `maxSdkVersion`, with the legacy flag; not for
  `MANAGE_EXTERNAL_STORAGE` (`AndroidManifest.xml:12-20`, `:50`). At target SDK 35 that is **scoped storage** on every
  target model (reap:docs/topics/install.md): Flycast reaches a shared folder only through Android's picker.
- It asks for the storage permission only in legacy mode (`J/BaseGLActivity.java:112-131`), so not on Android 11+.

## D. `emu.cfg`

### The options

`Option<T, PerGame = true>(name, default = T(), section = "config")` (`core/cfg/option.h:104-112`), one declaration per
key in `core/cfg/option.cpp:27-250`. Two keys are declared by a class of their own: `aica.Volume`
(`option.h:382-384`) and `pvr.rend` (`option.h:409-425`).

| | count |
|---|---|
| keys on Android | 145 |
| by section | `config` 93, `input` 23, `network` 20, `achievements` 5, `audio` 2, `log` 1, `validate` 1 |
| by C++ type | `bool` 68, `int` 42, `std::string` 13, `MapleDeviceType` 12, `std::vector<std::string>` 6, `float` 2, `int64_t` 1, `RenderType` 1 |
| default not a literal | 4: `rend.PixelBufferSize` (`512_MB`), `Debug.GDBPort` (`debugger::DEFAULT_PORT`, 3263), `Profiler.FrameWarningTime` (`1.0f / 55.0f`), `network.LocalPort` (a function) |
| never per game (`PerGame = false`) | 19, the folder keys among them |

- Enums: `RenderType` (`core/types.h:97-105`: OpenGL 0, OpenGL_OIT 3, Vulkan 4, Vulkan_OIT 5; the DirectX three aren't
  built) and `MapleDeviceType` (`core/hw/maple/maple_cfg.h:6-29`, 0-19). Other enum-like `int`s (`Dreamcast.Region`,
  `UITheme`) have their values only in comments and in the UI.
- Secrets: `achievements.Token`, `achievements.UserName`. `network.ISPUsername` (default `flycast1`) is what a
  Dreamcast game dials in with.

### The file

- **Name and place:** `emu.cfg` in the config folder (`core/cfg/cfg.cpp:36-38`), which is the home folder (E).
- **Syntax** (`core/cfg/ini.cpp:180-237`): `[section]`, `name = value`, `;` comments only (a `#` line is read as an
  entry), one space after `=` dropped, a value starting with `"` unquoted. Keys hold dots: `rend.ShowFPS`.
- **Written form** (`ini.cpp:253-273`): the whole file, sections and names sorted, `name = value`, a blank line after
  each section. **Entries Flycast doesn't know are kept; comments are lost.**
- **Values:** a bool is written `yes`/`no` (`ini.h:93-95`) and read true from `yes`, `true`, `on` or `1`
  (`ini.cpp:57-69`); a float has 7 digits (`ini.h:97-104`); a list is one value joined by `;`, an item quoted when it
  holds `;` or starts with `"` (`option.h:209-336`).
- **Fits reap's `ini` handler.** Only the bool words need care: `true` is read, but Flycast writes back `yes`.
- **When it's written:** created **empty** on the first start (`cfg.cpp:45-55`). `SaveSettings` then writes every
  option: on leaving the settings screen (`core/ui/settings.cpp:251`), changing the state slot (`core/ui/gui.cpp:521`),
  adding a game folder (`core/ui/settings_general.cpp:145-157`) and a RetroAchievements login or logout
  (`core/achievements/achievements.cpp:447`, `:459`). **Nothing writes it on exit or on pause**, so a gentle close
  loses nothing and adds nothing.

### Keys outside the options

- **Per-game settings are sections of the same file:** `[<game id>]` with keys `<section>.<name>`
  (`option.h:119-152`). A game's value beats the global one.
- **Ad hoc keys** (`config::load*`/`save*` calls): `[cheats] <game id>`, `[input] maple_<descriptor>`, `[log]` (one per
  log type, `Verbosity`, `LogToFile`, `LogToConsole`), `[vgamepad]`, `[<audio backend>]`, `[naomi]`, `[window]`,
  `[record]`, `[config] HideCdromDrives`, `[network] DCNetServer`.

## E. The home folder, and the preference that holds it

- **The preference** is `home_directory` (`J/config/Config.java:4`) in the default SharedPreferences,
  `com.flycast.emulator_preferences.xml`: Flycast's only one.
- **On every start** (`J/BaseGLActivity.java:87-101`, `:443-448`): empty means it's set to `getExternalFilesDir(null)`
  (`Android/data/com.flycast.emulator/files`), or the private `getFilesDir()` where there is none. Native code takes it
  as the config folder, and `<home>/data/` as the data folder, which it creates (`N/Android.cpp:142-161`).
- **Nothing in v2.7 lets you change it on Android.** The case set, every caller of `set_user_config_dir` built for
  Android: the start above; onboarding, which runs only with no config folder (`core/nullDC.cpp:91-97`,
  `core/ui/gui.cpp:1083`), never the case on Android; and Android's backup restore (`N/Android.cpp:376-406`), which
  uses `files` again. The settings' Home Folder row shows the path with **Import** and **Export**
  (`core/ui/settings_general.cpp:318-345`), which copy a picked folder into, or out of, `getExternalFilesDir`
  (`J/AndroidStorage.java:552-587`).
- **So reap's docs are wrong here:** "a private preference can move its home folder" (reap:docs/topics/scanning.md) and
  Flycast in the list of apps that take `data_folder` (reap:docs/topics/settings.md). The preference can only still
  hold a folder an older version set. Which versions allowed that wasn't traced; a wiped device can't have one.
- `NativeGLView.java:51` opens the preferences and reads nothing; `RetroAchievementsHostOverrideReceiver.java:79` reads
  `home_directory` to find `emu.cfg`, where it writes `[achievements] HostUrl` for a broadcast from another app.

## F. Places

`<home>` is `Android/data/com.flycast.emulator/files`.

| what | where | what moves it | source |
|---|---|---|---|
| config | `<home>/emu.cfg` | nothing | D |
| pad maps | `<home>/mappings/` | `Dreamcast.MappingsPath` | `core/input/mapping.cpp:831-865`, `:917-938` |
| BIOS, both systems | `<home>/data/` | `Dreamcast.BiosPath`, a list, through the picker | `core/oslib/oslib.cpp:118-196` |
| Dreamcast saves (VMUs) | `<home>/data/<game id>_vmu_save_A1.bin` for the first VMU (`PerGameVmu`, on by default), `vmu_save_<port>.bin` for the rest | `Dreamcast.VMUPath` | `oslib.cpp:50-106` |
| NAOMI saves | `<home>/data/<rom file>.nvmem`, `.card`, `-hopper.bin` | `Dreamcast.SavePath` | `oslib.cpp:108-116`, `core/hw/flashrom/nvmem.cpp:242-250` |
| Dreamcast flash (clock, language) | `<home>/data/dc_nvmem.bin`, created by Flycast | nothing | `nvmem.cpp:256`, `:322` |
| save states, both | `<home>/data/<rom>[_<slot>].state` | `Dreamcast.SavestatePath`, a list; the first is written | `oslib.cpp:198-255` |
| games, both | none until you add a folder | `Dreamcast.ContentPath`, a list, through the picker | `settings_general.cpp:145-175` |

- **The picker:** Android's folder picker, with a persisted grant, **read only** (`addStorage(true, false, …)`,
  `settings_general.cpp:132`, `:170`; `J/AndroidStorage.java:72-100`, `:269-284`). On Android 10 and later it's always
  used (`AndroidStorage.java:589-592`). The picked folder's `content://` URI becomes one item of the list in `emu.cfg`.
- **The save, state and mapping folder keys have no UI on Android** (`settings_general.cpp:470-481`, `:488-503`), but
  the code reads them. A VMU is written with `fopen` (`core/hw/maple/maple_devs.cpp:450-455`), so its key must be a
  path, and scoped storage gives Flycast none outside its own folder. **No key moves saves or states into shared
  storage on the target models.**
- **BIOS is also looked for** in `<home>/`, in the game's own folder, and at the top of each game folder, in that order
  after `<home>/data/` (`core/stdclass.cpp:103-125`, `oslib.cpp:143-154`).
- **Game folders are a list, each scanned with its subfolders** (`core/ui/game_scanner.cpp:38-104`, `:139-148`). A
  `.zip` or `.7z` is listed only when its name is an arcade set Flycast knows (`:75-85`); every `.chd`, `.gdi`, `.cdi` and
  `.cue` is listed, whatever console it's for.

### Starting a game from a frontend

- **ES-DE's side** (v3.5.0, `50e4b60`): `dreamcast` and `naomi` both start Flycast with `%ACTION%=android.intent.action.VIEW
  %DATA%=%ROMSAF%` (`resources/systems/android/es_systems.xml`), a Storage Access Framework document URI
  (`INSTALL.md:1908`). `ANDROID.md:49`: the emulator must have been given "the specific system" folder, not the root.
  Only `%ROMPROVIDER%` passes access along with the link (`INSTALL.md:1911`).
- **What builds that URI isn't in ES-DE's public source:** `es-app/src/FileData.cpp` has no `ROMSAF`, and the tree at that
  commit has no Android platform code. So the guide is the only source for the root not working. It fits Android's rule
  that a folder's grant covers only links made from that folder. Neither was tested.
- **Flycast's side: the link is used as it comes.** `J/BaseGLActivity.java:151-164` hands it to `setGameUri`
  (`N/Android.cpp:227-241`), which loads it. `Emulator::loadGame` first asks for the file's details
  (`core/emulator.cpp:570-581`), and `AndroidStorage.getFileInfo` throws when the link can't be read
  (`J/AndroidStorage.java:211-220`), which ends the load. Nothing maps the link onto a folder in `ContentPath`.
- **Inferred: a pick is needed,** since the link carries no access of its own and no other grant covers it.
- **Files beside the game** are opened through the same link's folder: `.gdi` and `.cue` tracks (`core/imgread/gdi.cpp:43`,
  `:129`, `cue.cpp:78`, `:181`), a NAOMI parent set (`core/hw/naomi/naomi_cart.cpp:188-190`), a GD-ROM game's `.chd` in
  its subfolder (`gdcartridge.cpp:507-520`), and a BIOS in the game's folder.

## G. What differs between Dreamcast and NAOMI

| | Dreamcast | NAOMI |
|---|---|---|
| ROM folder (reap's folder table) | `dreamcast` | `naomi` |
| ES-DE's commands | Flycast core, Flycast (Standalone) | the same |
| BIOS | `dc_boot.bin`, else `dc_bios.bin`, 2 MiB (`nvmem.cpp:304`, `core/emulator.cpp:458`). **Optional:** without one Flycast uses its built-in replacement (`nvmem.cpp:311-314`). Eight games, by product ID, and every MIL-CD disc ask for a real one (`core/emulator.cpp:266-278`); Flycast then says "This game requires a real BIOS" and tries anyway (`:614-620`) | **required:** `naomi.zip`, else `naomi.7z`, or the archive the game names, unless the game's own set or its parent's holds the BIOS files, which are tried first (`core/hw/naomi/naomi_cart.cpp:76-108`, `:193-208`) |
| saves | VMU files, by game ID | `.nvmem` and others, by ROM file name |
| pad map | `….cfg` | `…_arcade.cfg`; with none, a copy of the Dreamcast one (`core/input/gamepad_device.cpp:594-595`, `:610-650`) |
| settings of its own | | none apart from the pad map; NAOMI-only keys (`ForceFreePlay`, on by default) sit among the rest |

The archives in Flycast's BIOS table (`core/hw/naomi/naomi_roms.cpp:27-245`): `naomi` (also for `naomidev`,
`naomi-jp-d`, `naomi-ko-h`), `airlbios` (2 games), `f355bios` (3), `f355dlx` (1), `hod2bios` (4), and for hardware reap
has no system for, `naomi2`, `awbios` (Atomiswave), `segasp` (System SP). `naomigd` is in the table, but no game names it.
Files inside are found by CRC, then by name.

`dc_flash.bin`, which other guides ask for, isn't a name v2.7 looks for.

## H. Hotkeys and controller binds

### The files

- `<home>/mappings/Android_<pad name>.cfg`: the API name, `_`, `InputDevice.getName()`, with `/ \ : ? * | " < >`
  turned into `-` (`gamepad_device.cpp:587-608`, `J/periph/InputDeviceManager.java:219`). **Per pad name**, so on the
  RP5 `Android_Xbox Wireless Controller.cfg` in the `xbox` arrangement and `Android_Retroid Pocket Controller.cfg` in
  `retro` (reap:src/reap/data/models/rp5.json).
- **Lookup order** (`gamepad_device.cpp:610-650`): `<name>-<descriptor>` before `<name>`, each with `_<game id>` first
  when a game runs. Flycast saves to the descriptor form only where it loaded one, so nothing creates it by itself.
- **A pad exists for Flycast only after its first input.** `onInputDeviceAdded` is empty
  (`InputDeviceManager.java:65`); `createDevice` runs from the first button or axis event (`:194-237`). It then loads
  the map or builds the default one, and saves it when something changed (`N/android_gamepad.h:61-78`); each half-range
  axis, such as an analog trigger, counts as a change. So the file appears **at the first press, not at launch**.
- **The file replaces the default map**, it isn't laid over it.

### The format, version 4

An INI file whose keys are counters and whose values name the action (`mapping.cpp:445-588`, `:917-1037`):

```ini
[analog]
bind0 = 0-:btn_analog_left
[combo]
bind0 = 109,99:btn_menu:1
[digital]
bind0 = 96:btn_a
[emulator]
mapping_name = Default
triggers = 17,18
version = 4
```

- `[digital]`: a keycode. `[analog]`: an axis with `+` or `-`. `[combo]`: two or more inputs, joined by `,`, then `:1`
  when they must be pressed in that order. Inputs are Android's own numbers.
- Reading stops at the first missing number, so the numbers can't have gaps.
- `[combo]` is read from version 4 only (`:524`).
- Names written: 46, the 38 of `button_list` and 8 of `axis_list` for the second and third sticks
  (`mapping.cpp:26-128`, `:904-915`; an action in both lists is written by its first name, so the triggers are
  `btn_trigger_left`/`right` even under `[analog]`).

### The hotkeys

| reap's setting | action | what it does (`gamepad_device.cpp:102-145`) |
|---|---|---|
| `hotkeys.menu` | `btn_menu` | opens Flycast's menu. Bound to Select by default (`android_gamepad.h:358`) |
| `hotkeys.save_state` | `btn_quick_save` | saves the current slot |
| `hotkeys.load_state` | `btn_jump_state` | loads the current slot |
| `hotkeys.fast_forward` | `btn_fforward` | **toggles** fast-forward |
| `hotkeys.exit` | `btn_escape` | quits Flycast at once (`N/Android.cpp:548-557`) |
| `hotkeys.show_fps` | none | `rend.ShowFPS` is a switch in `emu.cfg`, with no action |
| `hotkeys.modifier` | none | two-button chords instead |

- **Chords:** the longest bind the held inputs end with wins (`mapping.cpp:667-699`), so Select then X fires the chord
  and not X. No other bind is lost by adding one: only one with the same inputs is replaced (`:357-370`).
- **An axis works** in a chord and alone (`gamepad_device.cpp:500-519`).
- **The d-pad reaches Flycast as keys:** it turns the hat axes 15 and 16 into the d-pad keycodes 19-22
  (`J/BaseGLActivity.java:299-327`), so a hat axis in a bind never fires.
- **A trigger that sends a key and an axis** (Nova, Pocket DMG): both become inputs, so a chord on the keycode fails
  whenever the axis arrives first. The axis is the safe one. Inferred from `:288-321`.

### The default map

Dreamcast A, B, X, Y on `BUTTON_A`, `B`, `X`, `Y` (`android_gamepad.h:333-336`). A Dreamcast pad has A south, B east, X
west, Y north, so the default is right by position only where south sends 96:

| model, arrangement | south sends | default map |
|---|---|---|
| RP5 `xbox`, Nova `xbox` | 96 | right |
| RP5 `retro`, Nova `retro`, Thor (both), Pocket DMG | 97 | A and B swapped, X and Y swapped |

## I. First run and exit

First start: sets the preference, creates `<home>/data/` and an empty `emu.cfg`, asks nothing on Android 11+, and shows
an empty game list with "Add Game Folder" (`core/ui/gui.cpp:1020-1041`). First press: writes the pad map. Exit: writes
nothing.

## Device checks

Listed in the design view with what each decides.

## Progress

- 2026-12-22 12:59 CST: pack v9.0.0's entry read; the tag cloned.
- 2026-12-22 13:03 CST: `emu.cfg`, the options, the home folder, the places and the mapping format read (A-F).
- 2026-12-22 13:07 CST: options counted by script, build defines settled, hotkey actions read.
- 2026-12-22 13:11 CST: pad registration, default map, picker and backup paths checked; report written.
- 2026-12-22 13:15 CST: design view written; its JSON and YAML samples loaded through `reap.appdata` (stage 1 as is, stage 2
  with the two new vocabulary names patched in). Suites: 1208 passed, 1 skipped, on 3.14 and 3.11.
- 2026-12-22 13:30 CST: after the orchestrator's cross-check, read the launch link (F), the forced-BIOS games and the NAOMI
  BIOS search (G); corrected `naomigd`, which no game names. Design revised: decision 3, the shared changes, a BIOS
  section, check numbers 31-39.
- 2026-12-22 13:31 CST: `locate` and `move` run on the design's places: with no pick, `bios` is `files/data/`; with `BIOS` picked,
  it's `BIOS`; with the two system folders picked, `roms` still asks for `ROMs` until the shared rule is built. Suites:
  1208 passed, 1 skipped, on 3.14 and 3.11.
- 2026-12-22 13:51 CST: stage 1's plan written. The scanner was built first in a scratch export of `main` (`77bbbd1`) and run on the
  real source: 145 `emu.cfg` keys and the preference, 8 places, the same counts as this report's; `accept`, then `--reviewed`
  reproduces. On `master`'s head it finds one new key and no problem (wrong: see the last entry); on v2.6 and v2.5, whose files differ, it stops with a
  scanner problem. `main`'s suite: 1209 passed; with the plan's code, 1278. Pre-flight subagent started.
  - **Found on the way:** no file of Flycast's source names its version, so the scanner needs `Tree.release`, which the ARMSX2
    thread is adding.
- 2026-12-22 14:07 CST: the pre-flight (one Opus subagent, a fresh copy, the plan applied verbatim: 1244, 1276 and 1278 passed after each task)
  found no wrong v2.7 fact, by its own parser and `clang -E`. It made about 50 edits to the real files, and many were misread
  with no error. Rulings, each now in the plan with a test:
  - adopted: every setter of the home folder or its preference is counted, in every native and Java file; an option defined in
    any other native file; an `#include` among the options; the BIOS pick read under Android's `#if`s; a BIOS set no game asks
    for; a wider pattern for names like a secret's; an unknown renderer; a comment that holds a needed line; a second build by
    `versionNameSuffix`; a test for each line a fact rests on;
  - done another way: the states' mover follows from the option's type, so a single-folder `SavestatePath` gets one by itself;
  - left out: `LocalPort`'s default (a function returns a constant from another file; it costs two more files for one key), and
    the BIOS lookup's order (nothing stores it).
  With them, v2.7's stored scan is unchanged, byte for byte. The plan now builds on ARMSX2's Task 1 and was tested on it.
- 2026-12-22 14:20 CST: the pre-flight's second pass on the revised plan: verbatim again, five changes, all adopted. The one that mattered:
  `master`'s new option, `Option<bool> VblankPacing("")`, has no name, so it lives in memory only, and the scanner would have
  stored it as a key. An earlier entry here called that scan clean; it wasn't. Also: the files that set the home folder may
  not define an option either, a switch named like a secret (`aica.BypassDSP`) no longer stops the scan, nor does an ordinary
  `#if` in the settings screen's file. Then the plan was applied once more by a script, block by block: 1254, 1321 and 1323
  passed on 3.14, 1323 on 3.11, from a baseline of 1213 (`main` at `7d39458` with ARMSX2's Task 1). v2.7 reproduces, and
  `master` gives 146 keys.
- 2026-12-22 14:23 CST: the APK's version name, from the orchestrator, settled (A, and the plan's "The version"): the scanner reads the tag, the
  stored version stays `v2.7`, and the step's comparison needs no change. The scanner run at `44e4c7b50` gives the stored
  scan's facts, and the step's `plan` with the real name gives no "newer" note. Check 31 is answered; its number stays unused.
- 2026-12-22 15:23 CST: `main` merged (`23abaaa`; ARMSX2, hakuX, Dolphin's step changes, WatermelonDS 0.8.1, PPSSPP 2.0.2), baseline 1471 passed.
  Stage 1 built inline, one commit per task. Three rulings against the plan, each following what merged since: the sweep also
  marks `datastore`, as hakuX's does; `android.Layout` gets only `settings`, now that its other fields have defaults; the
  device checks go in number order. One test more than the plan: Dreamcast and NAOMI each get their own folder to pick.
  `accept` stored the scan the plan was tested with, byte for byte, and `--reviewed` reproduces it.
- 2026-12-22 15:33 CST: the whole-branch review (one fresh Opus subagent) found two things worth stopping for, both fixed (`7e73434`), each with a
  test that failed first. The scanner didn't see the button Flycast 2.3 had for picking another home folder; it now counts
  every opening of that screen, and the home preference and its writer in Java. And before the pad's first press, the only Map
  button on the Controls page is the mouse's, so the by-hand lines name the controller's. Also fixed: an option defined in
  `option.h` went unseen; check 36 now says where the second folder is added. Checked on the real v2.7 source: unchanged it
  gives 146 keys in 8 places, and each of six edits that move the home folder or add such an option stops the scan.
  `main` merged again (`a03358d`): 1589 passed, 1 skipped, on 3.14 and 3.11; `--reviewed` reproduces.
  Dolphin's scanner isn't in `main` yet, so its branch (`7a6e8f0`) was merged with this one in a scratch copy: two conflicts,
  both a line from each side, and 1684 passed, 1 skipped, on both Pythons.
- 2026-12-22 15:43 CST: stage 2's plan written, `plans/2026-12-22-flycast-pad-file.md`. Its code was built first in a scratch copy of this
  branch merged with Dolphin's scanner, then replayed task by task (each task's tests failed first), and the plan's diffs,
  applied in order, rebuild that tree: 1725 passed, 1 skipped, on 3.14 and 3.11. On made-up devices (RP5 in both
  arrangements, Nova, Thor) a second `plan` lists no key. Found on the way: `Dreamcast.MappingsPath` comes before the home
  folder, and Android hides its row, so the scanner stops if a release shows it. Nothing here was seen on a device.
- 2026-12-22 15:44 CST: `main` merged again (`dc8fcb2`), now with Dolphin's scanner: the two conflicts of the trial, `SCANNERS` and the
  device checks, both sides kept. 1684 passed, 1 skipped, on 3.14 and 3.11; `--reviewed` reproduces at `v2.7`; the plan on a
  made-up RP5 is unchanged.
- 2026-12-22 15:58 CST: stage 2's plan revised after its pre-flight (one Opus subagent, which applied it verbatim and wrote its own model of
  Flycast's reader from the source). What it found and the plan now does:
  - a hotkey on the modifier's own button was written `108,108`, which Flycast reads as Start alone, so Start would have quit
    it. Now a note, for every app that takes chords: PPSSPP is given the same nonsense today;
  - two hotkeys on one button never settled. The first gets the input, the other is a note;
  - `modifier: none` takes Start and R2 from the game without a word. Now a note; whether reap should own those binds is the
    plan's one question;
  - seven kinds of hand-edited file read one way by reap and another by Flycast. Refused now;
  - 14 edits to Flycast's source that change the file's name or form went unseen. The scanner now needs those lines.
  Left out: a hand-edited bind that shadows one of reap's (a known limit; Flycast never writes one). Rebuilt task by task on
  `633f0ab`: 1771 passed, 1 skipped, on 3.14 and 3.11. The reviewer's checks, run on the new code: 384 settings combinations
  settle, also after a save by Flycast, and 20,000 files in Flycast's own form read as Flycast reads them.
- 2026-12-22 16:08 CST: the pre-flight's second pass, by the same subagent, found the first fix half done: a hotkey left out with a note
  kept its old bind, so after `modifier: none`, then `start`, Start alone still quit Flycast; in 1,403 random runs of settings
  a noted hotkey still worked 525 times. What a note leaves out is unbound now, and the same 1,403 runs are clean. Four small
  things taken with it; two gaps in the scanner are known limits. Rebuilt task by task on `633f0ab`: 1773 passed, 1 skipped,
  on 3.14 and 3.11. The fix of the second pass was checked with the reviewer's own tools, not by a third pass.
- 2026-12-22 16:23 CST: stage 2 built inline from its plan (`778e0e3`, `1fe800a`, `b18fe3b`, `36aa2c5`), each task's tests failing first, the
  tree byte for byte the pre-flighted one: 1776 passed on both Pythons. The orchestrator ruled that reap owns the four face
  buttons and the five hotkeys, no more. Two fresh reviews, one of Tasks 1 and 2 and one of the whole branch, then found:
  - a chord on a trigger that sends a key and an axis (Nova, Pocket DMG) was dead in one of the two orders they can come in,
    and with a trigger as the modifier all five were. A chord now holds every input, unordered. 1,200 presses simulated on a
    model of Flycast's reader, every model, arrangement and modifier in both orders: 0 dead, 150 before;
  - a by-hand app was never told to clear a hotkey that moved onto the modifier's own button. Now listed as `none`;
  - the scanner didn't need the line that makes the pad's file. It does now;
  - docs: what `modifier: none` costs, check 39's fallback, one file for each arrangement.
  Left for the backlog: `plan` doesn't say that an app's first run is still to come. 1781 passed, 1 skipped, on 3.14 and 3.11.
- 2026-12-22 16:29 CST: the unordered chord replaced. The reviewer's check of it found that on the Nova and the DMG, with R2 held in a game,
  pressing Select turned fast-forward on. Then the raw captures settled what the design, the reviews and I had each guessed at:
  in the Nova's five recorded pulls (`var/probes/rp-nova-2026-10-20`, and the aborted run) the key comes first, in a report of
  its own, then the axis. So the design's `109,22+` would never have fired there. A trigger held as the modifier is now
  written as its axis, one pressed after a modifier as its key, both ordered. 1,050 presses simulated in the recorded order:
  none dead, no other hotkey fired, also with another button already held. The DMG's order wasn't recorded: check 39.
  1780 passed, 1 skipped, on 3.14 and 3.11.
- 2026-12-22 16:30 CST: the reviewer's check of the ordered rule: it holds, by the captures and by their own port (3,360 chords, 47,040 with
  another button already held). Two doc lines said of every such trigger what is recorded only for the Nova; corrected.

## Sentences for the orchestrator to write at merge

Not edited on this branch: `docs/spec.md`'s Status and the counts.

- **spec.md, Status, stage 1:** Flycast joins the built scanners and stored scans; "the five scanned apps' mappings have their
  routes" counts every scanned app at the merge; and "Flycast's mapping says its hotkeys
  and face buttons are by hand."
- **spec.md, Status, stage 2,** in its place: "reap writes Flycast's hotkeys and face buttons into its file for the pad."
- **settings.md, "An app's data folder", stage 1:** "That's 7 of the 20 apps in scanning.md. … For those 7, set
  `apps.<app>.data_folder`". Flycast's home folder can't be moved in v2.7.
  This has to land in the same merge: the branch already takes Flycast's line out of the list above that sentence.
- **`scan/apps/cpp.py`'s docstring:** "the C++ readers esde, ppsspp and dolphin use" gains `flycast` and `flycastoptions`.
- **scanning.md's Starting facts count** doesn't change for Flycast: it stays a "file" app.
- **scanning.md, "Release rules", the GitHub release row:** after WatermelonDS's rule, "and Flycast's, since a tag may have no
  APK (its `v2.3.2` had none)".
- **scanning.md, "Running it":** "only an app whose release rule is the pack's pick (WatermelonDS, hakuX, ARMSX2) reaches the
  GitHub API" gains Flycast.
- **architecture.md, "Modules", `scan/apps/`:** `flycast` joins the scanners; "`flycastoptions` reads Flycast's C++ options
  for `flycast`"; `flycast` joins the users of `cpp`'s readers and of `android`'s sweep.
- **architecture.md, "Testing seams", app source:** "`tests/test_scan_flycast.py` and `tests/test_scan_flycastoptions.py`,
  whose tree lives in `tests/flycast_tree.py`".

## Open / blocked

- Stage 1's merge into `main` is the user's word. Merging `main` into this branch is allowed: the user, asked in the
  orchestration session "May worker threads merge `main` into their own branches whenever they need to?", answered "Yes, they
  may" (2026-12-22). `tasks/backlog.md` conflicts: keep both sides' new lines.
- Stage 2 is built and reviewed. It merges after stage 1 (`513367d`). The system-files thread edits `step._write_files` and
  `writing.md`'s "Files that don't exist yet" too: whichever merges second takes `main` and settles those two spots.
- Device checks 32 to 39 are open, 33 first: if the pad's file isn't at that path, nothing of stage 2 works.
- Leftovers are in `tasks/backlog.md`.
