# ES-DE source research, for the scanner plan

## Status: Done
Started: 2026-10-14 18:55 CDT · Updated: 2026-10-14 19:13 CDT
Source read once at the highest `vN.N.N` tag; facts below are for whoever writes the ES-DE scanner plan.

- **Repository:** `https://gitlab.com/es-de/emulationstation-de.git`
- **Tag:** `v3.5.0` (annotated tag object `ebc142fcf34ea63bc7084f48d6b07bd49a8081f0`)
- **Commit:** `50e4b600ae533d772bae3ff880d11a09b05dbe84` ("Documentation update for the 3.5.0 release", 2026-09-30)
- **Cloned:** 2026-10-14 18:55 CDT, shallow, nothing built or run.
- `v3.4.1` (`5db4e2a32bd5852cc7a3dbeb298d85de86a536d7`, the earlier project's tag) was fetched only to read its
  `es-core/src/Settings.cpp`.

Paths without a prefix are ES-DE's, at v3.5.0. `reap:` is this repository. `earlier:` is the
`retro-emulation-scripts` repository. "Inferred" marks a conclusion the source doesn't state.

## A. Release rule and version

- **Tags:** 28 tags. Every tag is `vN.N.N` except `v1.0.0-alpha`. All are annotated (each has a `^{}` peeled
  entry in `git ls-remote --tags`). There are no `-android`, `-rc` or beta tags. Highest by number: `v3.5.0`.
- **Branches:** `master`, `stable-1.0` … `stable-3.5`, and `stable-3.x-AUR`. `stable-3.5` and
  `stable-3.5-AUR` point at the v3.5.0 commit. `stable-3.4` (`fdf463c`) is ahead of the `v3.4.1` commit.
- **Version declared in source:**
  - `es-core/src/ApplicationVersion.h:13-16`: MAJOR 3, MINOR 5, MAINTENANCE 0, `PROGRAM_RELEASE_NUMBER 52`.
  - `es-core/src/ApplicationVersion.h:18`: `#define PROGRAM_VERSION_STRING "3.5.0"`.
  - `CMakeLists.txt:25`: `set(ES_VERSION 3.5.0)`.
- **The Android version name is `<version>-<versionCode>`:**
  - `CHANGELOG.md:3`: `## Version 3.5.0 / 3.5.0-65`.
  - `es-app/src/main.cpp:721-722` logs `PROGRAM_VERSION_STRING "-" ANDROID_VERSION_CODE`.
  - `latest_release.json:9-10` gives `"androidVersionName": "3.4.1-58"` and `"androidVersionCode": "58"`. At
    this tag the file still describes 3.4.1 (`latest_release.json:6`).
  - The versionCode itself isn't in source. CMake receives it as a variable (`CMakeLists.txt:284`).
- **Android-only releases have no tag:**
  - `CHANGELOG.md:424` `3.3.0-50 (Android intermediate)`, `:979` `3.0.0-17`, `:1002` `3.0.0-15`.
  - Their version names start with a tagged `N.N.N`. Under reap's "starts with" rule
    (reap:docs/topics/writing.md, "When the app is newer than its mapping"), they read as that tag.
- **Which tag matches the user's APK:**
  - reap's catalog has no ES-DE entry: no `es-de`/`esde` in `reap:src/reap/data/`.
  - The APK is the user's own, from `extra-apks/` (reap:docs/topics/pack.md:65, reap:docs/topics/install.md:203).
  - Its versionName prefix `N.N.N` names the tag `vN.N.N`. Release rule as in reap:docs/topics/scanning.md:314.

## B. The Android build

- **Not public:**
  - The repository has no `build.gradle`, `AndroidManifest.xml`, `.java` or `.kt` file.
  - `FAQ-ANDROID.md:17`: "there is some Android-specific code that is copyrighted and closed source".
- **The closed C++ part is named but absent:** `es-core/CMakeLists.txt:177-182` adds
  `src/utils/PlatformUtilAndroid.h/.cpp` and `src/InputOverlay.h/.cpp` for Android. None of these files are
  in the tree, yet the code includes and calls them:
  - `es-core/src/utils/FileSystemUtil.cpp:12` and `es-app/src/main.cpp:47` include the header;
  - the calls are `Utils::Platform::Android::{checkConfigurationNeeded, startConfigurator,
    setDataDirectories, setROMDirectory, getCreateSystemDirectories, getInternalDirectory,
    getExternalDirectory, launchGame, …}` (22 distinct functions);
  - so is the `AndroidVariables::` class (`sROMDirectory`, `sInternalDataDirectory`, `sExternalDataDirectory`,
    `sIsHomeApp`, `sResetTouchOverlay`, `sHold`).
- **Package:**
  - `CMakeLists.txt:285`: `add_compile_definitions(ANDROID_APPLICATION_ID="org.es_de.frontend")`. This is
    the only package in source.
  - `ANDROID.md:7` links the Galaxy Store listing `org.es_de.frontend.galaxy`, a second package.
  - Huawei AppGallery is given only as `C111315115` (`ANDROID.md:7`), not a package.
- **Flavor:** none in source. `target_sdk` isn't in source either. Docs only give "64-bit Android 10 or
  later" (`FAQ-ANDROID.md:29,45`).
- **ABI:** `CMakeLists.txt:382-393` accepts `arm64-v8a`, `armeabi-v7a` and `x86_64`. The API level is
  `${ANDROID_PLATFORM}`, passed in by the private build.
- **GLES (inferred):** the Android build sets `GLES=ON`, because `CMakeLists.txt:687-688` links OpenGL ES 3
  only `if(GLES AND ANDROID)`, and `GLES` defaults to OFF (`:39`). So `USE_OPENGLES` is defined
  (`:297-298`), and `AntiAliasing` doesn't exist on Android (C below).
- **Consequence for `build`:** the scanner can give `package` (from `CMakeLists.txt:285`), `flavor: null` and
  `target_sdk: null`.

## C. Settings keys and defaults

### Where, and the forms
- **File and function:** `es-core/src/Settings.cpp`, `Settings::setDefaults()` (`:91-418`). Every key is
  one map assignment, `{default, current}` set to the same value:
  - string `:105` `mStringMap["Scraper"] = {"screenscraper", "screenscraper"};`
  - bool `:108` `mBoolMap["ScraperUseAccountScreenScraper"] = {true, true};`
  - int `:147` `mIntMap["ScraperRetryOnErrorCount"] = {3, 3};`
  - float: none. `mFloatMap` is declared (`es-core/src/Settings.h:53`) and handled by load and save
    (`Settings.cpp:428`, `:483-484`, `:493-494`), but no key uses it.
- **Irregular lines a parser must handle:**
  - `:113` is a commented-out key, `// mBoolMap["ScrapeControllers"] = {true, true};`.
  - `:176` is a string default holding a comma: `"name, ascending"`.
  - `:200` has an expression default: `5 * 60 * 1000`.
  - `:406-417` default to enum constants (`ViewTransitionAnimation::INSTANT`), split over two lines. All six
    are never written to the file (below).
  - Two keys are defined twice under `#if/#else`: `KeyboardQuitShortcut` (`:278-282`; Android gets `"AltF4"`)
    and `VideoUpscaleFrameRate` (`:298-302`; Android gets `false`).

### Counts (case set: every `m*Map["…"] =` line in `setDefaults`, comment lines excluded)
| set | total | bool | int | string | float |
|---|---|---|---|---|---|
| definition lines | 216 | | | | |
| distinct keys, all platforms | 214 | 126 | 31 | 57 | 0 |
| **in an Android build** (`__ANDROID__`, `__linux__`, `__unix__`, `USE_OPENGLES` defined) | **203** | 119 | 29 | 55 | 0 |
| Android keys that `saveFile` writes (not in `settingsSkipSaving`) | 177 | 106 | 17 | 54 | 0 |

- **How Android-only keys are marked:** `#if defined(__ANDROID__)` or `#if defined(__ANDROID__) ||
  defined(__IOS__)`. There are 14 such keys:
  - `AudioDriver` `:235-237`;
  - `InputTouchOverlaySize/Opacity/FadeTime`, `InputTouchOverlay` `:247-252`;
  - `RetroArchCoreQueryExperimental`, `RetroArchSAFMode` `:303-306`;
  - `LaunchOnOtherScreen` `:310-312`;
  - `BackEventAppExit` `:323-325`;
  - `ImporterMediaTarget`, `ImporterImportMedia`, `ImporterImportMediaAdditional`,
    `ImporterImportMediaOverwrite`, `ImporterGamesOnly` `:341-347`.
- **Absent on Android, 11 keys:**
  - `AntiAliasing` `:271-273` (`!USE_OPENGLES`);
  - `DisplayIndex` `:274-276`;
  - `ApplicationUpdaterPrereleases` `:286-288`;
  - `HideTaskbar` `:289-291`;
  - `RunInBackground` `:292-294`;
  - `VideoHardwareDecoding` `:295-297`;
  - `DisableComposition` `:320-322`;
  - `ShowQuitMenu` `:331-333`;
  - `ImporterStripSpecialChars` `:338-340`;
  - **`ROMDirectory` `:379-381`** and `UserThemeDirectory` `:384-386`, both `!defined(__ANDROID__) &&
    !defined(__IOS__)`.

### The file on the device, and its XML shape
- **Path:** `getAppDataDirectory() + "/settings/es_settings.xml"`, at `Settings.cpp:422` (save) and `:452`
  (load).
- **Older location:** `es-app/src/main.cpp:787-794` moves a legacy `<data>/es_settings.xml` into `settings/`.
  `es_input.xml` gets the same move at `:795-801`.
- **Writer (`Settings.cpp:61-75`, `:420-448`):**
  - one element per key, whose tag is the type: `bool`, `int`, `float` or `string` (`:426-428`, `:435`);
  - each element has a `name` and a `value` attribute (`:72-73`, `:436-437`);
  - the elements are top-level siblings with **no root element** (`doc.append_child` straight on the
    document);
  - the file is written with pugixml's `doc.save_file(path)` (`:443`), with no format options;
  - `INSTALL-DEV.md:1092` shows a line: `<string name="ROMDirectory" value="~/games/ROMs" />`.
- **Reader (`Settings.cpp:450-497`):**
  - it reads the same elements either under a `<settings>` root (`:477-487`, described as the future
    format, `:468-476`) or at top level (`:489-496`);
  - a bool is read with pugixml `as_bool()`.
- **Every key is written:** `saveFile` writes the whole map, whether or not a value differs from its default.
- **Keys read but never written:** `settingsSkipSaving` (`Settings.cpp:27-59`) lists 26 names, all in the
  Android set. `loadFile` still reads them from the file (`:489-496`), and `setX` doesn't mark a change for
  them (`:520-522`). So such a key in the file takes effect until ES-DE next saves, which drops it.
- **Keys the defaults list lacks:**
  - Every `Settings::getInstance()->get*/set*` call in `es-app/src` and `es-core/src` names a literal key,
    and every such literal is in `setDefaults` (scripted check; the only extra literals, `playcount`,
    `playtime` and `rating`, are game metadata in `FileSorts.cpp`, not settings).
  - `setX` on an unknown name adds it (`Settings.cpp:517-518`), and `loadFile` sets every name it finds. So a
    foreign key in the file survives ES-DE's next save.
  - The public Android code never sets `ROMDirectory`. Its only writers are in the non-Android branch of
    `es-app/src/views/ViewController.cpp:286-350`.
- **Lists and indexed keys:**
  - No key has a number in its name.
  - `CollectionSystemsAuto` and `CollectionSystemsCustom` hold comma-separated lists inside one string
    (`es-app/src/CollectionSystemsManager.cpp:241-242`, `:255-256`).
- **Secrets:**
  - `ScraperUsernameScreenScraper` `:106` and `ScraperPasswordScreenScraper` `:107`.
  - `UIMode_passkey` `:383` (default `uuddlrlrba`) is the kiosk-unlock button sequence. Whether it counts as
    secret is an open question.
- **Types:**
  - The source gives only bool, int, float and string.
  - Folder-valued strings that a name rule could call `path`: `MediaDirectory` `:267`,
    `ScreensaverSlideshowCustomDir` `:212` and `ApplicationUpdaterDownloadDirectory` `:285`.
  - **Enums:** the values and labels are in the menus, as `OptionListComponent::add(label, value, …)`. For
    example, `InputControllerType` is at `es-app/src/guis/GuiMenu.cpp:1375-1381`.
- **Labels:** a GUI-exposed key appears as `s->addWithLabel(_("LABEL"), var)` plus `setX("Key",
  var->get…())`, for example `GuiMenu.cpp:1574-1577`. A pattern match over `es-app/src/guis/*.cpp` and
  `es-app/src/*.cpp` finds a label for 154 of the 214 keys.

### Earlier project vs this tag
- The earlier data has 211 keys, all in `es_settings.xml`: 124 bool, 31 int, 56 string.
- **v3.4.1 has 210 active keys.** The earlier 211 includes `ScrapeControllers`, which is commented out
  there too (v3.4.1 `Settings.cpp:113`).
- **v3.5.0 adds 4 keys:** `CustomEventScriptsBrowsingNonBlocking`, `RetroArchCoreQueryExperimental`,
  `RetroArchSAFMode` and `SplashScreenProgressBarColor`.
- **The earlier data ignores `#if`:** it includes the 11 keys absent on Android. Among them is
  `ROMDirectory`, which is already `!defined(__ANDROID__)` at v3.4.1 `Settings.cpp:374-376`.

## D. Places

### The data folder (`ES-DE`)
- **Decided in closed code:**
  - `es-app/src/main.cpp:657-665` runs the configurator when
    `Utils::Platform::Android::checkConfigurationNeeded()` holds, waits on `AndroidVariables::sHold`, and
    exits if configuration is still needed.
  - `:667` `setDataDirectories()` and `:668` `setROMDirectory()` follow.
  - On Android `getHomePath()` returns `FileSystemVariables::sAppDataDirectory`
    (`es-core/src/utils/FileSystemUtil.cpp:189-191`; declared `FileSystemUtil.h:18-22`), and
    `getAppDataDirectory()` returns `getHomePath()` (`:261-262`).
  - The `ESDE_APPDATA_DIR` override is for other platforms only (`:268-272`; `INSTALL-DEV.md:1170` says
    "except Android and Windows").
- **First-run pick (docs and changelog, not code):**
  - `ANDROID.md:17`: the configurator asks you to "define an application data directory". "By default this
    will be placed in the _ES-DE_ directory in the root of your device's internal storage."
  - `CHANGELOG.md:667`: the onboarding configurator uses "the SAF directory picker".
  - `CHANGELOG.md:953`: the ES-DE and ROMs directories can be on USB storage (`/mnt/media_rw/`).
  - `main.cpp:640-642` and `FAQ-ANDROID.md:59`: either directory may be on an SD card.
- **Where the pick is kept:** not in public source.
  - `ANDROID.md:27`: the configurator runs again after revoking the storage permission, clearing the app's
    storage, or renaming the ES-DE or ROMs directory.
  - So, inferred: the pick is kept privately, and checked against the folder's existence on each start.
- **`at_volume_root` (reap:docs/topics/scanning.md:180-181):** the public source doesn't confirm it.
  - Only the default is stated (the root of internal storage).
  - Whether the picker takes a volume and ES-DE appends `ES-DE`, or takes any folder, is in the closed
    configurator.
  - The earlier data has a device finding that the owner picked `<card>/ES-DE` (below).
- **What ES-DE creates in it on each start (`main.cpp`):**
  - `logs/` `:688`;
  - `settings/` `:772-784`;
  - `settings/es_settings.xml` if missing `:806-812`;
  - `gamelists/` `:848`;
  - the media folder `:865` with `.nomedia` `:931-940`;
  - `themes/` with `.nomedia` `:882-898`;
  - `scripts/` `:948`;
  - `screensavers/custom_slideshow` with `.nomedia` `:966-1003`;
  - `controllers/` `:1008-1021`;
  - `custom_systems/` (`es-app/src/SystemData.cpp:1328-1337`).
- **Marker:**
  - The public code checks no marker to recognise an existing data folder. `checkApplicationDataDirectory()`
    (`main.cpp:455-481`) only creates it, and the recognition is in `checkConfigurationNeeded` (closed).
  - Candidate markers are files ES-DE always creates: `settings/es_settings.xml` (`main.cpp:806-812`) and
    `logs/es_log.txt`.
  - The code has no `.emulationstation` check. `CHANGELOG.md:1027` says 3.0 renamed the data directory from
    `.emulationstation` to `ES-DE`.

### The settings file
- `<data>/settings/es_settings.xml` (`Settings.cpp:422`, `:452`). It is fixed under the data folder and has
  no mover.
- `<data>/settings/es_input.xml` (`es-core/src/InputManager.cpp:203-205`) is beside it (E).

### The ROM folder
- **No key on Android:**
  - `FileData::getROMDirectory()` returns `AndroidVariables::sROMDirectory` (`es-app/src/FileData.cpp:275-276`),
    which closed code sets (`main.cpp:668`).
  - The `ROMDirectory` key exists only off Android/iOS (`Settings.cpp:379-381`).
  - On Android the "no games" dialog has no CHANGE button for the ROM path (`ViewController.cpp:274-279`
    vs `:281-351`).
- **Default and pick:**
  - `ANDROID.md:19`: the default is `ROMs` in the root of internal storage, and it can be moved "using the
    Android file selector GUI" during onboarding.
  - Picking an SD card leaves an empty `ROMs` on internal storage, which the user deletes by hand.
  - `USERGUIDE.md:1290-1294` gives examples `/storage/emulated/0/ROMs` and `/storage/459E-3A7F/ROMs`.
  - So: moved by a first-run pick, kept privately.
- **The configurator's "create the system directories" step:**
  - `ANDROID.md:21` describes it. `main.cpp:1106-1110` runs `SystemData::createSystemDirectories()` when
    `getCreateSystemDirectories()` (closed) is true.
  - It creates `<ROMs>/<system path>/systeminfo.txt` per system (`SystemData.cpp:1487`, `:1563-1617`) and
    `<ROMs>/systems.txt` (`:1644-1660`).
  - It skips the 12 placeholder systems unless `CreatePlaceholderSystemDirectories` is on (`:1517-1528`).
  - The no-games dialog offers the same as CREATE (`ViewController.cpp:352-388`).
- **Marker:** `<ROMs>/.nomedia` is created on every start if it's missing (`main.cpp:1211-1219`).
  `systems.txt` exists only after the directory-creation step.
- **Can be on another volume than the data folder:** yes. `FAQ-ANDROID.md:154` says "the ROMs moved to
  another device than the application data directory", and the two are picked separately (`ANDROID.md:17`,
  `:19`).
- **Per-system relocation:** a system can be moved by an absolute `<path>` in
  `<data>/custom_systems/es_systems.xml` (`ANDROID.md:112`, example `:120-134`). A custom system with the same
  `<name>` wins, because the custom file is read first and later duplicates are skipped
  (`SystemData.cpp:1339-1344`, `:963-976`).
- **The system folders are case-sensitive and lower-case** (`FAQ-ANDROID.md:99`).

### Other folders
All are under the data folder and fixed, except where a mover is given.

| folder | where | mover | evidence |
|---|---|---|---|
| `gamelists/<system>/gamelist.xml` | `<data>/gamelists/<system name>/` | none on Android. `LegacyGamelistFileLocation` (bool, default false, `Settings.cpp:375`) reads `<rom dir>/gamelist.xml` instead | `SystemData.cpp:1719-1752` |
| `downloaded_media` | `<data>/downloaded_media/` | key `MediaDirectory` (string, default `""`, `Settings.cpp:267`; in the Android build) | `FileData.cpp:309-336`; menu `GuiMenu.cpp:1677-1716` |
| themes | read from `<internal program data>/themes`, `<data>/themes` and `getInternalAppDataDirectory()/themes` (`ThemeData.cpp:885-888`). The theme downloader writes the last (`GuiThemeDownloader.cpp:186-187`), which is `AndroidVariables::sExternalDataDirectory` (`FileSystemUtil.cpp:287-294`), set in closed code. Docs call it "application-internal storage", deleted on uninstall (`USERGUIDE.md:737`, `ANDROID.md:39`). Inferred `app_external`, unconfirmed | none (`UserThemeDirectory` is compiled out on Android, `Settings.cpp:384-386`) | |
| `custom_systems` | `<data>/custom_systems/`, holding `es_systems.xml`, `es_find_rules.xml`, `es_import_rules.xml`, `es_systems_sorting.xml` | none | `SystemData.cpp:46-51`, `:227`, `:1221`, `:1328-1344`; `USERGUIDE.md:371` |
| `scripts` | `<data>/scripts/` | none | `main.cpp:944-962` |
| `collections` | `<data>/collections/custom-<name>.cfg` | none | `CollectionSystemsManager.cpp:1683-1693` |
| `controllers` | `<data>/controllers/es_controller_mappings.cfg` | none | `InputManager.cpp:101-106` |
| `resources` override | `<data>/resources/<path>` overrides any bundled resource, `es_systems.xml` included | none | `es-core/src/resources/ResourceManager.cpp:34-37`; `INSTALL-DEV.md:1196` |

### Each system's emulator
- **Stored per system in `<data>/gamelists/<system>/gamelist.xml`:**
  `<alternativeEmulator><label>LABEL</label></alternativeEmulator>`.
  - The element is written as a top-level sibling *before* `<gameList>`
    (`es-app/src/GamelistFileParser.cpp:435-436`, `:478-480`).
  - It is read from either place (`:190-192`).
  - `LABEL` must equal a `<command label="…">` of that system in the loaded `es_systems.xml`, or it is
    marked `<INVALID>` (`:196-215`) and a dialog shows on start (`main.cpp:1201-1209`).
  - Choosing the default (first) command removes the element (`GuiAlternativeEmulators.cpp:171-176`,
    `GamelistFileParser.cpp:452-453`).
  - `updateGamelist` re-reads the file and keeps unrelated content (`GamelistFileParser.cpp:382-418`).
- **Not in `es_settings.xml`.**
  - `AlternativeEmulatorPerGame` (bool, default true, `Settings.cpp:307`) enables a per-game override, the
    `altemulator` metadata in the game's `<game>` entry (`FileData.cpp:983-995`).
  - Precedence: game, then system, then the first command (`FileData.cpp:979-1018`).
- **On Android, `<launchOnOtherScreen>false</launchOnOtherScreen>` sits inside `<gameList>`**
  (`GamelistFileParser.cpp:219-229`, `:456-473`).

### `resources/systems/android/es_systems.xml`
- **Which file is loaded:**
  - `SystemData.cpp:1346-1355`: `es_systems_saf.xml` when `RetroArchSAFMode` is on, else `es_systems.xml`.
  - Both have 2310 lines and the same systems and labels in the same order (scripted). They differ in
    RetroArch's `%EXTRA_ROM%` (432 commands use `%ROMSAF%`).
  - The files are bundled as APK assets (`ResourceManager.cpp:61-67`). `INSTALL-DEV.md:1841` says they
    "can't be accessed directly".
- **Shape:**
  - root `<systemList>` (`:3`);
  - 195 `<system>` entries, each with `name`, `fullname`, `path`, `extension`, one or more `command`,
    `platform`, `theme` (example `:4-12`);
  - 747 `<command>` elements, 735 with `label`;
  - the 12 without a label are the 12 placeholder systems (`ags`, `android`, `desktop`, `fpinball`, `kodi`,
    `lutris`, `mame-advmame`, `mugen`, `solarus`, `trs-80`, `xboxone`, `zxnext`), each with one
    `PLACEHOLDER %ROM%` command;
  - no system has two commands with the same label.
- **ROM folders:** every system's `<path>` is `%ROMPATH%/<name>`, all 195, so the system folder under ROMs is
  the system name (scripted check). `%ROMPATH%` expands to the ROM directory (`SystemData.cpp:982`). A
  missing folder skips the system (`:993-1000`).
- **Launch commands:**
  - Each `%EMULATOR_<NAME>%` names an `<emulator name>` in `es_find_rules.xml`. There are 104 distinct
    names; all have a rule, and one rule (`MAME4DROID-2024`) is unused.
  - 434 commands launch RetroArch. Every one passes
    `%EXTRA_CONFIGFILE%=%EXTERNALDATA%/Android/data/%ANDROIDPACKAGE%/files/retroarch.cfg` and
    `%EXTRA_LIBRETRO%=%INTERNALDATA%/%ANDROIDPACKAGE%/cores/<lib>_libretro_android.so`. 432 also pass
    `%EXTRA_ROM%`.
  - None passes `SDCARD` or `EXTERNAL` (0 matches in both files). This bears on reap's open check
    "ES-DE and `SDCARD`/`EXTERNAL`".
  - `%INTERNALDATA%` and `%EXTERNALDATA%` expand to `/data/user/<id>` and `/storage/emulated/<id>`
    (`FileData.cpp:1972-1976`).
  - One irregular core file: `n3ds` "Azahar" uses `cores/azahar_libretro.so`, with no `_android` (`:1210`).
  - 18 commands use no `%EMULATOR_…%`: placeholders, and `%ANDROIDAPP%=%FILEINJECT%`.
- **`es_find_rules.xml`:**
  - root `<ruleList>` (`:3`), 105 `<emulator name>` entries;
  - every rule is `type="androidpackage"`;
  - each `<entry>` is `package[/activity]`, tried in order (`INSTALL-DEV.md:1848-1850`);
  - for example `RETROARCH` → `com.retroarch.aarch64`, `com.retroarch.ra32`, `com.retroarch` (`:4-12`);
  - parsed at `SystemData.cpp:115-177`, where Android accepts `androidpackage`, `systempath` and
    `staticpath` (`:141-142`);
  - `<data>/custom_systems/es_find_rules.xml` is read first and wins per emulator name (`:46-51`,
    `:122-128`).
- **Find rules for reap's apps** (`es_find_rules.xml` line):

  | find rule | line | packages |
  |---|---|---|
  | `APS3E` | 19 | `aenu.aps3e(.premium)` |
  | `AZAHAR` | 55 | `org.azahar_emu.azahar` |
  | `CEMU` | 81 | `info.cemu.cemu` |
  | `DOLPHIN` | 115 | `org.dolphinemu.dolphinemu/.ui.main.TvMainActivity` |
  | `DUCKSTATION` | 151 | |
  | `EDEN` | 157 | `dev.eden.eden_emulator` |
  | `FLYCAST` | 203 | |
  | `MELONDS` | 368 | `me.magnum.melonds`, `me.magnum.melondualds` |
  | `NETHERSX2` | 423 | `xyz.aethersx2.android` |
  | `PICO-8` | 471 | |
  | `PPSSPP` | 504 | `org.ppsspp.ppssppgold`, `org.ppsspp.ppsspp` |
  | `VITA3K` | 612 | |
  | `WATERMELONDS` | 619 | |
  | `X1-BOX` | 655 | `com.izzy2lost.x1box` |
  | `XENDROID` | 661 | |

- **Candidate ES-DE system per reap system:**
  - The candidate names are my judgment, to be confirmed. Which command launches reap's default
    emulator was checked by script: RetroArch by its core file, a standalone app by its find-rule package.
  - Most have a match. The first command is ES-DE's default; reap's emulator is often not it, for example
    psx `#4 'DuckStation (Standalone)'`, psp `#1 'PPSSPP (Standalone)'`, gc/wii `#1 'Dolphin
    (Standalone)'`, n3ds `#1 'Azahar (Standalone)'`, nds `#2 'melonDS (Standalone)'`.
  - **No command for `nintendo_64` = retroarch/`mupen64plus_next`:** ES-DE's n64 RetroArch entry is
    `mupen64plus_next_gles3_libretro_android.so` (`es_systems.xml:1225-1240`).
  - **Ambiguous:** `ps2` has both `'NetherSX2 (Standalone)'` (`:1557`) and `'AetherSX2 (Standalone)'`
    (`:1560`) on the same `%EMULATOR_NETHERSX2%`.
  - **Several candidate ES-DE systems:** arcade_* (`fbneo`/`arcade`, `mame`/`arcade`), tg16/`pcengine`,
    tg-cd/`pcenginecd`, `nes`/`famicom`, `snes`/`sfc`/`snesna`, `segacd`/`megacd`, `genesis`/`megadrive`,
    `naomi`/`naomi2`/`naomigd`.

## E. Input

| key | default | line | notes |
|---|---|---|---|
| `InputControllerType` | `xbox` | `Settings.cpp:246` | enum `xbox`, `xbox360`, `ps123`, `ps4`, `ps5`, `switchpro`, `snes` (`GuiMenu.cpp:1375-1381`). Cosmetic only: help icons (`USERGUIDE.md:4318-4320`) |
| `InputSwapButtons` | `false` | `:254` | label "SWAP THE A/B AND X/Y BUTTONS" (`GuiMenu.cpp:1574`). Swaps a↔b and x↔y for controllers, not the keyboard (`InputConfig.cpp:147-156`). `snes` controller type also swaps the help symbols (`UIModeController.cpp:130`) |
| `InputOnlyFirstController` | `false` | `:253` | |
| `InputIgnoreKeyboard` | `false` | `:255` | |
| `InputDeviceNotifications` | `true` | `:256` | |
| `InputTouchOverlay` | `true` | `:251` | Android/iOS. The configurator resets it to true (`main.cpp:819-825`; `ANDROID.md:31-33`) |
| `InputTouchOverlaySize`, `InputTouchOverlayOpacity`, `InputTouchOverlayFadeTime` | `medium`, `normal`, `6` | `:248-250` | Android/iOS |

- **No hotkey modifier.** ES-DE is a frontend and has no hotkey keys.
- **Pad handling:**
  - SDL GameController API, with mappings from `<data>/controllers/es_controller_mappings.cfg` or the
    bundled one (`InputManager.cpp:96-108`).
  - Per-pad configs in `settings/es_input.xml`: `<inputList><inputConfig type="controller" deviceName
    deviceGUID><input name type id value/>` (`InputConfig.cpp:201-224`, `InputManager.cpp:186`), matched by
    `deviceGUID` (`InputManager.cpp:542-543`).
  - A pad with no saved config gets SDL GameController positions by default (`InputManager.cpp:594-627`).
- **Not "by name" or "by keycode" in reap's sense:** it detects pads by SDL GUID plus SDL's mapping database.

## F. A deterministic, release-checked scanner

Named files (paths at v3.5.0), and the tokens whose absence should be a `ScanError`:

| file | read for | tokens to require |
|---|---|---|
| `es-core/src/Settings.cpp` | keys, types, defaults; Android set by evaluating `#if`; the write form | `void Settings::setDefaults()`, `void Settings::saveFile()` (body bounds); `m(Bool\|Int\|Float\|String)Map["` lines (no match = no keys); every `mXMap[` line must parse, as RetroArch's scanner does for `SETTING_`; `settingsSkipSaving`; `"/settings/es_settings.xml"`; `append_attribute("name")`, `append_attribute("value")`; `saveMap<…>(doc, mBoolMap, "bool")` and the `"int"`, `"float"`, `doc.append_child("string")` writers; `#if` lines naming only known macros (`__ANDROID__`, `__IOS__`, `__APPLE__`, `_WIN64`, `__unix__`, `__linux__`, `__FreeBSD__`, `USE_OPENGLES`, `STEAM_DECK`, `RETRODECK`, `VIDEO_HW_DECODING`), else a problem |
| `es-core/src/ApplicationVersion.h` | `version` | `#define PROGRAM_VERSION_STRING "` (check equal to the tag without `v`) |
| `CMakeLists.txt` | `build.package` | `ANDROID_APPLICATION_ID="` |
| `es-core/src/utils/FileSystemUtil.cpp` | data folder comes from closed code | `homePath = FileSystemVariables::sAppDataDirectory;` and the `__ANDROID__` branch `return getHomePath();` |
| `es-app/src/main.cpp` | first-run picks; folders created | `Android::checkConfigurationNeeded()`, `Android::startConfigurator()`, `Android::setDataDirectories()`, `Android::setROMDirectory()`, `Android::getCreateSystemDirectories()`; `"/settings"`, `"/gamelists"`, `"/scripts"`, `"/controllers"`, `".nomedia"` |
| `es-app/src/FileData.cpp` | ROM folder (no key), media folder key | `return AndroidVariables::sROMDirectory;`, `getString("MediaDirectory")`, `"/downloaded_media/"`, `"altemulator"` |
| `es-app/src/SystemData.cpp` | gamelist place; systems and find-rule files; custom_systems | `"/gamelists/"`, `"/gamelist.xml"`, `"/custom_systems"`, `":/systems/android/es_systems.xml"`, `":/systems/android/es_systems_saf.xml"`, `"RetroArchSAFMode"`, `":/systems/android/es_find_rules.xml"`, `"androidpackage"` |
| `es-app/src/GamelistFileParser.cpp` | the per-system emulator key | `"alternativeEmulator"`, `child("label")`, `doc.prepend_child("alternativeEmulator")`, `"gameList"` |
| `es-app/src/CollectionSystemsManager.cpp` | collections folder | `"/collections"`, `"/custom-"` |
| `es-core/src/InputManager.cpp` | `es_input.xml`, mappings | `"/settings/es_input.xml"`, `"/controllers/es_controller_mappings.cfg"`, `find_child_by_attribute("inputConfig", "deviceGUID"` |
| `resources/systems/android/es_systems.xml` (and `_saf`) | systems, labels, ROM folder names | root `systemList`; each `system` has `name`, `path` starting `%ROMPATH%`, ≥1 `command`; a labelled command for every multi-command system |
| `resources/systems/android/es_find_rules.xml` | emulator → packages | root `ruleList`; every `%EMULATOR_X%` used in `es_systems.xml` has `<emulator name="X">` |
| (optional) `es-app/src/guis/GuiMenu.cpp` and the other `Gui*.cpp` | labels and enum values | `addWithLabel(_("` |

- **Release rule:** highest `v(\d+)\.(\d+)\.(\d+)` tag on `https://gitlab.com/es-de/emulationstation-de.git`.
  It excludes `v1.0.0-alpha`. The tags are annotated, so the scanner uses the peeled commit.
- **versionCode:** if wanted, it is readable only from `CHANGELOG.md`'s heading
  (`## Version 3.5.0 / 3.5.0-65`, `:3`). That is docs, not code.

## G. Shapes the schema lacks

Against reap:docs/topics/scanning.md as it stands:

1. **ES-DE's XML isn't plain nested XML.**
   - The `format` values are a single `xml` (`scanning.md:128-129`), and keys are "nested names"
     (`:55-56`).
   - `es_settings.xml` instead has the type as the element tag, the key as the `name` attribute, the value
     as the `value` attribute, and no root element (`Settings.cpp:61-75`, `:426-438`; read with or without
     `<settings>`, `:477-496`).
   - `gamelist.xml` puts `<alternativeEmulator>` beside `<gameList>` at top level
     (`GamelistFileParser.cpp:435`, `:478`).
   - A custom `es_systems.xml` may put `<loadExclusive>` beside `<systemList>` (`SystemData.cpp:855`, `:885`).
   - Neither the `format` value nor the key path says how a writer encodes such a key. A standard
     single-root XML parser rejects these files (reap:docs/topics/writing.md lists "XML, for ES-DE and Cemu").
2. **No per-system scope.**
   - `gamelists/<system name>/gamelist.xml` (`SystemData.cpp:1719-1749`) is one file per ES-DE system.
   - The scope values are `core`, `content_folder` and `game` (`scanning.md:166`), and `{content_folder}` is
     "the name of the folder a game is in" (`:167-168`). For a game in a subfolder of a system folder,
     that isn't the system name.
3. **Enum values that differ by scope.** `alternativeEmulator/label`'s allowed values are that system's
   command labels: 735 labels over 195 systems (`GamelistFileParser.cpp:196-215`). `values` is one list per
   key (`scanning.md:72-73`).
4. **No field for launch options.**
   - The route for `systems.<system>.emulator` needs, per system, each command's label, its find-rule name,
     that rule's packages, and for RetroArch the core file.
   - The stored scan has only `format`, `app`, `build`, `source`, `version`, `places`, `input` and `keys`
     (`scanning.md:37-46`).
   - Without such a field, a renamed label can't be caught by compare. It would surface only on the device,
     as ES-DE's `<INVALID>` dialog (`main.cpp:1201-1209`).
5. **A key read but not persisted.** The 26 `settingsSkipSaving` keys are read from the file but dropped
   on the next save (`Settings.cpp:27-59`, `:489-496`, `:520-522`). The schema has no flag for this.
6. **Selecting an XML list element by a child's value.** Relocating one system means a `<system>` in
   `custom_systems/es_systems.xml` picked by its `<name>` child (`SystemData.cpp:963-976`). A key path of
   nested names can't address it. This matters only if reap takes on custom systems.
7. **Volumes:**
   - `volume` is `primary` or `removable` (`scanning.md:151`).
   - ES-DE's data and ROM folders can also be on USB storage under `/mnt/media_rw/` (`CHANGELOG.md:953`).
8. **`input.autodetect`** is `by_name`, `by_keycode` or `none` (`scanning.md:45`). ES-DE matches a pad by
   SDL GUID (`InputManager.cpp:542-543`), with SDL's mapping database (`:101-108`).
9. **Expressible as it stands:**
   - `data`: a `shared` base at `ES-DE`, `at_volume_root`, moved by `first_run`, with the marker
     `settings/es_settings.xml`;
   - `roms`: a `shared` base at `ROMs`, moved by `first_run`, with the marker `.nomedia`;
   - `es_settings.xml` as a file under `data`;
   - `downloaded_media` moved by the key `MediaDirectory`;
   - `build` with `flavor: null`, `target_sdk: null`.
   - The open part: the configurator re-offers both picks whenever a picked folder is missing
     (`ANDROID.md:27`). `first_run` (`scanning.md:158`) doesn't say this.

## The earlier project's file (`earlier: discovered/apps/esde.json`)

Read only through a summarising script.

- **Top-level keys:** `answers`, `enums` (empty), `files`, `format` (2), `identity`, `kind` (`app`),
  `settings`, `shared_access`, `source`, `surface` (`esde`).
- **`source`:** `gitlab.com`, `es-de/emulationstation-de`, ref `v3.4.1`, commit `5db4e2a3…`, scanned
  2026-09-22. `searched`: `ANDROID.md`, `USERGUIDE.md`, `es-core/src/Settings.cpp`.
- **Settings:** 211, all in `es_settings.xml`, all cited to `es-core/src/Settings.cpp`: 124 bool, 31 int,
  56 string. Differences from this tag are in C.
- **`files`:** one entry, `es_settings.xml`:
  - path `settings/es_settings.xml`, root `shared:ES-DE`;
  - format named `esde_xml`;
  - bool form `true`/`false`, from a device fixture.
- **Data folder:**
  - A device finding (Retroid Pocket Nova, 2026-09-17): "the setup wizard offers a folder picker and the
    owner picked `<card>/ES-DE`".
  - The folder is recorded as `ES-DE`, at a volume root.
- **ROM folder:** the key `ROMDirectory` in `es_settings.xml`. On Android that key doesn't exist at v3.4.1
  or v3.5.0 (C, D).
- **Storage access:** `MANAGE_EXTERNAL_STORAGE`, citing `ANDROID.md:17` and `:27`.
- **Android packages:** `org.es_de.frontend` and `org.es_de.frontend.galaxy`, cited to the earlier project's
  own code. `identity.note` says the app isn't in the pack and is installed by the user.
- **First run:** only the device finding above (a folder picker in the setup wizard).

## Open questions for the user

1. **The data folder pick:** does ES-DE's configurator take a volume and create `ES-DE` at its root, or any
   folder you pick? This decides whether `at_volume_root` holds. It needs a device check of the
   configurator; the code is closed.
2. **Which build do you have:** `org.es_de.frontend` (Patreon) or `org.es_de.frontend.galaxy` (Galaxy Store)?
   The source names only the first.
3. **reap system → ES-DE system names:** for example `sega_genesis` → `genesis` or `megadrive`,
   `nintendo_snes` → `snes`, `sfc` or `snesna`, the arcade split, and `sega_naomi` → `naomi`, `naomi2` or
   `naomigd`. This also fixes each system's folder name under `folders.roms`.
4. **`nintendo_64`:** ES-DE has no RetroArch command for `mupen64plus_next`, only
   `mupen64plus_next_gles3`. Change reap's core, or use a different ES-DE label?
5. **PS2:** reap's `nethersx2` matches two ES-DE labels on the same emulator, "NetherSX2 (Standalone)" and
   "AetherSX2 (Standalone)". Which label?
6. **ES-DE's custom systems:**
   - Does reap write `custom_systems/es_systems.xml`, for example to place a system's folder on another
     volume?
   - Or does it leave ES-DE's systems as bundled? This decides whether gap 6 matters.
7. **Should `UIMode_passkey` be `secret`?**
8. **Should the scanner type folder-valued strings as `path`?** These are `MediaDirectory`,
   `ScreensaverSlideshowCustomDir` and `ApplicationUpdaterDownloadDirectory`. It would be a name rule,
   since the source gives only `string`.
9. **Should the 26 keys ES-DE never saves** (`settingsSkipSaving`) be in the stored scan, given that a raw
   write to them lasts only until ES-DE next saves?
10. **Themes folder:** is `sExternalDataDirectory` ES-DE's `Android/data/<pkg>/files`? Only a device can
    show it, and it matters only if reap ever places themes.
