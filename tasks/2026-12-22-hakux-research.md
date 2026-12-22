# hakuX source research and scanner design

## Status: Done
Started: 2026-12-22 12:58 CST · Updated: 2026-12-22 14:07 CST
Research, the approved design (`plans/2026-12-22-hakux-scanner-design.md`) and the implementation plan
(`plans/2026-12-22-hakux-scanner.md`), which is built: `tasks/2026-12-22-hakux-scanner-run.md`.

- **Repository:** `https://github.com/rfandango/hakuX.git`, a GitHub fork of `izzy2lost/xemu`. v1.0.0 replaced
  the xemu core: "A new core replaces xemu's QEMU-based one" (`CHANGELOG.md:83`; `README.md:5-8`: a FEX JIT, a
  reimplemented Xbox kernel, push-buffer decoding to Vulkan, with the MCPX APU ported from xemu). So facts about
  Xemu don't carry over to hakuX.
- **Tag:** `v1.3.0`, a lightweight tag on commit `a90f01ee4629977b36a76175cbd781d383056293` (2026-10-31 12:06 UTC,
  "changelog: v1.3.0, the fixes since: …"). GitHub release "hakuX 1.3.0", Latest, not a prerelease, published
  2026-10-31 12:43 UTC, one asset `hakuX-1.3.0.apk` (7,146,114 bytes, sha256 `143f9e60…9176`).
- **Other tags:** `v0.1.0`–`v0.3.1` (the xemu-based releases), `v1.0.0` (annotated), `v1.1.0`, `v1.2.0`, `v1.3.0`, and
  `1.1.3` with no `v`: the "X1 BOX 1.1.3" release (2026-03-04), under the parent's name.
- **Fetched:** 2026-12-22 12:58 CST, `git fetch --depth 1 --filter=blob:none origin tag v1.3.0` into this session's
  scratch area, then checked out (502 files, 38 MB). Not built or run. The APK wasn't downloaded or read.
- **Paths:** relative to the repository root. Kotlin paths that start `data/`, `ui/`, `input/` or a bare file name
  are under `android/app/src/main/java/com/rfandango/haku_x/`; `res/` is `android/app/src/main/res/`. "Inferred"
  marks a conclusion the source doesn't state; "Android's rule" marks platform behaviour.

## Goal

Read hakuX's Android source once, at the newest release, into a factual report; then write the design view
(`plans/2026-12-22-hakux-scanner-design.md`) for its scanner and mapping, with a "Shared changes" section for the
orchestrator. No code in this stage.

## Findings

### A. Build and release

1. One module: `android/settings.gradle.kts:16` is `include(":app")`; no `includeBuild`.
2. `android/app/build.gradle.kts`: `applicationId = "com.rfandango.haku_x"` (:30), `minSdk = 28` (:31),
   `targetSdk = 36` (:32), `versionCode = 9` (:34), `versionName = "1.3.0"` (:35), all literals in the Gradle file
   (no `AppConfig.kt`). No product flavors. Build types `debug` (`applicationIdSuffix = ".debug"`, :58-59) and
   `release` (:76-86). So the build is `{package: com.rfandango.haku_x, flavor: null, target_sdk: 36}`.
3. Source sets present under `android/app/src/`: `main`, `debug` (only a jniLibs README and the validation layer),
   `test`. Built for release: `main`. Unbuilt: `debug`, `test`.
4. No `.github/workflows/` at the tag (the root holds `.clang-format` … `tools/`, no `.github`): the release APK is
   built by hand (`android/README.md:59-61`, `key.properties`). The melonDS readers' `build()` reads the release
   workflow and `AppConfig.kt`; hakuX has neither.
5. Release rule. Both candidates were run (`pack_rule.py`: `release.highest_tag` with `v(\d+)\.(\d+)\.(\d+)`, and
   `release.pack_release` for `com.rfandango.haku_x` against pack v9.0.0), and both give `v1.3.0` at `a90f01ee`. All 10
   tags have a GitHub release, none a prerelease or a draft, each with one APK. Each `v` release was published up to 37
   minutes after its commit. The APK's file name has changed twice (`app-debug.apk`, `app-release.apk`,
   `hakuX-<version>.apk`).
6. The app builds no native code; the core comes prebuilt from `native/` (`android/README.md:3-5`). The native
   core reads no config file: the activity passes every setting as a launch argument
   (`NativeCoreActivity.kt:222-264`, `scale=`, `aspect=`, `fxaa=`, `video=`, `lang=`, `net=` …). Its only other
   inputs are `debug.hakux.*` system properties for debugging (`native/app/app_main.c:176-195`, `:512-523`,
   `:538-549`).

### B. Storage access

1. The manifest asks for no storage permission (`android/app/src/main/AndroidManifest.xml:4-14`: VIBRATE,
   INTERNET, REQUEST_INSTALL_PACKAGES, three network-state ones), has no `requestLegacyExternalStorage`, and sets
   `android:allowBackup="false"` (:21). Target SDK 36 (A.2). So hakuX reaches shared storage only through the
   Storage Access Framework, and `adb backup` carries nothing (Android's rule for `allowBackup=false`).
2. Everything it keeps is in its private storage (`filesDir`, `shared_prefs`, `cacheDir`), except one folder in
   `Android/data/<pkg>/files`: `gpu_drivers/`, where an imported GPU driver zip is stored
   (`GpuDriverHelper.kt:30`). It also reads `Android/data/<pkg>/files/x1box/` for the xemu-based release's files
   (`data/PreviousVersion.kt:23`, `data/hdd/ConsoleFiles.kt:77`; E.4).

### C. Where settings are stored

1. **`shared_prefs/x1box_prefs.xml`**, private. `AppPrefs` opens it as `getSharedPreferences(NAME,
   Context.MODE_PRIVATE)` (`data/AppPrefs.kt:14`) with `const val NAME = "x1box_prefs"` (:232); the comment says the
   name predates the native core (:10-11). `NativeCoreActivity` opens the same file by the literal
   (`NativeCoreActivity.kt:435`, `:672`) and by `AppPrefs.NAME` (:651). Every app-wide setting is here (D).
2. **`shared_prefs/per_game_settings.xml`**, private: per-game overrides of 15 settings (`data/GameSettings.kt:10-26`,
   `GameSetting` enum keys `uncapped`, `render_scale`, `async_shaders`, `prebuild_shaders`, `console_timing`,
   `aspect`, `fxaa`, `upscale`, `language`, `screen_format`, `480p`, `720p`, `1080i`, `pal60`, `av_pack`), each
   stored as a string under `"<game>/<setting>"` (:28-33, :68), where `<game>` is `"%08X.%d"` of the disc's title ID
   and version, or `path:<relative path>` (:78-79). Keys are built at run time; one file for every game.
3. **`shared_prefs/per_game_mods.xml`**, private, legacy: read whole (`.all`) only when `mod_choices.json` doesn't
   exist yet, to carry old choices over (`data/Mods.kt:190-193`); never written.
4. **`shared_prefs/hidapi.xml`**, private: SDL's HID device-id counter (`org/libsdl/app/HIDDeviceManager.java:110`,
   `:120`, `:129-131`), keyed by a device identifier at run time.
5. **Private JSON files** in `filesDir`, written whole and renamed into place so both processes read them afresh
   (the game runs in its own process, `:native`, `AndroidManifest.xml:75`):
   - `controllers.json`: the controller binds and player slots (`data/Controllers.kt:208`, `:353-378`; F);
   - `overlay_layout.json`: the on-screen controls' layout (`overlay/OverlayLayout.kt:58`, `:64`, `:101-109`);
   - `mod_choices.json`: mods and cheats on or off per game (`data/Mods.kt:172-214`).
6. **No settings file adb can reach.** Nothing writes a config file under `Android/data` or shared storage. The
   parent's `xemu.toml` is gone: hakuX reads an old `x1box/xemu.toml` only to find the 0.3.x release's disk and
   BIOS files for a one-time migration (`data/PreviousVersion.kt:8-16`, `:27-28`, `:53-67`). So every route for
   hakuX is by hand or none.
7. The SharedPreferences mark (`sharedpreferences`, any case) is in six built files: `data/AppPrefs.kt`,
   `NativeCoreActivity.kt`, `data/GameSettings.kt`, `data/PreviousVersion.kt`, `data/Mods.kt`,
   `org/libsdl/app/HIDDeviceManager.java`. No `PreferenceManager`, no DataStore, no preference XML screens (the UI is
   Compose: `ui/settings/SettingsScreen.kt`).

### D. Keys in `x1box_prefs.xml`

Read by script: `probe_code_keys.py` (this session's scratch area) runs reap's own `android.code_keys`, unchanged,
over each marked file with a throw-away `Spec` (code file role `default`, `constants_from` NativeCoreActivity).

1. **`data/AppPrefs.kt`: 35 keys, no error.** Every getter and setter names its key by a `const val` of the file
   or `NativeCoreActivity.PREF_*`, or by a literal (`rememberLaunch`, :193-196). Types from the getters: 16 `bool`,
   17 `string`, 2 `int` (`render_scale` an `Int`, `console_clock_offset` a `Long`). The 35: `gamesFolders`, `gamesFolderUri`, `setup_complete`,
   `previous_version_migrated`, `uncap_fps`, `async_shaders`, `prebuild_shaders`, `console_timing`, `show_fps`,
   `turnip_note_shown`, `app_theme`, `show_hitches`, `render_scale`, `aspect_ratio`, `fxaa`, `upscale_filter`,
   `video_screen_format`, `video_480p`, `video_720p`, `video_1080i`, `video_pal60`, `video_av_pack`,
   `console_network`, `network_lan_peers`, `network_kai_engine`, `network_insignia_dns`, `insignia_registered`,
   `insignia_setup_uri`, `insignia_wizard_resume`, `console_language`, `console_clock_offset`, `dvdUri`,
   `current_game_relative_path`, `current_game_title`, `dvdPath`.
2. **`NativeCoreActivity.kt`: 4 keys, no error, all among the 35** (`show_fps` :436, `show_hitches` :437,
   `current_game_relative_path` :651, `dvdUri` :672). Its other `get…` calls are intent extras and resources, which
   the reader already passes over.
3. **Defaults the reader misses.** 8 getters give their default as a constant, which `literal()` returns as `None`:
   `app_theme` (`THEME_SYSTEM` = `"system"`, :80, :241), `render_scale` (`NativeCoreActivity.DEFAULT_SCALE` = `1`,
   :90, `NativeCoreActivity.kt:1147`), `aspect_ratio` (`ASPECT_AUTO` = `"auto"`, :95), `upscale_filter`
   (`UPSCALE_BILINEAR` = `"bilinear"`, :105), `video_screen_format` (`FORMAT_NORMAL` = `"normal"`, :114),
   `video_av_pack` (`AV_HDTV` = `"hdtv"`, :136), `console_network` (`NET_OFF` = `"off"`, :144), `console_language`
   (`LANG_AUTO` = `"auto"`, :179). (`gamesFolders` and `gamesFolderUri` default to `null`, which is no default.) `DEFAULT_SCALE` is an int `const val`, so a string-only constant map wouldn't do.
4. **Enum values aren't declared.** The string keys with a fixed set of values take them from constants
   (`THEME_SYSTEM/LIGHT/DARK` :241-243, `FORMAT_*` :252-254, `AV_*` :255-257, `NET_*` :265-268,
   `XBOX_LANGUAGES` :276, `NativeCoreActivity.ASPECT_AUTO`, `UPSCALE_BILINEAR/SGSR`, `NativeCoreActivity.kt:1149`, `:1152-1153`) grouped only by
   naming, with no list a reader can trust (the aspect choices other than `auto` live in the settings screen).
   Inferred: store them as `string`, as the getters say.
5. **Labels:** none a reader can tie to a key. The settings screen binds `R.string.settings_*` titles to `AppPrefs`
   properties (`ui/settings/SettingsScreen.kt:170-200`), not to keys.
6. **Secrets:** none. The network keys hold addresses (`network_lan_peers`, `network_kai_engine`,
   `network_insignia_dns`, :147-160), not passwords or tokens.
7. **Keys with no effect in a release build:** `show_hitches` (`AppPrefs.kt:83`, `NativeCoreActivity.kt:437`:
   `BuildConfig.DEBUG &&`) and `console_timing` (`data/GameSettings.kt:92-93`: always on outside debug).
8. **Keys only removed:** `mcpxUri`, `mcpxPath`, `flashUri`, `flashPath`, `hddUri`, `hddPath` (the 0.3.x
   release's, removed once migrated), `library_cover_grid`, `library_box_art_lookup` (`AppPrefs.kt:211-215`). They
   aren't get/put calls in AppPrefs, so a reader doesn't record them; PreviousVersion reads four of them through a
   variable (`data/PreviousVersion.kt:31`, `:35`).
9. **The other marked files fail the reader**, each for a run-time key: `GameSettings.kt:45`
   (`"$legacy/${s.key}"`), `PreviousVersion.kt:31` (`it`), `HIDDeviceManager.java:131` (`identifier`). `Mods.kt`
   gives 0 keys (`.all`). Each is an `unread` entry with its reason, as WatermelonDS's are.

### E. Places

1. **Games folder (`roms`):** picked in Android's folder picker, `ActivityResultContracts.OpenDocumentTree()`, at
   first run (`ui/setup/SetupScreen.kt:41-47`) and in Settings › Games (`ui/settings/SettingsScreen.kt:115-126`,
   "Add games folder" adds one, tapping a folder replaces it). Each pick is persisted
   (`data/Storage.kt:12-21`, `takePersistableUriPermission` :18, read and write) and kept privately as
   newline-separated URIs in `gamesFolders`, the first also in `gamesFolderUri` (`data/AppPrefs.kt:21-38`). A folder
   removed from the list has its grant released (`SettingsScreen.kt:122-124`, `Storage.kt:62-70`). So the place is a
   set of folders, each pick adding one, kept in the grant table: `{base: none}`, `moved_by: picker, kept: grant`,
   no marker (nothing is written into it). Startup forgets folders whose grant is gone and, with none left, runs
   the setup again (`AppPrefs.kt:206-226`, `LauncherActivity.kt:40-45`).
2. **Which folder has to be picked: the system's own, `ROMs/xbox`, not `ROMs`.** Two reasons, the first decisive:
   - **ES-DE's launches.** ES-DE v3.5.0 launches hakuX with `%ACTION%=android.intent.action.VIEW
     %DATA%=%ROMSAF%` (ES-DE `resources/systems/android/es_systems.xml:2249`; `es_find_rules.xml:258-262` names
     `com.rfandango.haku_x/.LauncherActivity`). `%ROMSAF%` is a Storage Access Framework URI, and ES-DE passes no
     access with it: the emulator needs its own, and "it has to be for the specific system. For instance
     `/storage/emulated/0/ROMs/n64` rather than `/storage/emulated/0/ROMs`" (ES-DE `ANDROID.md:49`). hakuX opens the
     URI as given, never through its own picked folder (`NativeCoreActivity.kt:670-687`,
     `openFileDescriptor(Uri.parse(uri))`), so a pick at `ROMs` leaves it without access and the game doesn't start.
     The author's own launch command has `tree/…ROMs%2Fxbox/document/…` (`HANDOFF.md:71`). Android's rule behind it: a
     tree grant covers URIs under the same tree ID, and `ROMs` and `ROMs/xbox` are different tree IDs (from Android's
     behaviour as I know it, not read here; device check 2).
   - **The library.** hakuX lists every `.iso`, `.xiso`, `.cso` and `.cci` in each games folder and its subfolders
     (`data/GameScanner.kt:25`, `:67-105`; ES-DE lists only `.iso` and `.xiso`), so at `ROMs` it would list PS2, GameCube, Wii and PSP images as Xbox games.
3. **Saves:** inside the native core's hard disk, a folder tree, not an image: `filesDir/native/hdd`
   (`data/hdd/HddStore.kt:18-19`), partition folders `Partition<n>` (`data/hdd/XboxHdd.kt:38`), E: is partition 1
   (:32), saves in `E:\UDATA` (`HddStore.kt:12-14`, :42). So `private`, `files/native/hdd/Partition1/UDATA`, fixed.
4. **States:** `filesDir/native/states/<game key>/slot<N>.hxs` with a `.jpg` thumbnail, ten slots
   (`data/SaveStateStore.kt:19-27`, :66). Private, fixed.
5. **No data folder that moves.** Everything is under `filesDir`; nothing takes a path or a pick for it. So no
   `data` place and no `data_folder`.
6. **System files: none needed.** "No BIOS, MCPX ROM or hard disk image is needed" (`README.md:26`;
   `ui/setup/SetupScreen.kt:29-33`; `res/values/strings.xml:4`). The kernel is reimplemented (`README.md:5-7`).
   What it can use, optionally, are a console's dumps, only to re-sign saves brought in from a real console or from
   xemu (`data/hdd/ConsoleFiles.kt:12-17`, `SaveResigner`):
   - `mcpx.bin` (exactly 512 bytes), `bios.bin` (any size from 0x40000 to 0x400000 bytes), `eeprom.bin` (exactly
     256 bytes) (`ConsoleFiles.kt:19-23`);
   - each picked one at a time in the Hard disk screen (`ui/hdd/HddScreen.kt:114`, `OpenDocument`) and copied into
     private `files/console/` (`ConsoleFiles.kt:30`, :55-66);
   - **or adopted** from `Android/data/com.rfandango.haku_x/files/x1box/` (`mcpx.bin`, `flash.bin` for
     `bios.bin`, `eeprom.bin`) when `files/console` lacks that file and the size fits (`ConsoleFiles.kt:75-85`),
     each time `status()` runs: when the Hard disk screen loads (`ui/hdd/HddViewModel.kt:97`) and in the migration
     screen (`ui/setup/MigrateViewModel.kt:73`). adb can write that folder
     (`docs/topics/devices.md` check 9, passed on the Nova). It's a placement route for the system-files design, not a
     need. An `hdd.img` there would start the 0.3.x migration (`data/PreviousVersion.kt:26-40`). `holds.sizes` is a list of
     exact sizes, so the stored scan couldn't state `bios.bin`'s range.
   - The dashboard (`xboxdash.xbe` and its folders) is also optional, the user's own zip unpacked into the C:
     partition folder (`data/hdd/Dashboard.kt:8-13`, :29-80), private.
7. **GPU drivers:** `Android/data/<pkg>/files/gpu_drivers/` holds driver packages, and the driver screen lists every
   valid `.zip` there (`GpuDriverHelper.kt:30`, `:207-215`); choosing one is a tap that unpacks it into private storage.
   So adb could put a Turnip package there. Not needed by any reap setting.
8. **Other private folders**, not places: `files/logs` (`data/Logs.kt:43`), `files/disc_info`, `files/mods`,
   `files/insignia`, `files/gpu_driver`, `files/native/mods.txt`.

### F. Hotkeys and controller binds

1. **Binds:** `controllers.json` in `filesDir` (`data/Controllers.kt:208`, :353-378): `slots` (four players, each
   `auto`, `device` or `off`), `profiles` keyed by a controller's model `m:<vendor>:<product>:<name>`
   (`Controllers.kt:235`) or unit `u:<descriptor>` (:236), and `names`. A profile binds each Duke input (`A B X Y
   BLACK WHITE START BACK LTHUMB RTHUMB DPAD_* LT RT LS_X LS_Y RS_X RS_Y`, :23-27) to up to two bindings, encoded
   `k<keycode>` or `a<axis><+|->` (:34-37), with dead zones and a threshold (:50-63). Plain file APIs: no mark, so
   the sweep can't see it. Private.
2. **Default binds,** when the controller has no saved profile (`Controllers.kt:248-293`): Android's standard
   gamepad keys by keycode (`A ← KEYCODE_BUTTON_A`, `B ← BUTTON_B`, `X ← BUTTON_X`, `Y ← BUTTON_Y`, `BLACK ←
   R1`, `WHITE ← L1`, `BACK ← SELECT`), the axes the device has. So `input: {autodetect: by_keycode, modifier:
   null}`, like melonDS's and PPSSPP's. Checked by script (`defaults_vs_models.py`) against every
   stored model and arrangement (7), all 24 slots each:
   - **the RP5 and the Nova in the Xbox arrangement: 24 of 24** act as on an Xbox pad, so `controls.layout: xbox`
     needs nothing done;
   - **the RP5 and the Nova in retro, the Thor in both, the Pocket DMG: 20 of 24.** The four face buttons are the
     other way round (south is B), which is the `nintendo` layout; the other 20 hold.

   The two arrangements are two pads
   (2022:3002 "Xbox Wireless Controller", 2022:3001 "Retroid Pocket Controller"), so a profile saved in one
   arrangement doesn't apply in the other (inferred from the model key).
3. **"Swap A/B and X/Y"** is one action on the Controller buttons screen (`ui/controllers/ControllerMappingScreen.kt:235-237`,
   `PadProfile.swapFaceButtons`, `Controllers.kt:65-77`; label `res/values/strings.xml:530`). The path: Settings ›
   Controls › Physical controllers › the controller › Controller buttons (`SettingsScreen.kt:169-178`;
   `ControllersScreen.kt:104`; strings `settings_section_controls` :294, `controllers_title` :506,
   `controllers_mapping_title` :521).
4. **No hotkeys.** The in-game menu opens on the system Back key unless a mapping binds it
   (`NativeCoreActivity.kt:1011-1018`), on a controller's Guide (`KEYCODE_BUTTON_MODE`) unless bound
   (:1024-1028; `input/PadRouter.kt:81`), on the on-screen jewel and on a swipe up (:696, :704-709). The menu holds
   Save state and Load state (slot dialogs), Controllers, the on-screen controls and Exit (:737-764). None of these is
   bindable: no hotkey key, no modifier, no chords. Fast-forward is the `uncap_fps` setting, not a key; `show_fps`
   turns the FPS overlay on or off (default on), not a key. Savestates can also be driven by
   `setprop debug.hakux.state save:<slot>` (`native/app/app_main.c:176-195`; `HANDOFF.md:47-48`), a debugging knob.

### G. First run

1. `LauncherActivity.onCreate` (`LauncherActivity.kt:36-104`): with no games folder granted (`folderReady` false)
   the app opens the setup, one screen whose Finish is enabled only once a picked folder is readable
   (`ui/setup/SetupScreen.kt:34-80`, :69-75). So `first_run.asks: pick`.
2. A frontend's launch (a VIEW intent, or a `rom_path` extra) goes straight to the core **only while a games folder is
   granted** (`LauncherActivity.kt:50-52`, `:134-140`). Before the setup, an ES-DE launch opens the setup instead
   (inferred; a device check).
3. The migration screen runs only when the 0.3.x release's data is present (`LauncherActivity.kt:47-48`,
   `PreviousVersion.find`): never on a wiped device.
4. An update check runs once per process at start, quietly; a failure is only logged (`data/Updates.kt:105-113`,
   `ui/HakuXApp.kt:90-95`). The library may show one dialog, once, recommending a Turnip driver: on
   a Qualcomm device on its own driver older than Vulkan 1.3 (`ui/HakuXApp.kt:115-137`, `GpuDriverHelper.kt:48-52`). It
   can be dismissed. Whether the RP5 gets it is a device check.

### H. Imports, exports and intents

1. Exported components: `LauncherActivity` only (`AndroidManifest.xml:30-49`): MAIN/LAUNCHER, and VIEW for `file:` and
   `content:` data of any type. The `rom_path` string extra is read as a file path (`LauncherActivity.kt:150-155`);
   with no storage permission (B.1) a path in shared storage isn't readable, so it serves only app-reachable paths
   (inferred). ES-DE's `hakuX (Standalone)` command launches it by VIEW (E.2).
2. No settings import or export. The Hard disk screen's backup is a zip of `files/native` (the disk and, optionally,
   the states) made and restored through the document picker (`data/hdd/Backup.kt:14-20`, `ui/hdd/HddScreen.kt:108-112`):
   a candidate for moving saves, not a settings route, and it has no intent.
3. No receiver or service is exported (`UpdateInstallReceiver` is `exported="false"`, `AndroidManifest.xml:64-66`).

### I. The generic Android readers against hakuX

Checked against the split in progress on `claude/refactor-split-a694be` (`381f0ff`), where `android.py` holds the
generic readers with their own `Spec` and `Layout`, and `melondsfamily.py` what melonDS and its forks share. Exported to
scratch and run there, unchanged, by a prototype (`hakux_proto.py`).

1. **Fits as it is.** `named_preferences_file`, `code_keys` and `sweep` read hakuX with no change: 35 keys, 4 places,
   the sweep clean with the four unread files of D.9. `Layout.settings` takes `android/settings.gradle.kts`, and the
   sweep finds the modules beside it, so the app sitting under `android/` needs nothing.
2. **Lacks one thing:** a getter's default given by a constant (D.3). Tried in a scratch copy: `code_keys` resolves the
   default through the constants it already reads, `Int` ones included. The 8 keys gain their defaults and nothing else
   in hakuX's scan changes. **melonDS (2.0.1, 60 keys) and WatermelonDS (0.8.0.rc3, 141 keys) still reproduce their
   stored scans byte for byte** with it (`reproduce.py`, over a copy of the main checkout's caches). Run again on the
   branch's tip, `752d881`: the unpatched readers give the same scan, and `sweep` is unchanged.
3. **`Layout` asks for preference-screen paths** (`main_screen`, `screen_dirs`, `arrays`, `strings`, `values`, `java`) an
   app with no such screens hasn't got; the prototype passes them empty. The readers it uses never look at them.
4. **hakuX's own:** the build (literals in one Gradle file, no flavor, no workflow), the places and the input tokens.
   `melondsfamily.py`'s `build`, `version`, `roms`, `saves_and_states`, `bios` and `input_mode` read melonDS's files.

### J. What `plan` prints

The prototype's stored scan and the draft mapping pass `load_stored`, `load_mapping` and `check_mapping`, and went
through the real settings step on a fake RP5 (`plan_hakux.py`: SDK 33, Xbox arrangement, hakuX 1.3.0, no grants).

1. A near-empty config gives two lines (the by-hand `controls.layout`, and `pick /storage/emulated/0/ROMs as hakux's
   roms folder`) and three notes (`hakux: no hotkey keys`; its saves and its states are `in a folder reap can't see`). A
   second `plan` after `apply` lists nothing.
2. That pick is the wrong folder (E.2). `apps.hakux.settings.folders.roms: ROMs/xbox` gives the right one today, and once
   the grant table holds it, `plan` stops listing it.
3. Someone who picked `ROMs` as told gets the right instruction once the wanted folder is `ROMs/xbox` (same device and
   state, the grant on `ROMs` still there): the text differs from the recorded one, so `plan` lists it again.
4. **It isn't hakuX's alone.** By script over ES-DE's `es_systems.xml` at v3.5.0 and the catalog branch's defaults: of
   the 16 systems whose default app isn't RetroArch, the command for that app uses `%ROMSAF%` in 13 (xbox, xbox360,
   n3ds, nds, gc, wii, wiiu, pico8, dreamcast, naomi, psx, ps2, psp) and in some of aPS3e's three for ps3. Eden's uses
   `%ROMPROVIDER%` and Vita3K's neither. As shipped today:
   - melonDS and WatermelonDS have the same `roms` place, so `plan` tells people to pick `ROMs`;
   - DuckStation's by-hand line gives the same root (`folders.roms = /storage/emulated/0/ROMs, in DuckStation's
     settings`);
   - PPSSPP has no `roms` place, so `plan` says nothing, while ES-DE says to add access to the games folder with
     PPSSPP's Browse button "or you will not be able to launch any games from ES-DE" (`ANDROID.md:648`).

### K. Device checks (only a device shows these)

In `devices.md` they take 40 to 45, in the design view's order: 2, 1, 4, 5, 3 and 6 below.

1. The games-folder pick shows in `dumpsys activity permissions` under hakuX's uid as a tree grant. hakuX also asks
   to persist each game it launches (`LauncherActivity.kt:74`, `:79`); whether Android grants that is not known, and
   `uri_to_path` drops such a URI.
2. With `ROMs/xbox` picked, an Xbox game starts from ES-DE; with `ROMs` picked instead, it doesn't (E.2).
3. An ES-DE launch before the setup opens the setup screen (G.2).
4. On the RP5 in the Xbox arrangement, Settings › Physical controllers › the pad › Test shows A on the south button with
   nothing changed (F.2).
5. The first start on a wiped RP5: the setup screen only, then whether the Turnip dialog appears (G.4).
6. The RP5's Back button opens the in-game menu (F.4).

## Decisions

- **Which release:** the one the pack installs, `v1.3.0` (A.5). The design first took the highest `vN.N.N` tag because git
  alone can read it. Changed after the cross-check: hakuX gives no reason of its own for a tag rule, the pack's rule
  reads what reap installs, and three other apps use or propose it.
- **Who builds the ROM-folder rule** (J.4, E.2): the Dolphin step thread, for every app, if the user approves. Not here.
- **What was read:** the files cited above in full or in the ranges named; targeted greps elsewhere
  (`getExternalFilesDir|filesDir|cacheDir|OpenDocument…` over the app; `sharedpreferences` over every built file;
  `.ini|.toml|getenv|debug.hakux` over `native/` and `hw/`).
- **Counting by script:** the keys in D come from reap's own `code_keys`, run unchanged, not from reading.
- **Checked by prototype, not by argument:** the readers' fit, the constant-default change and `plan`'s output come from
  scratch scripts run against the refactor branch's code and the shipped data. None of it is in the repository.
- **The APK wasn't read:** the manifest and Gradle file at the tag give the package, target SDK and permissions;
  reading the asset would only confirm them, and downloading it wasn't needed for the design.

## Progress

- 2026-12-22 12:58 CST: tags and releases listed; v1.3.0 fetched blob-less and checked out in scratch.
- 2026-12-22 13:01 CST: storage read: four private preference files, three private JSON files, no adb-reachable
  settings file; no BIOS needed.
- 2026-12-22 13:03 CST: `code_keys` probe: 35 keys from AppPrefs, 4 (repeats) from NativeCoreActivity; three marked
  files fail on run-time keys; 8 constant defaults missed.
- 2026-12-22 13:06 CST: places, binds, first run, intents and the readers' gaps written up.
- 2026-12-22 13:12 CST: prototype on the refactor branch: 35 keys, 4 places, sweep clean; melonDS and WatermelonDS
  reproduce with the constant-default change; `plan` run on a fake RP5. Found that ES-DE needs `ROMs/xbox` picked, not
  `ROMs`, and that this reaches melonDS, WatermelonDS and DuckStation as shipped. Note left for the sibling threads.
- 2026-12-22 13:15 CST: design view written. Its JSON excerpt was compared with the prototype's scan line by line, and its
  YAML run through the settings step on a fake RP5. Suites on 3.14 (what `uv run` picked here) and 3.11: 1208 passed, 1 skipped, each. Three
  backlog lines added.
- 2026-12-22 13:28 CST: revised after the orchestrator's cross-check: the release rule switched to the pack's, the
  ROM-folder rule handed to the Dolphin step thread, device checks numbered 40 to 45, the shared docs' wording below.
- 2026-12-22 13:40 CST: design approved by the user. The plan's code written and run in a scratch copy of `main`
  (`77bbbd1`): real scan, `accept` and `--reviewed` through the CLI give 35 keys in 4 places.
- 2026-12-22 ~13:59 CST: pre-flight by a subagent on Opus: the plan runs as written; 6 Important and 8 Minor findings, none
  Critical. Taken: all six, and of the Minor ones all but the `Bundle` keys (backlog) and `newest`'s default folder (the
  same line as WatermelonDS's). Of its 72 release mutations, 36 are now reported, up from 27, and no default is wrong.
- 2026-12-22 14:07 CST: the corrected plan replayed from its own text on a clean `main`: every step gives what it says. 1260 passed, 1
  skipped on 3.14 and 3.11; hakuX, melonDS and WatermelonDS reproduce; 26 ways of breaking the code are each caught by a
  test.

## Open / blocked

- Nothing here. The build's record is `tasks/2026-12-22-hakux-scanner-run.md`.
- Decision 1 (the ROM-folder rule) rests on ES-DE's guide and hakuX's source; no device has shown it (K.2).

## For the merge

Wording for the shared sentences, which the orchestrator writes. This thread edits only hakuX's own rows.

- **`docs/spec.md`, Status:** hakuX joins the scanners and stored scans that are built, and "the five scanned apps'
  mappings have their routes" counts one more. After the sentence on DuckStation's and NetherSX2's mappings: "hakuX's
  settings are private, so its mapping has one by-hand line, `controls.layout`, and its ROM folder is a pick."
- **`docs/topics/scanning.md`, Starting facts count:** one more app, one more private. Xemu keeps its row.
- **`docs/topics/settings.md`, An app's data folder:** "That's 8 of the 20 apps in scanning.md" counts one more app; the 8 stay.
- **`docs/topics/devices.md`, the sentence above the table of open checks:** "Checks 40 to 45 wait on the end-to-end run
  on the Retroid Pocket 5."
- **`docs/topics/scanning.md`, the paragraph on what `reap-scan` needs:** "only an app whose release rule is the pack's
  pick (WatermelonDS) reaches the GitHub API" is false with a second such app. Wording that suits every thread: drop the
  parenthesis.
- **`tasks/backlog.md`:** two of the refactor's lines are done by this work, unless another thread merged first: the tests
  for a `Layout` with its Gradle settings in a subfolder and a `Spec` with no helpers (`tests/test_scan_hakux.py`), and
  "no scanner has a DataStore marker" (hakuX's has one).
- **`docs/architecture.md`:** `hakux` in the `scan/apps/` row's list of scanners, as one that uses `android` directly and
  has no preference screens; `tests/test_scan_hakux.py` in the app-source row of Testing seams.
- **`docs/topics/writing.md`, Hotkeys:** hakuX joins the apps with no hotkey keys: "its menu opens on Back or Guide, and
  saving, loading and leaving are in that menu". **Controller binds:** hakuX joins ES-DE, melonDS and WatermelonDS as an
  app with no binds file reap can write.
